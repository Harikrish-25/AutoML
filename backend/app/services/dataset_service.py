import pandas as pd
import numpy as np
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from fastapi import UploadFile

from app.config import settings
from app.models.schemas import (
    DatasetInfo, DatasetPreview, ColumnInfo, TaskType
)

class DatasetService:
    def __init__(self):
        self._datasets: Dict[str, Dict] = {}
    
    async def upload_csv(self, file: UploadFile) -> DatasetInfo:
        dataset_id = str(uuid.uuid4())
        file_path = settings.UPLOAD_DIR / f"{dataset_id}.csv"
        
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        
        df = pd.read_csv(file_path)
        preview = self._create_preview(df)
        
        dataset_info = DatasetInfo(
            id=dataset_id,
            filename=file.filename or "uploaded_file.csv",
            preview=preview,
            uploaded_at=datetime.now()
        )
        
        self._datasets[dataset_id] = {
            "info": dataset_info,
            "df": df,
            "path": file_path
        }
        
        return dataset_info
    
    def _create_preview(self, df: pd.DataFrame) -> DatasetPreview:
        columns = []
        for col in df.columns:
            col_info = ColumnInfo(
                name=col,
                dtype=str(df[col].dtype),
                unique_values=df[col].nunique(),
                missing_values=int(df[col].isna().sum()),
                sample_values=df[col].dropna().head(5).tolist()
            )
            columns.append(col_info)
        
        rows = df.head(10).fillna("NULL").to_dict(orient="records")
        
        return DatasetPreview(
            columns=columns,
            rows=rows,
            total_rows=len(df),
            total_columns=len(df.columns)
        )
    
    def get_dataset(self, dataset_id: str) -> Optional[Dict]:
        return self._datasets.get(dataset_id)
    
    def get_dataframe(self, dataset_id: str) -> Optional[pd.DataFrame]:
        dataset = self._datasets.get(dataset_id)
        return dataset["df"] if dataset else None
    
    def get_all_datasets(self) -> List[DatasetInfo]:
        return [d["info"] for d in self._datasets.values()]
    
    def infer_task_type(self, df: pd.DataFrame, target_column: str) -> TaskType:
        if target_column not in df.columns:
            target_column = df.columns[-1]
        
        target_dtype = df[target_column].dtype
        if np.issubdtype(target_dtype, np.number):
            unique_ratio = df[target_column].nunique() / len(df)
            if unique_ratio < 0.05:
                return TaskType.CLASSIFICATION
            return TaskType.REGRESSION
        else:
            return TaskType.CLASSIFICATION
    
    def detect_target_column(self, df: pd.DataFrame) -> str:
        return df.columns[-1]
    
    def get_numeric_columns(self, df: pd.DataFrame) -> List[str]:
        return df.select_dtypes(include=[np.number]).columns.tolist()
    
    def get_categorical_columns(self, df: pd.DataFrame) -> List[str]:
        return df.select_dtypes(include=["object", "category"]).columns.tolist()

dataset_service = DatasetService()
