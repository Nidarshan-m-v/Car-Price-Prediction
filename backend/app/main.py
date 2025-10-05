# backend/app/main.py
import os
from fastapi import FastAPI, HTTPException, Request, Depends
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import numpy as np

from .model_utils import MODEL_SVC

app = FastAPI(title="Used Car Price Predictor (Backend)")

# Load metadata for input schema
META = MODEL_SVC.metadata or {}
NUM_FEATURES = META.get("numerical_features", [])
CAT_FEATURES = META.get("categorical_features", [])
FEATURE_ORDER = [f for f in (NUM_FEATURES + CAT_FEATURES) if f]  # ensure no None

# Build a Pydantic model dynamically is possible but we use a flexible approach.
class PredictPayload(BaseModel):
    data: Dict[str, Any] = Field(..., description="Mapping of feature name to value. Must include features used during training.")

def get_auth_token():
    return os.getenv("RELOAD_TOKEN", None)

@app.get("/health")
def health():
    return {"status":"ok", "model_version": MODEL_SVC.version, "loaded_features": FEATURE_ORDER}

@app.get("/model-info")
def model_info():
    return META

@app.post("/predict")
def predict(payload: PredictPayload):
    try:
        row = payload.data
        # Basic check: ensure at least one expected feature present
        missing = [f for f in FEATURE_ORDER if f not in row]
        if missing:
            # do not fail: we can allow missing and let pipeline impute
            # but warn user
            print("Warning: missing features in payload (will impute):", missing)

        preds = MODEL_SVC.predict_from_dict(row)
        # If model trained on log price, metadata might not indicate that; we assume pipeline outputs final price scale.
        # But your training used log transform; if the pipeline outputs log-price, convert here.
        # We try to detect if metadata suggests log (if 'trained_on_log' flag is set)
        trained_on_log = META.get("trained_on_log", True)  # set True by your training script if used
        predicted = preds[0]
        if trained_on_log:
            predicted = float(np.expm1(predicted))
        else:
            predicted = float(predicted)

        return {"predicted_price": predicted, "model_version": MODEL_SVC.version}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/reload-model")
def reload_model(body: Dict[str, str], request: Request):
    """
    Body variables:
      - type: 's3' or 'local'
      - uri: s3://bucket/key  OR local path on server
      - token: RELOAD token (or use header)
    """
    # Basic token protection
    token_required = os.getenv("RELOAD_TOKEN")
    token = body.get("token") or request.headers.get("x-reload-token")
    if token_required and token != token_required:
        raise HTTPException(status_code=403, detail="Invalid token")

    typ = body.get("type")
    uri = body.get("uri")
    if typ == "s3":
        try:
            res = MODEL_SVC.reload_from_s3(uri)
            return {"status":"ok", "detail": res}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    elif typ == "local":
        try:
            res = MODEL_SVC.reload_from_local(uri)
            return {"status":"ok", "detail": res}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    else:
        raise HTTPException(status_code=400, detail="type must be 's3' or 'local' and uri provided")
