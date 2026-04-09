import numpy as np
from typing import Dict, List, Any, Tuple, Optional
from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score,
    mean_squared_error, mean_absolute_error, r2_score
)

from app.models.schemas import TaskType, ModelMetrics, ModelResult, FeatureImportance

class ModelEvaluator:
    def __init__(self):
        pass
    
    def evaluate_classification(self, model, X_test: np.ndarray, y_test: np.ndarray) -> ModelMetrics:
        y_pred = model.predict(X_test)
        
        accuracy = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)
        precision = precision_score(y_test, y_pred, average='weighted', zero_division=0)
        recall = recall_score(y_test, y_pred, average='weighted', zero_division=0)
        
        return ModelMetrics(
            accuracy=float(accuracy),
            f1_score=float(f1),
            precision=float(precision),
            recall=float(recall)
        )
    
    def evaluate_regression(self, model, X_test: np.ndarray, y_test: np.ndarray) -> ModelMetrics:
        y_pred = model.predict(X_test)
        
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        return ModelMetrics(
            rmse=float(rmse),
            mae=float(mae),
            r2_score=float(r2)
        )
    
    def evaluate(self, model, X_test: np.ndarray, y_test: np.ndarray, 
                 task_type: TaskType) -> ModelMetrics:
        if task_type == TaskType.CLASSIFICATION:
            return self.evaluate_classification(model, X_test, y_test)
        else:
            return self.evaluate_regression(model, X_test, y_test)
    
    def get_probability(self, model, X: np.ndarray, task_type: TaskType) -> Optional[float]:
        if task_type == TaskType.CLASSIFICATION:
            if hasattr(model, "predict_proba"):
                proba = model.predict_proba(X)
                return float(np.max(proba[0])) if len(proba) > 0 else None
        return None
    
    def compare_models(self, results: List[Tuple[str, Any, ModelMetrics]]) -> Tuple[str, ModelMetrics, Any]:
        best_name = None
        best_metrics = None
        best_model = None
        best_score = -float('inf')
        
        for name, model, metrics in results:
            if metrics.accuracy is not None:
                score = metrics.accuracy
            elif metrics.f1_score is not None:
                score = metrics.f1_score
            elif metrics.r2_score is not None:
                score = metrics.r2_score
            elif metrics.rmse is not None:
                score = -metrics.rmse
            else:
                score = -metrics.mae
            
            if score > best_score:
                best_score = score
                best_name = name
                best_metrics = metrics
                best_model = model
        
        return best_name, best_metrics, best_model
    
    def get_feature_importance(self, model, feature_names: List[str], 
                               feature_importance_dict: Dict[str, float]) -> List[FeatureImportance]:
        if not feature_importance_dict:
            return []
        
        importance_list = []
        for feature, importance in feature_importance_dict.items():
            importance_list.append(FeatureImportance(
                feature=feature,
                importance=float(importance)
            ))
        
        importance_list.sort(key=lambda x: x.importance, reverse=True)
        
        return importance_list[:20]

evaluator = ModelEvaluator()
