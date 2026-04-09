import joblib
import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer

from app.config import settings

class Preprocessor:
    def __init__(self):
        self.preprocessor: Optional[ColumnTransformer] = None
        self.label_encoders: Dict[str, LabelEncoder] = {}
        self.feature_names: List[str] = []
        self.numeric_features: List[str] = []
        self.categorical_features: List[str] = []
        self.target_encoder: Optional[LabelEncoder] = None
        self.numeric_means: Dict[str, float] = {}
    
    def fit(self, df: pd.DataFrame, features: List[str], target: str):
        self.feature_names = features
        self.numeric_features = [f for f in features if df[f].dtype in [np.int64, np.float64]]
        self.categorical_features = [f for f in features if df[f].dtype not in [np.int64, np.float64]]
        
        for col in self.numeric_features:
            self.numeric_means[col] = float(df[col].mean())
        
        transformers = []
        
        if self.numeric_features:
            numeric_transformer = Pipeline([
                ("imputer", SimpleImputer(strategy="mean")),
                ("scaler", StandardScaler())
            ])
            transformers.append(("num", numeric_transformer, self.numeric_features))
        
        if self.categorical_features:
            categorical_transformer = Pipeline([
                ("imputer", SimpleImputer(strategy="constant", fill_value="missing")),
                ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False))
            ])
            transformers.append(("cat", categorical_transformer, self.categorical_features))
        
        self.preprocessor = ColumnTransformer(transformers=transformers)
        self.preprocessor.fit(df[features])
        
        for col in self.categorical_features:
            self.label_encoders[col] = LabelEncoder()
            self.label_encoders[col].fit(df[col].fillna("missing").astype(str))
        
        if df[target].dtype == "object":
            self.target_encoder = LabelEncoder()
            self.target_encoder.fit(df[target].astype(str))
        
        return self
    
    def transform(self, df: pd.DataFrame) -> np.ndarray:
        X = df.copy()
        
        for col in self.numeric_features:
            if col in X.columns:
                X[col] = X[col].fillna(self.numeric_means.get(col, 0.0))
        
        for col in self.categorical_features:
            if col in X.columns:
                X[col] = X[col].fillna("missing").astype(str)
        
        return self.preprocessor.transform(X)
    
    def encode_target(self, y: pd.Series) -> np.ndarray:
        if self.target_encoder:
            return self.target_encoder.transform(y.astype(str))
        return y.values
    
    def decode_target(self, y: np.ndarray) -> np.ndarray:
        if self.target_encoder:
            return self.target_encoder.inverse_transform(y)
        return y
    
    def get_feature_names(self) -> List[str]:
        names = list(self.numeric_features)
        if hasattr(self.preprocessor, 'named_transformers_') and 'cat' in self.preprocessor.named_transformers_:
            cat_encoder = self.preprocessor.named_transformers_['cat'].named_steps['encoder']
            if hasattr(cat_encoder, 'get_feature_names_out'):
                cat_names = cat_encoder.get_feature_names_out(self.categorical_features).tolist()
                names.extend(cat_names)
        return names

class ModelStorage:
    def __init__(self):
        self.models_dir = settings.MODELS_DIR
        self.models_dir.mkdir(parents=True, exist_ok=True)
    
    def save_model(self, model_id: str, model: Any, preprocessor: Preprocessor,
                   config: Dict[str, Any], metrics: Dict[str, Any],
                   feature_importance: Dict[str, float], generated_code: Optional[str] = None,
                   all_results: Optional[List[Dict]] = None) -> Path:
        model_dir = self.models_dir / model_id
        model_dir.mkdir(parents=True, exist_ok=True)
        
        joblib.dump(model, model_dir / "model.pkl")
        joblib.dump(preprocessor, model_dir / "preprocessor.pkl")
        
        with open(model_dir / "config.json", "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
        
        with open(model_dir / "metrics.json", "w", encoding="utf-8") as f:
            json.dump(metrics, f, indent=2)
        
        with open(model_dir / "feature_importance.json", "w", encoding="utf-8") as f:
            json.dump(feature_importance, f, indent=2)
        
        if all_results:
            with open(model_dir / "results.json", "w", encoding="utf-8") as f:
                json.dump(all_results, f, indent=2)
        
        if generated_code:
            with open(model_dir / "model_code.py", "w", encoding="utf-8") as f:
                f.write(generated_code)
        
        return model_dir
    
    def load_model(self, model_id: str) -> Tuple[Any, Preprocessor, Dict, Dict, Dict]:
        model_dir = self.models_dir / model_id
        
        model = joblib.load(model_dir / "model.pkl")
        preprocessor = joblib.load(model_dir / "preprocessor.pkl")
        
        import json
        with open(model_dir / "config.json") as f:
            config = json.load(f)
        
        with open(model_dir / "metrics.json") as f:
            metrics = json.load(f)
        
        with open(model_dir / "feature_importance.json") as f:
            feature_importance = json.load(f)
        
        return model, preprocessor, config, metrics, feature_importance
    
    def get_model_path(self, model_id: str) -> Path:
        return self.models_dir / model_id
    
    def list_models(self) -> List[str]:
        return [d.name for d in self.models_dir.iterdir() if d.is_dir()]

preprocessor = Preprocessor()
model_storage = ModelStorage()
