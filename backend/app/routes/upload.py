import io
import pandas as pd
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query
from typing import List
from fastapi.responses import StreamingResponse

from app.main import get_current_user
from app.services.dataset_service import dataset_service
from app.models.schemas import DatasetInfo

router = APIRouter(prefix="/api", tags=["upload"])

@router.post("/upload", response_model=DatasetInfo)
async def upload_dataset(file: UploadFile = File(...), current_user: str = Depends(get_current_user)):
    filename = file.filename if file.filename else ""
    if not filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")
    
    dataset = await dataset_service.upload_csv(file)
    return dataset

@router.get("/datasets", response_model=List[DatasetInfo])
async def list_datasets(current_user: str = Depends(get_current_user)):
    return dataset_service.get_all_datasets()

@router.get("/datasets/{dataset_id}", response_model=DatasetInfo)
async def get_dataset(dataset_id: str, current_user: str = Depends(get_current_user)):
    dataset = dataset_service.get_dataset(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset["info"]

@router.delete("/datasets/{dataset_id}")
async def delete_dataset(dataset_id: str, current_user: str = Depends(get_current_user)):
    if not dataset_service.get_dataset(dataset_id):
        raise HTTPException(status_code=404, detail="Dataset not found")
    del dataset_service._datasets[dataset_id]
    return {"message": "Dataset deleted"}

@router.post("/datasets/{dataset_id}/remove-rows")
async def remove_rows(
    dataset_id: str,
    rows_to_remove: int = Query(..., ge=1, description="Number of rows to remove from end"),
    from_beginning: bool = Query(False, description="Remove from beginning instead of end"),
    current_user: str = Depends(get_current_user)
):
    dataset = dataset_service.get_dataset(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    df = dataset_service.get_dataframe(dataset_id)
    if df is None:
        raise HTTPException(status_code=404, detail="Dataset data not found")
    
    if rows_to_remove >= len(df):
        raise HTTPException(status_code=400, detail=f"Cannot remove {rows_to_remove} rows. Dataset has only {len(df)} rows")
    
    if from_beginning:
        df = df.iloc[rows_to_remove:]
    else:
        df = df.iloc[:-rows_to_remove]
    
    dataset_service._datasets[dataset_id]["df"] = df
    
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)
    
    filename = dataset["info"].filename.replace('.csv', f'_modified.csv')
    
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )