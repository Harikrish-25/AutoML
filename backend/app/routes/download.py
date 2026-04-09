import zipfile
import json
from pathlib import Path
from io import BytesIO
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse

from app.main import get_current_user
from app.services.model_service import model_storage

router = APIRouter(prefix="/api", tags=["download"])

def generate_pdf_report(model_id: str, config: dict, metrics: dict, feature_importance: dict, all_results: list) -> str:
    task_type = config.get("task_type", "classification")
    
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>PromptML Model Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; color: #333; }}
        h1 {{ color: #2563eb; border-bottom: 2px solid #2563eb; padding-bottom: 10px; }}
        h2 {{ color: #4b5563; margin-top: 30px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
        th {{ background-color: #2563eb; color: white; }}
        tr:nth-child(even) {{ background-color: #f9fafb; }}
        .metric-card {{ display: inline-block; padding: 15px 25px; margin: 10px; background: #f3f4f6; border-radius: 8px; }}
        .metric-value {{ font-size: 24px; font-weight: bold; color: #2563eb; }}
        .metric-label {{ font-size: 14px; color: #6b7280; }}
        .feature-item {{ padding: 8px; margin: 5px 0; background: #f3f4f6; border-radius: 4px; }}
        .footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; color: #6b7280; font-size: 12px; }}
    </style>
</head>
<body>
    <h1>PromptML Model Report</h1>
    <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    <p><strong>Model ID:</strong> {model_id[:8]}...</p>
    
    <h2>Model Information</h2>
    <table>
        <tr><th>Property</th><th>Value</th></tr>
        <tr><td>Task Type</td><td>{task_type}</td></tr>
        <tr><td>Target Column</td><td>{config.get('target_column', 'N/A')}</td></tr>
        <tr><td>Best Model</td><td>{config.get('best_model', 'N/A')}</td></tr>
        <tr><td>Number of Features</td><td>{len(config.get('features', []))}</td></tr>
    </table>
    
    <h2>Model Performance Metrics</h2>
"""
    
    if task_type == "classification":
        html += f"""
    <div class="metric-card">
        <div class="metric-value">{metrics.get('accuracy', 'N/A'):.4f}</div>
        <div class="metric-label">Accuracy</div>
    </div>
    <div class="metric-card">
        <div class="metric-value">{metrics.get('precision', 'N/A'):.4f}</div>
        <div class="metric-label">Precision</div>
    </div>
    <div class="metric-card">
        <div class="metric-value">{metrics.get('recall', 'N/A'):.4f}</div>
        <div class="metric-label">Recall</div>
    </div>
    <div class="metric-card">
        <div class="metric-value">{metrics.get('f1_score', 'N/A'):.4f}</div>
        <div class="metric-label">F1 Score</div>
    </div>
"""
    else:
        html += f"""
    <div class="metric-card">
        <div class="metric-value">{metrics.get('r2_score', 'N/A'):.4f}</div>
        <div class="metric-label">R² Score</div>
    </div>
    <div class="metric-card">
        <div class="metric-value">{metrics.get('rmse', 'N/A'):.4f}</div>
        <div class="metric-label">RMSE</div>
    </div>
    <div class="metric-card">
        <div class="metric-value">{metrics.get('mae', 'N/A'):.4f}</div>
        <div class="metric-label">MAE</div>
    </div>
"""
    
    if all_results:
        html += """
    <h2>Model Comparison</h2>
    <table>
        <tr><th>Model</th>"""
        if task_type == "classification":
            html += "<th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1 Score</th>"
        else:
            html += "<th>R² Score</th><th>RMSE</th><th>MAE</th>"
        html += "<th>Training Time (s)</th></tr>"
        
        for result in all_results:
            m = result.get('metrics', {})
            html += f"<tr><td>{result.get('model_name', 'N/A')}</td>"
            if task_type == "classification":
                html += f"<td>{m.get('accuracy', 'N/A'):.4f}</td>" if m.get('accuracy') else "<td>N/A</td>"
                html += f"<td>{m.get('precision', 'N/A'):.4f}</td>" if m.get('precision') else "<td>N/A</td>"
                html += f"<td>{m.get('recall', 'N/A'):.4f}</td>" if m.get('recall') else "<td>N/A</td>"
                html += f"<td>{m.get('f1_score', 'N/A'):.4f}</td>" if m.get('f1_score') else "<td>N/A</td>"
            else:
                html += f"<td>{m.get('r2_score', 'N/A'):.4f}</td>" if m.get('r2_score') else "<td>N/A</td>"
                html += f"<td>{m.get('rmse', 'N/A'):.4f}</td>" if m.get('rmse') else "<td>N/A</td>"
                html += f"<td>{m.get('mae', 'N/A'):.4f}</td>" if m.get('mae') else "<td>N/A</td>"
            html += f"<td>{result.get('training_time', 0):.2f}</td></tr>"
        
        html += "</table>"
    
    if feature_importance:
        html += """
    <h2>Feature Importance (Top 10)</h2>
"""
        sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)[:10]
        for feature, importance in sorted_features:
            html += f'<div class="feature-item">{feature}: {importance:.4f}</div>'
    
    html += f"""
    <h2>Features Used</h2>
    <ul>
"""
    for f in config.get('features', []):
        html += f"<li>{f}</li>"
    
    html += """
    </ul>
    
    <div class="footer">
        <p>Report generated by PromptML - AI-Powered AutoML Platform</p>
    </div>
</body>
</html>"""
    
    return html

@router.get("/download/{model_id}")
async def download_model_package(model_id: str, current_user: str = Depends(get_current_user)):
    try:
        model_dir = model_storage.get_model_path(model_id)
        if not model_dir.exists():
            raise HTTPException(status_code=404, detail="Model not found")
        
        _, _, config, metrics, feature_importance = model_storage.load_model(model_id)
        
        buffer = BytesIO()
        
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.write(model_dir / "model.pkl", "model.pkl")
            zf.write(model_dir / "preprocessor.pkl", "preprocessor.pkl")
            
            config_zip = {
                "task_type": config["task_type"],
                "target_column": config["target_column"],
                "features": config["features"],
                "best_model": config["best_model"]
            }
            zf.writestr("config.json", json.dumps(config_zip, indent=2))
            
            zf.writestr("metrics.json", json.dumps(metrics, indent=2))
            zf.writestr("feature_importance.json", json.dumps(feature_importance, indent=2))
            
            requirements = """fastapi==0.109.0
uvicorn==0.27.0
pandas==2.2.0
numpy==1.26.3
scikit-learn==1.4.0
xgboost==2.0.3
joblib==1.3.2
pydantic==2.5.3
"""
            zf.writestr("requirements.txt", requirements)
            
            sample_input = {f: 0.0 for f in config["features"]}
            zf.writestr("sample_input.json", json.dumps(sample_input, indent=2))
            
            model_code_path = model_dir / "model_code.py"
            if model_code_path.exists():
                with open(model_code_path, "r") as f:
                    zf.writestr("model_code.py", f.read())
            
            predict_py = f'''import pandas as pd
import numpy as np
import joblib
import json
from pathlib import Path
from typing import Union, Dict, Any

class ModelPredictor:
    def __init__(self, model_dir: str = "."):
        self.model = joblib.load(Path(model_dir) / "model.pkl")
        self.preprocessor = joblib.load(Path(model_dir) / "preprocessor.pkl")
        
        with open(Path(model_dir) / "config.json") as f:
            self.config = json.load(f)
    
    def predict(self, input_data: Union[Dict[str, Any], pd.DataFrame]) -> Any:
        if isinstance(input_data, dict):
            input_df = pd.DataFrame([input_data])
        else:
            input_df = input_data
        
        for feature in self.config.get("features", []):
            if feature not in input_df.columns:
                raise ValueError(f"Missing required feature: {{feature}}")
        
        X = self.preprocessor.transform(input_df[self.config["features"]])
        prediction = self.model.predict(X)
        
        if self.preprocessor.target_encoder:
            prediction = self.preprocessor.target_encoder.inverse_transform(prediction.astype(int))
        
        return prediction[0] if len(prediction) == 1 else prediction

if __name__ == "__main__":
    predictor = ModelPredictor(".")
    
    with open("sample_input.json") as f:
        sample = json.load(f)
    
    result = predictor.predict(sample)
    print(f"Prediction: {{result}}")
'''
            zf.writestr("predict.py", predict_py)
            
            readme = f'''# PromptML Model Package

## Model Information
- Task Type: {config["task_type"]}
- Target Column: {config["target_column"]}
- Best Model: {config["best_model"]}

## Features ({len(config["features"])} total)
{chr(10).join(f"- {f}" for f in config["features"][:20])}{'...' if len(config["features"]) > 20 else ''}

## Metrics
```json
{json.dumps(metrics, indent=2)}
```

## Installation
```bash
pip install -r requirements.txt
```

## Usage
```python
from predict import ModelPredictor
import json

predictor = ModelPredictor(".")
input_data = {json.dumps({f: 0.0 for f in config["features"]}, indent=2)}
result = predictor.predict(input_data)
print(f"Prediction: {{result}}")
```
'''
            zf.writestr("README.md", readme)
        
        buffer.seek(0)
        
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="application/zip",
            headers={
                "Content-Disposition": f"attachment; filename=promptml_model_{model_id[:8]}.zip"
            }
        )
        
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Model not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/download/{model_id}/report")
async def download_pdf_report(model_id: str, current_user: str = Depends(get_current_user)):
    try:
        model_dir = model_storage.get_model_path(model_id)
        if not model_dir.exists():
            raise HTTPException(status_code=404, detail="Model not found")
        
        _, config, metrics, feature_importance = model_storage.load_model(model_id)[:4]
        
        all_results = []
        results_file = model_dir / "results.json"
        if results_file.exists():
            with open(results_file, "r") as f:
                all_results = json.load(f)
        
        html_report = generate_pdf_report(model_id, config, metrics, feature_importance, all_results)
        
        return StreamingResponse(
            iter([html_report]),
            media_type="text/html",
            headers={
                "Content-Disposition": f"attachment; filename=promptml_report_{model_id[:8]}.html"
            }
        )
        
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Model not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))