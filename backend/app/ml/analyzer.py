import pandas as pd
import numpy as np
from typing import Dict, List, Any, Tuple
from app.models.schemas import TaskType, LLMConfig

class DatasetAnalyzer:
    def __init__(self):
        pass
    
    def analyze(self, df: pd.DataFrame) -> Dict[str, Any]:
        analysis = {
            "num_rows": len(df),
            "num_columns": len(df.columns),
            "columns": [],
            "numeric_columns": [],
            "categorical_columns": [],
            "missing_values": {},
            "correlations": {}
        }
        
        for col in df.columns:
            col_info = {
                "name": col,
                "dtype": str(df[col].dtype),
                "unique_values": int(df[col].nunique()),
                "missing_count": int(df[col].isna().sum()),
                "missing_percent": float(df[col].isna().mean() * 100),
                "sample_values": df[col].dropna().head(5).tolist()
            }
            
            if df[col].dtype in [np.int64, np.float64]:
                col_info["min"] = float(df[col].min())
                col_info["max"] = float(df[col].max())
                col_info["mean"] = float(df[col].mean())
                col_info["std"] = float(df[col].std())
                analysis["numeric_columns"].append(col_info)
            else:
                col_info["top_values"] = df[col].value_counts().head(5).to_dict()
                analysis["categorical_columns"].append(col_info)
            
            analysis["columns"].append(col_info)
            analysis["missing_values"][col] = int(df[col].isna().sum())
        
        if len(analysis["numeric_columns"]) >= 2:
            numeric_df = df.select_dtypes(include=[np.number])
            if len(numeric_df.columns) >= 2:
                analysis["correlations"] = numeric_df.corr().to_dict()
        
        return analysis
    
    def infer_task_type(self, df: pd.DataFrame, target_column: str) -> Tuple[TaskType, str]:
        if target_column not in df.columns:
            target_column = df.columns[-1]
        
        target_data = df[target_column]
        
        if target_data.dtype in [np.int64, np.float64]:
            unique_ratio = target_data.nunique() / len(target_data)
            if unique_ratio < 0.05 or target_data.nunique() <= 10:
                return TaskType.CLASSIFICATION, target_column
            return TaskType.REGRESSION, target_column
        else:
            return TaskType.CLASSIFICATION, target_column
    
    def suggest_features(self, df: pd.DataFrame, target_column: str) -> List[str]:
        features = [col for col in df.columns if col != target_column]
        
        numeric_features = df[features].select_dtypes(include=[np.number]).columns.tolist()
        categorical_features = df[features].select_dtypes(include=["object", "category"]).columns.tolist()
        
        return numeric_features + categorical_features
    
    def detect_preprocessing_needed(self, df: pd.DataFrame, features: List[str]) -> Dict[str, Any]:
        preprocessing = {
            "missing_values": {},
            "encoding": {},
            "scaling": {}
        }
        
        for col in features:
            missing_count = df[col].isna().sum()
            if missing_count > 0:
                if df[col].dtype in [np.int64, np.float64]:
                    preprocessing["missing_values"][col] = "mean"
                else:
                    preprocessing["missing_values"][col] = "drop"
            
            if df[col].dtype == "object":
                unique_count = df[col].nunique()
                if unique_count <= 2:
                    preprocessing["encoding"][col] = "label"
                else:
                    preprocessing["encoding"][col] = "onehot"
            
            if df[col].dtype in [np.int64, np.float64]:
                preprocessing["scaling"][col] = "standard"
        
        return preprocessing

analyzer = DatasetAnalyzer()
