import uuid
import json
import asyncio
import sys
import os
from datetime import datetime
from typing import Dict, List, Optional, Set
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse

# Import encoding utilities for better error handling
try:
    from app.utils.encoding import sanitize_output
except ImportError:
    def sanitize_output(text: str) -> str:
        return str(text)

def safe_error_message(exception: Exception) -> str:
    """
    Convert an exception to a safe, sanitized ASCII string.
    This is critical to prevent Unicode encoding errors.
    """
    try:
        # Get the exception message
        error_str = str(exception)
        # Sanitize it immediately
        safe_str = sanitize_output(error_str)
        # Ensure it's pure ASCII with replacements
        safe_str = safe_str.encode('ascii', errors='replace').decode('ascii')
        return safe_str
    except Exception:
        # Ultimate fallback
        return "Unknown error"

from app.config import settings
from app.main import get_current_user
from app.services.dataset_service import dataset_service
from app.services.llm_service import llm_service
from app.services.model_service import model_storage
from app.ml.analyzer import analyzer
from app.ml.trainer import trainer
from app.ml.evaluator import evaluator
from app.models.schemas import (
    TrainingRequest, TrainingResponse, TrainingStatus, ModelStatus,
    TaskType, LLMConfig, ModelResult, ModelMetrics, FeatureImportance
)

router = APIRouter(prefix="/api", tags=["training"])

training_jobs: Dict[str, TrainingStatus] = {}
background_tasks: Set[asyncio.Task] = set()

MODEL_TIME_ESTIMATES = {
    "logistic_regression": 15,
    "random_forest": 30,
    "linear_regression": 10,
    "decision_tree": 20,
    "xgboost": 45,
}

def create_progress_callback(job_id: str):
    def callback(message: str):
        if job_id in training_jobs:
            # Triple sanitization for progress messages
            message_str = str(message)
            safe_message = sanitize_output(message_str)
            # Extra layer: encode to ASCII with error replacement
            safe_message = safe_message.encode('ascii', errors='replace').decode('ascii')
            # Add to logs with timestamp
            training_jobs[job_id].logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {safe_message}")
    return callback

def add_training_log(job_id: str, message: str):
    """Add a log message, sanitizing it for encoding safety."""
    if job_id in training_jobs:
        # Convert to string first
        message_str = str(message)
        # Sanitize
        safe_message = sanitize_output(message_str)
        # Extra layer: encode to ASCII with error replacement
        safe_message = safe_message.encode('ascii', errors='replace').decode('ascii')
        # Add to logs
        training_jobs[job_id].logs.append(safe_message)

def estimate_total_time(models: List[str]) -> int:
    total = 0
    for m in models:
        total += MODEL_TIME_ESTIMATES.get(m, 30)
    return min(total, 180)

@router.post("/train", response_model=TrainingResponse)
async def start_training(request: TrainingRequest, current_user: str = Depends(get_current_user)):
    df = dataset_service.get_dataframe(request.dataset_id)
    if df is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    job_id = str(uuid.uuid4())
    
    training_jobs[job_id] = TrainingStatus(
        job_id=job_id,
        status=ModelStatus.TRAINING,
        started_at=datetime.now(),
        logs=[f"[{datetime.now().strftime('%H:%M:%S')}] Training job initialized"]
    )
    
    # Create background task and ensure it stays alive
    task = asyncio.create_task(run_training(job_id, df, request))
    background_tasks.add(task)
    task.add_done_callback(background_tasks.discard)
    
    # Print disabled to avoid Unicode encoding issues on Windows
    # print(f"\n{'='*70}")
    # print(f"[{job_id}] TRAINING JOB CREATED")
    # print(f"Dataset: {request.dataset_id}")
    # print(f"Shape: {df.shape}")
    # print(f"{'='*70}\n")
    
    return TrainingResponse(
        job_id=job_id,
        status=ModelStatus.TRAINING,
        message="Training job started"
    )

