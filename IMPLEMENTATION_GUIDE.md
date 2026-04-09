# PromptML Implementation Guide: Code Generation and Download Feature

## Overview

This document describes the implementation of the **Best Model Detection with Ollama Code Generation** feature. The system now:

1. **Analyzes uploaded datasets** to select the best model
2. **Generates production-ready model code** using Ollama (LLM)
3. **Packages everything** into a downloadable ZIP file

---

## Complete Workflow

```
User Dataset Upload
        ↓
    ┌───────────────────────────────────────┐
    │  1. Data Analysis & Schema Detection  │
    │     (analyzer.infer_task_type)        │
    └───────────────────────────────────────┘
        ↓
    ┌───────────────────────────────────────┐
    │  2. LLM Configuration Generation      │
    │     (llm_service.generate_config)     │
    │     - Target column detection         │
    │     - Feature selection               │
    │     - Model suggestions               │
    └───────────────────────────────────────┘
        ↓
    ┌───────────────────────────────────────┐
    │  3. Multiple Model Training           │
    │     (trainer.train_all_models)        │
    │     - Logistic Regression             │
    │     - Random Forest                   │
    │     - XGBoost                         │
    └───────────────────────────────────────┘
        ↓
    ┌───────────────────────────────────────┐
    │  4. Model Evaluation                  │
    │     (evaluator.evaluate)              │
    │     - Calculate Metrics               │
    │     - Feature Importance              │
    │     - Training Time                   │
    └───────────────────────────────────────┘
        ↓
    ┌───────────────────────────────────────┐
    │  5. Best Model Selection              │
    │     (evaluator.compare_models)        │
    │     ✓ Highest Accuracy/RMSE          │
    └───────────────────────────────────────┘
        ↓
    ┌───────────────────────────────────────┐
    │  6. OLLAMA CODE GENERATION ★          │
    │     (llm_service.generate_model_code) │
    │     - Generate Python module          │
    │     - Include class definitions       │
    │     - Add docstrings & type hints     │
    │     - Production-ready code           │
    └───────────────────────────────────────┘
        ↓
    ┌───────────────────────────────────────┐
    │  7. Model Packaging                   │
    │     (model_storage.save_model)        │
    │     - Save model.pkl                  │
    │     - Save preprocessor.pkl           │
    │     - Save config.json                │
    │     - Save metrics.json               │
    │     - Save feature_importance.json    │
    │     - Save model_code.py ★            │
    └───────────────────────────────────────┘
        ↓
    ┌───────────────────────────────────────┐
    │  8. ZIP Package Creation              │
    │     (download route)                  │
    │     Includes:                         │
    │     - model.pkl                       │
    │     - preprocessor.pkl                │
    │     - model_code.py ★                 │
    │     - predict.py (universal)          │
    │     - config.json                     │
    │     - metrics.json                    │
    │     - feature_importance.json         │
    │     - requirements.txt                │
    │     - README.md                       │
    │     - sample_input.json               │
    └───────────────────────────────────────┘
        ↓
    User Download ZIP Package ✓
```

★ = New or Enhanced Features

---

## Key Changes Made

### 1. **LLM Service Enhancement** (`app/services/llm_service.py`)

#### New Method: `generate_model_code()`

```python
async def generate_model_code(
    best_model: str,                      # Name of best model (e.g., 'random_forest')
    task_type: str,                       # 'classification' or 'regression'
    features: list,                       # List of feature names
    target_column: str,                   # Target variable name
    dataset_info: Dict[str, Any]         # Additional dataset metadata
) -> Optional[str]:
```

**Purpose:**
- Uses Ollama to generate production-ready Python code for the best model
- Generates complete class definitions with docstrings
- Includes type hints, error handling, and validation
- Returns clean Python code ready to use

**Example Generated Code Structure:**
```python
class ModelPredictor:
    def __init__(self, model_dir):
        # Load model and preprocessor
        
    def predict(self, input_data):
        # Handle preprocessing and prediction
        
    def batch_predict(self, data):
        # Handle batch predictions
```

#### Helper Method: `_extract_python_code()`

Handles various response formats from Ollama:
- Extracts code from markdown blocks (```python...```)
- Handles plain Python code responses
- Validates response contains actual Python

---

### 2. **Training Route Enhancement** (`app/routes/train.py`)

#### Code Generation Step
After best model selection, the system now:

1. **Logs the action:**
   ```
   Logs: "Generating model code using Ollama..."
   ```

