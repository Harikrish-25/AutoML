import sys
sys.path.insert(0, r'D:\MLOps\PromptML\backend')
from app.services.llm_service import llm_service

# Test 1: Clean JSON
test1 = '{"task_type": "classification", "target_column": "species", "features": ["sepal_length", "sepal_width"], "preprocessing": {"missing_values": "mean", "encoding": "onehot"}, "models": ["random_forest", "xgboost"]}'
result1 = llm_service._parse_response(test1)
print(f'Test 1 (clean JSON): {"PASS" if result1 and result1.task_type.value == "classification" else "FAIL"} - {result1.task_type.value if result1 else None}')

# Test 2: JSON in markdown code block
test2 = '```json\n{"task_type": "regression", "target_column": "price", "features": ["area", "bedrooms"], "preprocessing": {"missing_values": "mean", "encoding": "onehot"}, "models": ["linear_regression", "random_forest"]}\n```'
result2 = llm_service._parse_response(test2)
print(f'Test 2 (markdown json): {"PASS" if result2 and result2.task_type.value == "regression" else "FAIL"} - {result2.task_type.value if result2 else None}')

# Test 3: Conversational text before JSON
test3 = 'Sure, I can help with that. Here is the configuration:\n\n{"task_type": "classification", "target_column": "label", "features": ["x1", "x2"], "preprocessing": {"missing_values": "mean", "encoding": "label"}, "models": ["logistic_regression"]}'
result3 = llm_service._parse_response(test3)
print(f'Test 3 (text before JSON): {"PASS" if result3 and result3.task_type.value == "classification" else "FAIL"} - {result3.task_type.value if result3 else None}')

# Test 4: JSON in plain code block
test4 = '```\n{"task_type": "classification", "target_column": "y", "features": ["a", "b"], "preprocessing": {"missing_values": "mean", "encoding": "onehot"}, "models": ["random_forest"]}\n```'
result4 = llm_service._parse_response(test4)
print(f'Test 4 (plain code block): {"PASS" if result4 else "FAIL"} - {result4.task_type.value if result4 else None}')

# Test 5: Empty response
test5 = ''
result5 = llm_service._parse_response(test5)
print(f'Test 5 (empty): {"PASS" if result5 is None else "FAIL"}')

# Test 6: No braces at all
test6 = 'I understand you want to classify data. Let me think about this.'
result6 = llm_service._parse_response(test6)
print(f'Test 6 (no braces): {"PASS" if result6 is None else "FAIL"}')

# Test 7: Trailing commas (common LLM mistake)
test7 = '{"task_type": "classification", "target_column": "target", "features": ["f1", "f2",], "preprocessing": {"missing_values": "mean", "encoding": "onehot",}, "models": ["random_forest",]}'
result7 = llm_service._parse_response(test7)
print(f'Test 7 (trailing commas): {"PASS" if result7 else "FAIL"} - {result7.task_type.value if result7 else None}')

# Test 8: Model name normalization
test8 = '{"task_type": "classification", "target_column": "y", "features": ["x"], "preprocessing": {}, "models": ["RandomForest", "XGBoost", "Logistic"]}'
result8 = llm_service._parse_response(test8)
expected = {"random_forest", "xgboost", "logistic_regression"}
print(f'Test 8 (model names): {"PASS" if result8 and set(result8.models) == expected else "FAIL"} - {result8.models if result8 else None}')

# Test 9: Nested JSON with text around it
test9 = 'Here is your config:\n```json\n{\n  "task_type": "classification",\n  "target_column": "species",\n  "features": ["sepal_length", "sepal_width", "petal_length", "petal_width"],\n  "preprocessing": {\n    "missing_values": "mean",\n    "encoding": "onehot"\n  },\n  "models": ["random_forest", "xgboost"]\n}\n```\nHope this helps!'
result9 = llm_service._parse_response(test9)
print(f'Test 9 (nested with text): {"PASS" if result9 and result9.task_type.value == "classification" and len(result9.features) == 4 else "FAIL"} - {result9.task_type.value if result9 else None}')

print('\nAll tests completed!')
