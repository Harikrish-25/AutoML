# PromptML - AI-Powered AutoML Platform

![PromptML Banner](https://img.shields.io/badge/PromptML-AutoML-blue)
![Python](https://img.shields.io/badge/Python-3.9+-green)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-red)
![React](https://img.shields.io/badge/React-18.2-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

PromptML is a full-stack AI-powered AutoML web application that allows users to generate machine learning models using natural language prompts and CSV datasets.

## Features

- **Natural Language Interface**: Describe your ML task in plain English
- **Automatic Model Selection**: System automatically selects the best algorithms
- **Multiple ML Models**: Supports Logistic Regression, Random Forest, XGBoost, Linear Regression
- **Real-time Training Logs**: Watch the training process with live logs
- **Model Comparison**: Compare all trained models side-by-side
- **Feature Importance**: Visualize feature importance charts
- **Model Testing**: Test models with your own data
- **Model Download**: Download complete model packages for deployment
- **LLM Integration**: Uses Ollama with Mistral for intelligent task understanding

## Tech Stack

### Backend
- Python 3.9+
- FastAPI
- Scikit-learn
- XGBoost
- Pandas, NumPy
- Joblib
- Ollama (Mistral)

### Frontend
- React 18
- Vite
- Tailwind CSS
- Recharts
- Radix UI / ShadCN

## Prerequisites

- Python 3.9 or higher
- Node.js 18 or higher
- Ollama (for LLM integration)

## Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd PromptML
```

### 2. Setup Ollama (LLM Integration)

#### Windows
Run the setup script:
```cmd
scripts\setup_ollama.bat
```

#### macOS/Linux
```bash
chmod +x scripts/setup_ollama.sh
./scripts/setup_ollama.sh
```

Or manually:
```bash
# Install Ollama (macOS)
brew install ollama

# Pull Mistral model
ollama pull mistral
```

### 3. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the server
python run.py
```

The backend will start at `http://localhost:8000`

### 4. Frontend Setup

Open a new terminal:

```bash
cd frontend

# Install dependencies
npm install

# Run the development server
npm run dev
```

The frontend will start at `http://localhost:3000`

### 5. Access the Application

1. Open your browser to `http://localhost:3000`
2. Login with default credentials:
   - Username: `admin`
   - Password: `promptml123`

## Usage

### 1. Upload Dataset

Click the upload area or drag & drop a CSV file. The system will display:
- Data preview (first 10 rows)
- Column information and data types
- Missing value counts

### 2. Describe Your Task

Enter a natural language description of your ML task:

Examples:
- "Predict house prices based on square footage and location"
- "Classify emails as spam or not spam"
- "Predict student grades based on study hours"
- "Identify customer churn based on usage patterns"

### 3. Train Models

Click "Generate Model" to start training. The system will:
- Analyze your dataset
- Detect task type (classification/regression)
- Select appropriate features
- Train multiple models
- Compare and select the best one

### 4. View Results

After training completes, you'll see:
- Best model name and metrics
- Comparison table of all models
- Feature importance chart
- Training logs

### 5. Test Your Model

Navigate to the Test page to:
- Enter feature values
- Get instant predictions
- View prediction history

### 6. Download Model Package

Download a complete deployment package containing:
- `model.pkl` - Trained model
- `preprocessor.pkl` - Data preprocessor
- `config.json` - Model configuration
- `metrics.json` - Performance metrics
- `predict.py` - Standalone prediction script
- `requirements.txt` - Dependencies

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth` | Login |
| POST | `/api/upload` | Upload CSV dataset |
| GET | `/api/datasets` | List all datasets |
| GET | `/api/datasets/{id}` | Get dataset details |
| POST | `/api/train` | Start training job |
| GET | `/api/jobs/{id}/status` | Get training status |
| GET | `/api/jobs/{id}/logs` | Stream training logs |
| GET | `/api/models` | List trained models |
| GET | `/api/models/{id}` | Get model details |
| POST | `/api/predict/{id}` | Make prediction |
| GET | `/api/download/{id}` | Download model package |

## Project Structure

```
PromptML/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app entry
│   │   ├── config.py         # Configuration
│   │   ├── models/
│   │   │   └── schemas.py     # Pydantic models
│   │   ├── routes/
│   │   │   ├── upload.py      # Dataset upload
│   │   │   ├── train.py       # Training endpoints
│   │   │   ├── predict.py     # Prediction endpoints
│   │   │   └── download.py    # Model download
│   │   ├── services/
│   │   │   ├── dataset_service.py
│   │   │   ├── llm_service.py
│   │   │   └── model_service.py
│   │   └── ml/
│   │       ├── analyzer.py    # Dataset analysis
│   │       ├── trainer.py      # Model training
│   │       └── evaluator.py    # Model evaluation
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Upload.tsx
│   │   │   ├── PromptInput.tsx
│   │   │   ├── ModelTable.tsx
│   │   │   ├── FeatureChart.tsx
│   │   │   ├── TrainingLogs.tsx
│   │   │   └── MetricsCard.tsx
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Test.tsx
│   │   │   └── Login.tsx
│   │   ├── services/
│   │   │   └── api.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── scripts/
│   ├── setup_ollama.bat
│   └── setup_ollama.sh
└── README.md
```

## Configuration

Backend configuration can be modified in `backend/app/config.py`:

```python
# Ollama settings
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "mistral"

# Auth settings
DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "promptml123"

# Training settings
TRAIN_TEST_SPLIT = 0.2
RANDOM_STATE = 42
```

## Troubleshooting

### Ollama Connection Issues

If the LLM service fails, the system automatically falls back to automatic configuration.

To check if Ollama is running:
```bash
curl http://localhost:11434/api/tags
```

### Model Training Fails

1. Check the training logs for errors
2. Ensure your CSV file has a valid format
3. Make sure the target column exists

### Frontend Build Issues

```bash
cd frontend
rm -rf node_modules
npm install
```

## Development

### Running Tests

```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test
```

### Building for Production

```bash
# Frontend
cd frontend
npm run build

# Backend
cd backend
pip install -r requirements.txt
python run.py
```

## License

MIT License - see LICENSE file for details

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

If you encounter any issues, please open an issue on the repository.