2. **Calls Ollama:**
   ```python
   generated_code = await llm_service.generate_model_code(
       best_model=best_name,
       task_type=llm_config.task_type.value,
       features=llm_config.features,
       target_column=llm_config.target_column,
       dataset_info={...}
   )
   ```

3. **Handles errors gracefully:**
   - If code generation fails, system falls back to template
   - Logs error message for debugging

4. **Passes to storage:**
   ```python
   model_dir = model_storage.save_model(
       job_id,
       trained_models,
       preprocessor_obj,
       config_dict,
       best_metrics.model_dump(),
       feature_importance_dict,
       generated_code  # ← NEW PARAMETER
   )
   ```

---

### 3. **Model Storage Enhancement** (`app/services/model_service.py`)

#### Updated `save_model()` Method

```python
def save_model(
    self,
    model_id: str,
    model: Any,
    preprocessor: Preprocessor,
    config: Dict[str, Any],
    metrics: Dict[str, Any],
    feature_importance: Dict[str, float],
    generated_code: Optional[str] = None  # ← NEW PARAMETER
) -> Path:
```

**New Logic:**
```python
# Save generated model code if available
if generated_code:
    with open(model_dir / "model_code.py", "w") as f:
        f.write(generated_code)
```

**Saved Directory Structure:**
```
models/{job_id}/
├── model.pkl                    # Trained model
├── preprocessor.pkl             # Preprocessor pipeline
├── config.json                  # Configuration
├── metrics.json                 # Performance metrics
├── feature_importance.json     # Feature weights
└── model_code.py               # ★ Ollama-generated code
```

---

### 4. **Download Route Enhancement** (`app/routes/download.py`)

#### Includes Generated Code
```python
# Include generated model code if it exists
model_code_path = model_dir / "model_code.py"
if model_code_path.exists():
    with open(model_code_path, "r") as f:
        zf.writestr("model_code.py", f.read())
```

#### Enhanced ZIP Contents

The downloadable ZIP now includes:

| File | Purpose |
|------|---------|
| **model.pkl** | Trained scikit-learn model |
| **preprocessor.pkl** | Data preprocessing pipeline |
| **model_code.py** | ★ Ollama-generated model code |
| **predict.py** | Universal prediction interface (enhanced) |
| **config.json** | Model configuration |
| **metrics.json** | Performance metrics |
| **feature_importance.json** | Feature contributions |
| **requirements.txt** | Python dependencies |
| **README.md** | Comprehensive documentation |
| **sample_input.json** | Example input data |

#### Enhanced `predict.py`

The generated predict.py now includes:
- Comprehensive docstrings
- Type hints for all methods
- Input validation
- Support for both dict and DataFrame inputs
- Batch prediction support
- Probability prediction support (for classification)

---

## Configuration

### Ollama Settings (`app/config.py`)

```python
OLLAMA_BASE_URL: str = "http://localhost:11434"    # Ollama server URL
OLLAMA_MODEL: str = "mistral:latest"                # LLM model to use
OLLAMA_TIMEOUT: int = 300                           # Timeout in seconds
```

### Prompt Engineering

Code generation uses optimized prompts with:
- **Temperature: 0.3** (focused, consistent outputs)
- **Max tokens: 2000** (sufficient for full module)
- **Top-p: 0.9** (controlled randomness)
- **Top-k: 40** (limited token choices)

---

## Usage Flow (Frontend)

### Step 1: Upload Dataset
```
POST /api/upload with CSV file
↓
Returns: DatasetInfo with preview
```

### Step 2: Start Training
```
POST /api/train with {dataset_id, prompt}
↓
Returns: {job_id, status: 'pending'}
```

### Step 3: Monitor Progress
```
GET /api/jobs/{job_id}/status (polling every 2s)
↓
When status == 'completed', show:
  - Best Model Name
  - Metrics (Accuracy, F1, etc.)
  - Training Results
```

### Step 4: Download Model Package
```
GET /api/download/{job_id}
↓
Returns: ZIP file with complete package
```

---

## Testing the Implementation

### 1. **Prerequisites**

Ensure Ollama is running:
```bash
# Terminal 1: Start Ollama
ollama serve

# Terminal 2: Pull a model
ollama pull mistral:latest
```

### 2. **Backend Testing**

```bash
cd d:\MLOps\PromptML\backend

# Activate environment
.\venv\Scripts\activate

# Installing required packages if needed
pip install -r requirements.txt

# Start the server
uvicorn run:app --reload
```

### 3. **Test the Complete Flow**

