import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    APP_NAME: str = "PromptML"
    VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    MODELS_DIR: Path = BASE_DIR / "models"
    
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "mistral:latest"
    OLLAMA_TIMEOUT: int = 60
    
    AUTH_SECRET_KEY: str = "promptml-secret-key-change-in-production"
    AUTH_ALGORITHM: str = "HS256"
    AUTH_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    
    TRAIN_TEST_SPLIT: float = 0.2
    RANDOM_STATE: int = 42
    CV_FOLDS: int = 3
    
    CLASSIFICATION_MODELS: list = ["logistic_regression", "random_forest"]
    REGRESSION_MODELS: list = ["linear_regression", "random_forest"]
    
    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()

for dir_path in [settings.UPLOAD_DIR, settings.MODELS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)
