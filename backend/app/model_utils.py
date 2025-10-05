# backend/app/model_utils.py
import os
import joblib
import json
import boto3
import tempfile
from threading import Lock
from pathlib import Path

MODEL_LOCK = Lock()

class ModelService:
    def __init__(self, model_path=None, metadata_path=None):
        self.model_path = model_path or os.getenv("MODEL_PATH", "/app/model/model_pipeline.pkl")
        self.metadata_path = metadata_path or os.getenv("MODEL_INFO_PATH", "/app/model/model_info.json")
        self.pipeline = None
        self.metadata = None
        self.version = None
        self._load_model_and_meta()

    def _load_model_and_meta(self):
        with MODEL_LOCK:
            # Load metadata first (if exists)
            try:
                if Path(self.metadata_path).exists():
                    with open(self.metadata_path, "r") as f:
                        self.metadata = json.load(f)
                else:
                    self.metadata = {}
            except Exception as e:
                print("Warning: unable to load metadata:", e)
                self.metadata = {}

            # Load pipeline
            try:
                self.pipeline = joblib.load(self.model_path)
                self.version = Path(self.model_path).name
                print(f"Loaded model pipeline from {self.model_path} (version={self.version})")
            except Exception as e:
                print("ERROR loading model pipeline:", e)
                self.pipeline = None
                self.version = None

    def reload_from_local(self, new_path, new_meta_path=None):
        self.model_path = new_path
        if new_meta_path:
            self.metadata_path = new_meta_path
        self._load_model_and_meta()
        return {"status":"ok", "model_path": self.model_path, "version": self.version}

    def reload_from_s3(self, s3_uri):
        """
        s3_uri = "s3://bucket/key"
        """
        if not s3_uri.startswith("s3://"):
            raise ValueError("s3_uri must start with s3://")
        parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = parts[0]
        key = parts[1] if len(parts) > 1 else ""
        s3 = boto3.client("s3")
        tmp_dir = tempfile.mkdtemp()
        local_model = Path(tmp_dir) / Path(key).name
        print(f"Downloading s3://{bucket}/{key} -> {local_model}")
        s3.download_file(bucket, key, str(local_model))
        # Optionally load accompanying metadata if exists with same prefix + .json
        # Here we assume metadata path is provided separately or baked in same folder
        return self.reload_from_local(str(local_model))

    def predict_from_dict(self, input_dict):
        """
        input_dict: mapping of feature name -> value for original features used at training time.
        The model pipeline expects a dataframe with training feature columns (as in metadata).
        """
        if self.pipeline is None:
            raise RuntimeError("Model pipeline not loaded")

        # Use metadata to know expected raw feature names and order
        feature_order = None
        if self.metadata and "feature_order_transformed" in self.metadata:
            # transformed features are post-preprocessor; for input we need original feature list.
            # We stored original lists in metadata as 'numerical_features' + 'categorical_features'
            nums = self.metadata.get("numerical_features", [])
            cats = self.metadata.get("categorical_features", [])
            feature_order = nums + cats
        elif self.metadata and "numerical_features" in self.metadata:
            nums = self.metadata.get("numerical_features", [])
            cats = self.metadata.get("categorical_features", [])
            feature_order = nums + cats
        else:
            # fallback: try to infer from input dict keys (best-effort)
            feature_order = list(input_dict.keys())

        # Build DataFrame single-row in that order
        import pandas as pd
        row = {}
        for f in feature_order:
            row[f] = input_dict.get(f, None)

        df = pd.DataFrame([row], columns=feature_order)
        # pipeline.predict expects the same raw columns used at training
        preds = self.pipeline.predict(df)
        return preds

# singleton
MODEL_SVC = ModelService()
