import time
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Callable, Optional, Tuple
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.linear_model import LogisticRegression, LinearRegression, Ridge, Lasso
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier, GradientBoostingRegressor, AdaBoostClassifier, AdaBoostRegressor
from sklearn.svm import SVC, SVR
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
import xgboost as xgb

from app.config import settings
from app.models.schemas import TaskType, ModelMetrics, ModelResult, FeatureImportance
from app.services.model_service import Preprocessor

# Import sanitization utility
try:
    from app.utils.encoding import sanitize_output
except ImportError:
    def sanitize_output(text: str) -> str:
        return str(text)

class ModelTrainer:
    def __init__(self):
        self.classification_models = {
            "logistic_regression": LogisticRegression(max_iter=500, random_state=settings.RANDOM_STATE, solver='lbfgs'),
            "decision_tree": DecisionTreeClassifier(max_depth=10, random_state=settings.RANDOM_STATE),
            "random_forest": RandomForestClassifier(n_estimators=50, max_depth=10, random_state=settings.RANDOM_STATE, n_jobs=-1),
            "gradient_boosting": GradientBoostingClassifier(n_estimators=50, max_depth=5, random_state=settings.RANDOM_STATE),
            "xgboost": xgb.XGBClassifier(n_estimators=50, max_depth=5, random_state=settings.RANDOM_STATE, use_label_encoder=False, eval_metric='logloss', n_jobs=-1),
            "svm": SVC(kernel='rbf', probability=True, random_state=settings.RANDOM_STATE),
            "knn": KNeighborsClassifier(n_neighbors=5, n_jobs=-1),
            "ada_boost": AdaBoostClassifier(n_estimators=50, random_state=settings.RANDOM_STATE)
        }
        
        self.regression_models = {
            "linear_regression": LinearRegression(),
            "ridge_regression": Ridge(alpha=1.0, random_state=settings.RANDOM_STATE),
            "lasso_regression": Lasso(alpha=1.0, random_state=settings.RANDOM_STATE),
            "decision_tree": DecisionTreeRegressor(max_depth=10, random_state=settings.RANDOM_STATE),
            "random_forest": RandomForestRegressor(n_estimators=50, max_depth=10, random_state=settings.RANDOM_STATE, n_jobs=-1),
            "gradient_boosting": GradientBoostingRegressor(n_estimators=50, max_depth=5, random_state=settings.RANDOM_STATE),
            "xgboost": xgb.XGBRegressor(n_estimators=50, max_depth=5, random_state=settings.RANDOM_STATE, n_jobs=-1),
            "svr": SVR(kernel='rbf'),
            "knn": KNeighborsRegressor(n_neighbors=5, n_jobs=-1),
            "ada_boost": AdaBoostRegressor(n_estimators=50, random_state=settings.RANDOM_STATE)
        }
    
    def prepare_data(self, df: pd.DataFrame, features: List[str], target: str) -> Tuple[np.ndarray, np.ndarray, Preprocessor]:
        preprocessor = Preprocessor()
        preprocessor.fit(df, features, target)
        
        X_processed = preprocessor.transform(df)
        y = df[target].copy()
        y_processed = preprocessor.encode_target(y)
        
        return X_processed, y_processed, preprocessor
    
    def train_model(self, model_name: str, task_type: TaskType, 
                    X_train: np.ndarray, y_train: np.ndarray,
                    X_test: np.ndarray, y_test: np.ndarray,
                    progress_callback: Optional[Callable] = None) -> Tuple[Any, float, Dict[str, Any]]:
        start_time = time.time()
        
        if task_type == TaskType.CLASSIFICATION:
            models = self.classification_models
        else:
            models = self.regression_models
        
        if model_name not in models:
            model_name = "random_forest"
        
        model = models[model_name]
        
        if progress_callback:
            progress_callback(f"Training {model_name}...")
        
        model.fit(X_train, y_train)
        
        training_time = time.time() - start_time
        
        if progress_callback:
            progress_callback(f"{model_name} trained in {training_time:.2f}s")
        
        feature_importance = {}
        if hasattr(model, "feature_importances_"):
            importances = model.feature_importances_
            for i, imp in enumerate(importances):
                feature_importance[f"feature_{i}"] = float(imp)
        
        return model, training_time, feature_importance
    
    def train_all_models(self, task_type: TaskType, X_train: np.ndarray, 
                         y_train: np.ndarray, X_test: np.ndarray, y_test: np.ndarray,
                         model_names: Optional[List[str]] = None,
                         progress_callback: Optional[Callable] = None) -> List[Tuple[str, Any, float, Dict[str, Any]]]:
        if model_names is None:
            model_names = settings.CLASSIFICATION_MODELS if task_type == TaskType.CLASSIFICATION else settings.REGRESSION_MODELS
        
        results = []
        
        for model_name in model_names:
            try:
                model, training_time, feature_importance = self.train_model(
                    model_name, task_type, X_train, y_train, X_test, y_test, progress_callback
                )
                results.append((model_name, model, training_time, feature_importance))
            except Exception as e:
                if progress_callback:
                    # Sanitize the error message to prevent encoding issues
                    safe_err = sanitize_output(str(e))
                    progress_callback(f"Error training {model_name}: {safe_err}")
        
        return results

trainer = ModelTrainer()