async def run_training(job_id: str, df, request: TrainingRequest):
    try:
        print(f"\n{'='*60}")
        print(f"[{job_id}] TRAINING TASK STARTED!")
        print(f"Dataset shape: {df.shape}")
        print(f"Prompt: {request.prompt}")
        print(f"{'='*60}\n")
        
        training_jobs[job_id].status = ModelStatus.TRAINING
        add_training_log(job_id, "OK Training task started!")
        add_training_log(job_id, "Analyzing dataset schema...")
        
        # Create schema FIRST
        schema = {
            "columns": [
                {"name": col, "dtype": str(df[col].dtype), "unique_values": int(df[col].nunique())}
                for col in df.columns
            ]
        }
        add_training_log(job_id, f"[OK] Schema analyzed: {len(df.columns)} columns")
        training_jobs[job_id].progress = 0.05
        
        llm_config = None
        llm_used = False
        add_training_log(job_id, "Attempting LLM config generation...")
        print(f"[{job_id}] Attempting LLM config generation...")
        
        try:
            llm_config = await llm_service.generate_config(schema, request.prompt)
            if llm_config:
                llm_used = True
                add_training_log(job_id, "[OK] LLM config generated successfully!")
                print(f"[{job_id}] LLM config generated: {llm_config.task_type}, target={llm_config.target_column}")
            else:
                add_training_log(job_id, "LLM returned None, using fallback configuration...")
                print(f"[{job_id}] LLM returned None")
        except Exception as e:
            error_msg = f"LLM Error: {safe_error_message(e)}, using fallback"
            add_training_log(job_id, error_msg)
            print(f"[{job_id}] {error_msg}")
        
        print(f"[{job_id}] LLM config null: {llm_config is None}")
        
        if llm_config is None:
            add_training_log(job_id, "Using automatic configuration...")
            print(f"[{job_id}] Using automatic configuration")
            task_type, target = analyzer.infer_task_type(df, df.columns[-1])
            features = analyzer.suggest_features(df, target)
            
            missing_strategy = "mean"
            encoding_strategy = "onehot"
            
            llm_config = LLMConfig(
                task_type=task_type,
                target_column=target,
                features=features,
                preprocessing={"missing_values": missing_strategy, "encoding": encoding_strategy},
                models=settings.CLASSIFICATION_MODELS if task_type == TaskType.CLASSIFICATION else settings.REGRESSION_MODELS
            )
            print(f"[{job_id}] Auto config created: {llm_config.task_type}, models={llm_config.models}")
        else:
            llm_used = True
            add_training_log(job_id, "Using LLM-generated configuration")
            
            if llm_config.target_column not in df.columns:
                add_training_log(job_id, f"Warning: Target '{llm_config.target_column}' not found, using last column")
                llm_config.target_column = df.columns[-1]
            
            valid_features = [f for f in llm_config.features if f in df.columns and f != llm_config.target_column]
            
            if not valid_features:
                valid_features = [c for c in df.columns if c != llm_config.target_column]
                add_training_log(job_id, "Warning: No valid features from LLM, using all except target")
            
            llm_config.features = valid_features
        
        training_jobs[job_id].config_used = llm_config
        training_jobs[job_id].llm_used = llm_used
        
        add_training_log(job_id, f"Task Type: {llm_config.task_type}")
        add_training_log(job_id, f"Target Column: {llm_config.target_column}")
        add_training_log(job_id, f"Features: {', '.join(llm_config.features[:5])}{'...' if len(llm_config.features) > 5 else ''}")
        
        progress_callback = create_progress_callback(job_id)
        
        add_training_log(job_id, "Preparing data...")
        print(f"[{job_id}] Preparing data with {len(llm_config.features)} features")
        X, y, preprocessor_obj = trainer.prepare_data(
            df, llm_config.features, llm_config.target_column
        )
        print(f"[{job_id}] Data prepared: X shape {X.shape}, y shape {y.shape}")
        
        from sklearn.model_selection import train_test_split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=settings.TRAIN_TEST_SPLIT, random_state=settings.RANDOM_STATE
        )
        
        training_jobs[job_id].progress = 0.1
        add_training_log(job_id, f"[OK] Dataset split: {len(X_train)} train, {len(X_test)} test")
        print(f"[{job_id}] Train/test split done")
        
        add_training_log(job_id, f"Starting model training ({len(llm_config.models)} models)...")
        training_jobs[job_id].progress = 0.2
        print(f"[{job_id}] Starting model training with: {llm_config.models}")
        
        results = trainer.train_all_models(
            llm_config.task_type, X_train, y_train, X_test, y_test,
            llm_config.models, progress_callback
        )
        training_jobs[job_id].progress = 0.6
        print(f"[{job_id}] Model training completed! Results: {len(results)} models trained")
        add_training_log(job_id, f"[OK] Trained {len(results)} models successfully!")
        
        training_jobs[job_id].progress = 0.65
        add_training_log(job_id, "Evaluating models...")
        
        all_results = []
        trained_models = {}
        for model_name, model, training_time, feature_importance_dict in results:
            training_jobs[job_id].current_model = model_name
            add_training_log(job_id, f"  - Evaluating {model_name}...")
            training_jobs[job_id].progress = 0.65 + (0.15 * (len(all_results) / len(results)))
            
            metrics = evaluator.evaluate(model, X_test, y_test, llm_config.task_type)
            feature_importance = evaluator.get_feature_importance(model, llm_config.features, feature_importance_dict)
            
            result = ModelResult(
                model_name=model_name,
                metrics=metrics,
                feature_importance=feature_importance,
                training_time=training_time
            )
            all_results.append(result)
            trained_models[model_name] = model
            add_training_log(job_id, f"  [OK] {model_name} done!")
        
        training_jobs[job_id].progress = 0.8
        add_training_log(job_id, "Selecting best model...")
        
        best_result = None
        best_score = -float('inf')
        
        for r in all_results:
            score = None
            if r.model_name in trained_models:
                if r.model_name in ["logistic_regression", "decision_tree", "random_forest", "gradient_boosting", "xgboost", "svm", "knn", "ada_boost"]:
                    if r.metrics.accuracy is not None:
                        score = r.metrics.accuracy
                    elif r.metrics.f1_score is not None:
                        score = r.metrics.f1_score
                else:
                    if r.metrics.r2_score is not None:
                        score = r.metrics.r2_score
                    elif r.metrics.rmse is not None:
                        score = -r.metrics.rmse
                    elif r.metrics.mae is not None:
                        score = -r.metrics.mae
                
                if score is not None and score > best_score:
                    best_score = score
                    best_result = r
        
        if best_result is None:
            best_result = all_results[0]
        
        best_name = best_result.model_name
        add_training_log(job_id, f"[OK] Best Model: {best_name}")
        add_training_log(job_id, f"  Score: {best_score:.4f}")
        training_jobs[job_id].progress = 0.85
        
        # Generate model code using Ollama (non-blocking, short timeout)
        add_training_log(job_id, "Generating model code using Ollama...")
        training_jobs[job_id].progress = 0.87
        generated_code = None
        try:
            import asyncio
            generated_code = await asyncio.wait_for(
                llm_service.generate_model_code(
                    best_model=best_name,
                    task_type=llm_config.task_type.value,
                    features=llm_config.features,
                    target_column=llm_config.target_column,
                    dataset_info={
                        "total_features": len(llm_config.features),
                        "target": llm_config.target_column,
                        "task_type": llm_config.task_type.value
                    }
                ),
                timeout=30  # 30 second timeout for code generation
            )
            if generated_code:
                add_training_log(job_id, "[OK] Model code generated!")
            else:
                add_training_log(job_id, "Code generation returned empty")
        except asyncio.TimeoutError:
            add_training_log(job_id, "[WARN] Code generation timed out")
        except Exception as e:
            add_training_log(job_id, f"[WARN] Code gen error: {str(e)}")
        
        training_jobs[job_id].progress = 0.9
        add_training_log(job_id, "Saving trained model...")
        
        all_results_data = [r.model_dump() for r in all_results]
        
        model_dir = model_storage.save_model(
            job_id,
            trained_models[best_name],  # Save only the best model
            preprocessor_obj,
            {
                "task_type": llm_config.task_type.value,
                "target_column": llm_config.target_column,
                "features": llm_config.features,
                "preprocessing": llm_config.preprocessing,
                "best_model": best_name
            },
            best_result.metrics.model_dump(),
            {fi.feature: fi.importance for fi in best_result.feature_importance},
            generated_code,
            all_results_data
        )
        add_training_log(job_id, "[OK] Model saved successfully!")
        
        training_jobs[job_id].best_model = best_result
        training_jobs[job_id].all_results = all_results
        training_jobs[job_id].progress = 1.0
        training_jobs[job_id].status = ModelStatus.COMPLETED
        training_jobs[job_id].completed_at = datetime.now()
        
        add_training_log(job_id, "[OK] Training completed successfully!")
        # Print disabled to avoid Unicode encoding issues on Windows
        # print(f"[{job_id}] Training complete! Best: {best_name}")
        
    except Exception as e:
        # Convert exception to safe ASCII string immediately
        error_trace = safe_error_message(e)
        training_jobs[job_id].status = ModelStatus.FAILED
        add_training_log(job_id, f"[ERROR] {error_trace}")
        training_jobs[job_id].progress = 0.0
        training_jobs[job_id].completed_at = datetime.now()
        # Print disabled to avoid Unicode encoding issues on Windows
        # print(f"[{job_id}] Training failed: {error_trace}")
        import traceback
        # print(f"[{job_id}] Traceback: {traceback.format_exc()}")

