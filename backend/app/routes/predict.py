from typing import Dict, Any, Optional
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Depends

from app.main import get_current_user
from app.services.model_service import model_storage
from app.models.schemas import (
    PredictionRequest, PredictionResponse, TrainedModel, TaskType, ModelMetrics
)
from app.ml.evaluator import evaluator

router = APIRouter(prefix="/api", tags=["predict"])

@router.post("/predict/{model_id}", response_model=PredictionResponse)
async def predict(model_id: str, request: PredictionRequest, current_user: str = Depends(get_current_user)):
    try:
        model, preprocessor, config, metrics, feature_importance = model_storage.load_model(model_id)
        
        task_type = TaskType(config["task_type"])
        features = config["features"]
        
        input_row = pd.DataFrame([request.features])
        
        for col in features:
            if col not in input_row.columns:
                input_row[col] = np.nan
        
        X = preprocessor.transform(input_row)
        
        if hasattr(model, 'predict'):
            prediction = model.predict(X)
        else:
            raise HTTPException(status_code=500, detail="Invalid model object")
        
        if preprocessor.target_encoder:
            prediction = preprocessor.target_encoder.inverse_transform(np.array(prediction).astype(int))[0]
        else:
            prediction = float(prediction[0]) if hasattr(prediction, '__iter__') else float(prediction)
        
        probability = evaluator.get_probability(model, X, task_type)
        
        return PredictionResponse(
            model_id=model_id,
            prediction=prediction,
            probability=probability,
            model_name=config["best_model"],
            task_type=task_type
        )
        
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Model not found")
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/models", response_model=list)
async def list_models(current_user: str = Depends(get_current_user)):
    model_ids = model_storage.list_models()
    models = []
    
    for model_id in model_ids:
        try:
            _, _, config, metrics, feature_importance = model_storage.load_model(model_id)
            models.append({
                "id": model_id,
                "task_type": config["task_type"],
                "target_column": config["target_column"],
                "best_model": config["best_model"],
                "metrics": metrics
            })
        except:
            pass
    
    return models

@router.get("/models/{model_id}")
async def get_model_details(model_id: str, current_user: str = Depends(get_current_user)):
    try:
        _, _, config, metrics, feature_importance = model_storage.load_model(model_id)
        
        return {
            "id": model_id,
            "config": config,
            "metrics": metrics,
            "feature_importance": feature_importance
        }
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Model not found")

@router.get("/models/{model_id}/schema")
async def get_model_schema(model_id: str, current_user: str = Depends(get_current_user)):
    try:
        _, _, config, _, _ = model_storage.load_model(model_id)
        
        return {
            "features": config["features"],
            "target_column": config["target_column"],
            "task_type": config["task_type"],
            "preprocessing": config.get("preprocessing", {})
        }
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Model not found")