```python
import requests
import json

BASE_URL = "http://localhost:8000/api"

# 1. Login
auth_response = requests.post(
    f"{BASE_URL}/auth",
    json={"username": "admin", "password": "promptml123"}
)
token = auth_response.json()['access_token']
headers = {"Authorization": f"Bearer {token}"}

# 2. Upload dataset
files = {'file': open('test_data.csv', 'rb')}
dataset_response = requests.post(
    f"{BASE_URL}/upload",
    files=files,
    headers=headers
)
dataset_id = dataset_response.json()['id']

# 3. Start training
train_response = requests.post(
    f"{BASE_URL}/train",
    json={"dataset_id": dataset_id, "prompt": "Find the best model"},
    headers=headers
)
job_id = train_response.json()['job_id']

# 4. Poll for completion
import time
while True:
    status_response = requests.get(
        f"{BASE_URL}/jobs/{job_id}/status",
        headers=headers
    )
    status = status_response.json()['status']
    
    if status == 'completed':
        # Show results
        data = status_response.json()
        print(f"Best Model: {data['best_model']['model_name']}")
        print(f"Accuracy: {data['best_model']['metrics']['accuracy']}")
        break
    elif status == 'failed':
        print("Training failed!")
        print(status_response.json()['logs'])
        break
    
    time.sleep(2)

# 5. Download package
download_response = requests.get(
    f"{BASE_URL}/download/{job_id}",
    headers=headers
)
with open('model_package.zip', 'wb') as f:
    f.write(download_response.content)
```

### 4. **Verify Generated Code**

After downloading:
```bash
# Extract
unzip model_package.zip

# Check generated code
cat model_code.py

# Check the predict.py
cat predict.py

# Test prediction
python predict.py
```

---

## Troubleshooting

### Issue: Code generation returns empty

**Solutions:**
1. Check Ollama is running: `ollama serve`
2. Verify model is available: `ollama list`
3. Check logs in training status
4. Verify OLLAMA_BASE_URL in config matches your setup
5. Increase OLLAMA_TIMEOUT if network is slow

### Issue: "Connection refused" when calling Ollama

**Solutions:**
```bash
# Make sure Ollama is running
ollama serve

# Verify connectivity
curl http://localhost:11434/api/tags

# Check firewall/network settings
```

### Issue: Generated code has syntax errors

**Solutions:**
1. System uses `_extract_python_code()` to clean output
2. Check if Ollama model is appropriate (mistral works well)
3. Try with more specific prompts
4. Review OLLAMA_TIMEOUT and temperature settings

### Issue: ZIP file missing model_code.py

**Expected Behavior:**
- If code generation fails, `predict.py` template is still included
- Always check logs for generation errors
- The system gracefully falls back to template

---

## Performance Considerations

### Code Generation Time
- Typical: 10-30 seconds
- Depends on: Model size, system resources, Ollama performance
- Timeout: 300 seconds (5 minutes)

### Optimization Tips
1. **Use lightweight Ollama models** for faster generation
   ```python
   OLLAMA_MODEL = "neural-chat:latest"  # Lighter than mistral
   ```

2. **Adjust temperature for speed**
   - Higher temperature = faster but less consistent
   - Lower temperature = slower but more consistent

3. **Batch training runs** to reuse models

---

## Future Enhancements

1. **Custom code templates** per model type
2. **Model-specific optimizations** from LLM
3. **API endpoint generation** (FastAPI auto-generation)
4. **Docker containerization** of generated code
5. **Model versioning** with code history
6. **A/B testing** utilities in generated code
7. **Monitoring/logging** code generation
8. **Auto-documentation** with examples

---

## Files Modified

| File | Changes | Purpose |
|------|---------|---------|
| `app/services/llm_service.py` | + `generate_model_code()` method | Generate model code from LLM |
| `app/routes/train.py` | + Code generation step before save | Trigger code generation after training |
| `app/services/model_service.py` | + `generated_code` parameter to `save_model()` | Persist generated code |
| `app/routes/download.py` | + Include model_code.py in ZIP | Package generated code |

---

## Summary

The implementation provides a complete end-to-end workflow for:

✅ **Automated model selection** - Best model detection  
✅ **Code generation** - Ollama-powered Python code creation  
✅ **Package creation** - Complete downloadable ZIP  
✅ **Production readiness** - Enhanced predict.py with validation  
✅ **Error handling** - Graceful fallbacks for code generation failures  
✅ **Documentation** - Comprehensive README in package  

Users can now download a complete, production-ready model package with Ollama-generated code!