@router.get("/jobs/{job_id}/status", response_model=TrainingStatus)
async def get_training_status(job_id: str, current_user: str = Depends(get_current_user)):
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Training job not found")
    
    # Get the original status
    original_status = training_jobs[job_id]
    
    # Create a new status object with sanitized logs
    # This ensures Pydantic serialization doesn't see any Unicode
    sanitized_logs = [sanitize_output(str(log)) for log in original_status.logs]
    
    # Return with sanitized logs
    result = original_status.model_copy()
    result.logs = sanitized_logs
    
    return result

@router.get("/jobs/{job_id}/logs")
async def get_training_logs(job_id: str, current_user: str = Depends(get_current_user)):
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Training job not found")
    
    async def event_generator():
        last_index = 0
        while True:
            if job_id in training_jobs:
                logs = training_jobs[job_id].logs
                if last_index < len(logs):
                    for log in logs[last_index:]:
                        # Triple sanitization: sanitize then ASCII encode
                        safe_log = sanitize_output(str(log))
                        safe_log = safe_log.encode('ascii', errors='replace').decode('ascii')
                        yield f"data: {safe_log}\n\n"
                    last_index = len(logs)
                
                if training_jobs[job_id].status in [ModelStatus.COMPLETED, ModelStatus.FAILED]:
                    yield f"data: [DONE]\n\n"
                    break
            await asyncio.sleep(0.5)
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@router.get("/jobs", response_model=List[TrainingStatus])
async def list_training_jobs(current_user: str = Depends(get_current_user)):
    # Sanitize all jobs before returning
    sanitized_jobs = []
    for job in training_jobs.values():
        # Create a copy to avoid modifying original
        job_copy = job.model_copy()
        if job_copy.logs:
            # Triple sanitization for each log
            sanitized_logs = []
            for log in job_copy.logs:
                safe_log = sanitize_output(str(log))
                safe_log = safe_log.encode('ascii', errors='replace').decode('ascii')
                sanitized_logs.append(safe_log)
            job_copy.logs = sanitized_logs
        sanitized_jobs.append(job_copy)
    return sanitized_jobs
