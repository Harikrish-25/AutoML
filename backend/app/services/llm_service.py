import json
import re
import httpx
from typing import Dict, Any, Optional

from app.config import settings
from app.models.schemas import TaskType, LLMConfig

class LLMService:
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.timeout = settings.OLLAMA_TIMEOUT
    
    async def generate_config(self, schema: Dict[str, Any], prompt: str) -> Optional[LLMConfig]:
        schema_str = self._format_schema(schema)
        
        system_prompt = """You are an expert AutoML engineer. You MUST output ONLY a valid JSON object - nothing else.

JSON FORMAT (output EXACTLY this structure):
{
    "task_type": "classification" or "regression",
    "target_column": "exact_column_name",
    "features": ["col1", "col2"],
    "preprocessing": {
        "missing_values": "mean",
        "encoding": "onehot"
    },
    "models": ["logistic_regression", "random_forest", "xgboost"]
}

RULES:
- task_type: "classification" for categorical target, "regression" for numeric
- target_column: MUST match a column name exactly from the schema
- features: ALL columns except target_column
- models: pick 2-3 from ["logistic_regression", "random_forest", "xgboost"] for classification or ["linear_regression", "random_forest", "xgboost"] for regression
- NO markdown, NO explanation, NO text before or after the JSON"""

        user_prompt = f"""Analyze this dataset and user request. Output ONLY the JSON config.

Dataset Schema:
{schema_str}

User Request: {prompt}

JSON output:"""

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Try chat API first (better for structured output)
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "stream": False,
                        "options": {
                            "temperature": 0.01,
                            "num_predict": 500,
                        }
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    # Chat API returns message.content
                    content = result.get("message", {}).get("content", "")
                    if not content:
                        # Fallback to generate API
                        content = await self._fallback_generate(schema_str, prompt)
                    
                    print(f"LLM Raw Response ({len(content)} chars): {content[:300]}...")
                    return self._parse_response(content)
                else:
                    print(f"LLM Chat API Error: Status {response.status_code}, trying generate API...")
                    # Fallback to generate API
                    content = await self._fallback_generate(schema_str, prompt)
                    if content:
                        print(f"LLM Fallback Response ({len(content)} chars): {content[:300]}...")
                        return self._parse_response(content)
        except httpx.TimeoutException:
            print("LLM Timeout: Request took too long")
        except Exception as e:
            print(f"LLM Error: {str(e)}")
        
        return None
    
    async def _fallback_generate(self, schema_str: str, prompt: str) -> str:
        """Fallback to generate API with [INST] tags."""
        system_prompt = """You are an expert AutoML engineer. Output ONLY valid JSON, nothing else.

Required JSON:
{
    "task_type": "classification" or "regression",
    "target_column": "column_name",
    "features": ["col1", "col2"],
    "preprocessing": {"missing_values": "mean", "encoding": "onehot"},
    "models": ["logistic_regression", "random_forest", "xgboost"]
}

NO markdown. NO explanation. ONLY JSON."""

        full_prompt = f"""Dataset Schema:
{schema_str}

User Request: {prompt}

JSON:"""

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": f"[INST] {system_prompt} [/INST]\n\n{full_prompt}",
                        "stream": False,
                        "options": {
                            "temperature": 0.01,
                            "num_predict": 500,
                        }
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("response", "")
        except Exception as e:
            print(f"Fallback generate error: {str(e)}")
        
        return ""
    
    def _format_schema(self, schema: Dict[str, Any]) -> str:
        lines = []
        for col in schema.get("columns", []):
            dtype = col.get("dtype", "unknown")
            unique = col.get("unique_values", "unknown")
            name = col.get("name", "unknown")
            lines.append(f"- {name}: {dtype} ({unique} unique values)")
        return "\n".join(lines)
    
    def _normalize_model_name(self, name: str) -> str:
        name = name.lower().replace(" ", "_").replace("-", "_")
        name_mapping = {
            "logistic_regression": "logistic_regression",
            "logistic": "logistic_regression",
            "logisticregression": "logistic_regression",
            "linear_regression": "linear_regression",
            "linear": "linear_regression",
            "linearregression": "linear_regression",
            "random_forest": "random_forest",
            "random_forest_classifier": "random_forest",
            "random_forest_regressor": "random_forest",
            "randomforest": "random_forest",
            "randomforestclassifier": "random_forest",
            "randomforestregressor": "random_forest",
            "xgboost": "xgboost",
            "xgb": "xgboost",
            "xgb_classifier": "xgboost",
            "xgb_regressor": "xgboost",
            "xgboostclassifier": "xgboost",
            "xgboostregressor": "xgboost",
            "decision_tree": "random_forest",
            "decision_tree_regressor": "random_forest",
            "lasso": "linear_regression",
            "ridge": "linear_regression",
            "gradient_boosting": "xgboost",
            "gradientboosting": "xgboost",
        }
        return name_mapping.get(name, "random_forest")
    
    def _parse_response(self, content: str) -> Optional[LLMConfig]:
        """Extract JSON from LLM response using multiple strategies."""
        try:
            content = content.strip()
            
            if not content:
                print("Empty response from LLM")
                return None
            
            json_str = None
            
            # Strategy 1: Extract from ```json ... ``` code block
            match = re.search(r'```json\s*\n?([\s\S]*?)\n?\s*```', content)
            if match:
                json_str = match.group(1).strip()
                print("JSON extracted from ```json code block")
            
            # Strategy 2: Extract from ``` ... ``` code block (no language tag)
            if json_str is None:
                match = re.search(r'```\s*\n?([\s\S]*?)\n?\s*```', content)
                if match:
                    candidate = match.group(1).strip()
                    if candidate.startswith('{'):
                        json_str = candidate
                        print("JSON extracted from ``` code block")
            
            # Strategy 3: Find JSON object using brace matching
            if json_str is None:
                json_str = self._extract_json_braces(content)
                if json_str:
                    print("JSON extracted using brace matching")
            
            # Strategy 4: Try the entire content as JSON
            if json_str is None:
                if content.startswith('{') and content.endswith('}'):
                    json_str = content
                    print("Using entire response as JSON")
            
            if json_str is None:
                print(f"No JSON found in response. Raw: {content[:200]}")
                return None
            
            # Clean up the JSON string
            json_str = json_str.strip()
            # Remove trailing commas (common LLM mistake)
            json_str = re.sub(r',\s*([}\]])', r'\1', json_str)
            # Remove any remaining markdown artifacts
            json_str = json_str.lstrip('`').rstrip('`').strip()
            
            data = json.loads(json_str)
            
            task_type_str = data.get("task_type", "classification")
            if task_type_str not in ["classification", "regression"]:
                task_type_str = "classification"
            
            raw_models = data.get("models", ["random_forest"])
            if not raw_models:
                raw_models = ["random_forest"]
            normalized_models = [self._normalize_model_name(str(m)) for m in raw_models]
            normalized_models = list(dict.fromkeys(normalized_models))
            
            if len(normalized_models) > 3:
                normalized_models = normalized_models[:3]
            
            return LLMConfig(
                task_type=TaskType(task_type_str),
                target_column=str(data.get("target_column", "")),
                features=data.get("features", []),
                preprocessing=data.get("preprocessing", {}),
                models=normalized_models
            )
        except json.JSONDecodeError as e:
            print(f"JSON Parse Error: {e}")
            return None
        except Exception as e:
            print(f"Parse Error: {e}")
            return None
    
    def _extract_json_braces(self, text: str) -> Optional[str]:
        """Extract a complete JSON object using brace matching."""
        start = text.find('{')
        if start == -1:
            return None
        
        depth = 0
        in_string = False
        escape_next = False
        
        for i in range(start, len(text)):
            char = text[i]
            
            if escape_next:
                escape_next = False
                continue
            
            if char == '\\':
                escape_next = True
                continue
            
            if char == '"' and not escape_next:
                in_string = not in_string
                continue
            
            if in_string:
                continue
            
            if char == '{':
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0:
                    return text[start:i+1]
        
        return None
    
    async def generate_model_code(
        self,
        best_model: str,
        task_type: str,
        features: list,
        target_column: str,
        dataset_info: Dict[str, Any]
    ) -> Optional[str]:
        """
        Generate Python model code using Ollama based on the best model and dataset characteristics.
        """
        model_type_desc = "classification" if task_type == "classification" else "regression"
        
        system_prompt = """You are an expert Python ML engineer. Generate production-ready Python code for a trained machine learning model.
The code should:
1. Load the preprocessor and model pickle files
2. Include data preprocessing logic
3. Include prediction functions
4. Include error handling
5. Be well-documented with docstrings
6. Use type hints
7. Output ONLY valid Python code, no markdown or explanations"""

        full_prompt = f"""Generate a complete Python module for the following trained model:

Model Type: {best_model}
Task Type: {model_type_desc}
Target Column: {target_column}
Features: {', '.join(features[:10])}{'...' if len(features) > 10 else ''}
Number of Features: {len(features)}

The generated code should:
1. Define a ModelPredictor class that loads the model and preprocessor
2. Include predict() method for single predictions
3. Include batch_predict() method for multiple predictions
4. Include proper error handling and validation
5. Include docstrings and type hints
6. Be compatible with the sklearn pipeline and joblib serialization

Generate the complete train_model.py or model_predictor.py file:"""

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": f"[INST] {system_prompt} [/INST]\n\n{full_prompt}",
                        "stream": False,
                        "options": {
                            "temperature": 0.3,
                            "num_predict": 2000,
                            "top_p": 0.9,
                            "top_k": 40
                        }
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    content = result.get("response", "")
                    print(f"Generated model code length: {len(content)} chars")
                    return self._extract_python_code(content)
                else:
                    print(f"Code generation error: Status {response.status_code}")
        except httpx.TimeoutException:
            print("Code generation timeout")
        except Exception as e:
            print(f"Code generation error: {str(e)}")
        
        return None
    
    def _extract_python_code(self, content: str) -> Optional[str]:
        """
        Extract valid Python code from LLM response, removing markdown formatting.
        """
        # Try to extract from markdown code blocks first
        if "```python" in content:
            start = content.find("```python") + len("```python")
            end = content.find("```", start)
            if end != -1:
                return content[start:end].strip()
        
        if "```" in content:
            parts = content.split("```")
            if len(parts) >= 2:
                code = parts[1]
                if code.startswith("python"):
                    code = code[6:].lstrip()
                return code.strip()
        
        # If no markdown blocks, return as-is if it looks like Python
        if "import" in content or "def " in content or "class " in content:
            return content.strip()
        
        return None
    
    async def check_connection(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except:
            return False

llm_service = LLMService()
