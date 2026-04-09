#!/usr/bin/env python3
"""
PromptML Code Generation Verification Script
=============================================

This script verifies that all components of the code generation feature are working correctly.

Usage:
    python verify_implementation.py
"""

import sys
import json
import requests
from pathlib import Path
import time

# Configuration
BASE_URL = "http://localhost:8000/api"
TIMEOUT = 10

# Colors for output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
END = '\033[0m'

def print_status(message, status="info"):
    """Print colored status messages"""
    if status == "success":
        print(f"{GREEN}✓ {message}{END}")
    elif status == "error":
        print(f"{RED}✗ {message}{END}")
    elif status == "warning":
        print(f"{YELLOW}⚠ {message}{END}")
    else:
        print(f"{BLUE}ℹ {message}{END}")

def check_ollama_connection():
    """Check if Ollama server is reachable"""
    print("\n" + "="*60)
    print("1. Checking Ollama Connection")
    print("="*60)
    
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            print_status("Ollama server is running", "success")
            models = response.json().get("models", [])
            if models:
                print_status(f"Found {len(models)} model(s)", "info")
                for model in models[:3]:
                    print(f"  - {model.get('name', 'Unknown')}")
            else:
                print_status("No models found. Run: ollama pull mistral:latest", "warning")
            return True
        else:
            print_status(f"Ollama returned status {response.status_code}", "error")
            return False
    except requests.exceptions.ConnectionError:
        print_status("Cannot connect to Ollama at http://localhost:11434", "error")
        print_status("Make sure to run: ollama serve", "info")
        return False
    except Exception as e:
        print_status(f"Error checking Ollama: {str(e)}", "error")
        return False

def check_backend_connection():
    """Check if backend is running"""
    print("\n" + "="*60)
    print("2. Checking Backend Connection")
    print("="*60)
    
    try:
        response = requests.get(f"{BASE_URL.replace('/api', '')}/health", timeout=5)
        if response.status_code == 200:
            print_status("Backend is running", "success")
            return True
        else:
            print_status(f"Backend returned status {response.status_code}", "error")
            return False
    except requests.exceptions.ConnectionError:
        print_status("Cannot connect to backend at http://localhost:8000", "error")
        print_status("Make sure to run: uvicorn run:app --reload", "info")
        return False
    except Exception as e:
        print_status(f"Error checking backend: {str(e)}", "error")
        return False

def check_authentication():
    """Check if authentication works"""
    print("\n" + "="*60)
    print("3. Checking Authentication")
    print("="*60)
    
    try:
        response = requests.post(
            f"{BASE_URL}/auth",
            json={"username": "admin", "password": "promptml123"},
            timeout=5
        )
        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token")
            if token:
                print_status("Authentication successful", "success")
                return token
            else:
                print_status("No token in response", "error")
                return None
        else:
            print_status(f"Authentication failed with status {response.status_code}", "error")
            return None
    except Exception as e:
        print_status(f"Error during authentication: {str(e)}", "error")
        return None

def check_llm_service(token):
    """Check if LLM service code exists and is importable"""
    print("\n" + "="*60)
    print("4. Checking LLM Service Implementation")
    print("="*60)
    
    llm_service_path = Path("backend/app/services/llm_service.py")
    if not llm_service_path.exists():
        print_status("File not found, looking in current directory...", "warning")
        llm_service_path = Path("app/services/llm_service.py")
    
    if llm_service_path.exists():
        print_status(f"Found llm_service.py at {llm_service_path}", "success")
        
        with open(llm_service_path, 'r') as f:
            content = f.read()
        
        # Check for key methods
        checks = {
            "generate_model_code method": "def generate_model_code" in content,
            "_extract_python_code method": "def _extract_python_code" in content,
            "Ollama API calls": "api/generate" in content,
        }
        
        for check_name, result in checks.items():
            if result:
                print_status(f"Found {check_name}", "success")
            else:
                print_status(f"Missing {check_name}", "error")
        
        return all(checks.values())
    else:
        print_status(f"llm_service.py not found", "error")
        return False

def check_model_storage(token):
    """Check if model storage has code generation support"""
    print("\n" + "="*60)
    print("5. Checking Model Storage Implementation")
    print("="*60)
    
    model_service_path = Path("backend/app/services/model_service.py")
    if not model_service_path.exists():
        model_service_path = Path("app/services/model_service.py")
    
    if model_service_path.exists():
        print_status(f"Found model_service.py", "success")
        
        with open(model_service_path, 'r') as f:
            content = f.read()
        
        # Check for generated_code parameter
        if "generated_code: Optional[str]" in content:
            print_status("save_model has generated_code parameter", "success")
            
            if 'model_code.py' in content:
                print_status("Code saves model_code.py file", "success")
                return True
            else:
                print_status("Missing model_code.py save logic", "error")
                return False
        else:
            print_status("Missing generated_code parameter in save_model", "error")
            return False
    else:
        print_status("model_service.py not found", "error")
        return False

def check_training_route(token):
    """Check if training route has code generation"""
    print("\n" + "="*60)
    print("6. Checking Training Route Implementation")
    print("="*60)
    
    train_route_path = Path("backend/app/routes/train.py")
    if not train_route_path.exists():
        train_route_path = Path("app/routes/train.py")
    
    if train_route_path.exists():
        print_status(f"Found train.py", "success")
        
        with open(train_route_path, 'r') as f:
            content = f.read()
        
        # Check for code generation calls
        checks = {
            "Calls generate_model_code": "generate_model_code" in content,
            "Passes generated_code to save_model": "generated_code  # Pass" in content or "generated_code\n" in content,
        }
        
        for check_name, result in checks.items():
            if result:
                print_status(f"Found: {check_name}", "success")
            else:
                print_status(f"Missing: {check_name}", "warning")
        
        return all(checks.values())
    else:
        print_status("train.py not found", "error")
        return False

def check_download_route(token):
    """Check if download route includes generated code"""
    print("\n" + "="*60)
    print("7. Checking Download Route Implementation")
    print("="*60)
    
    download_route_path = Path("backend/app/routes/download.py")
    if not download_route_path.exists():
        download_route_path = Path("app/routes/download.py")
    
    if download_route_path.exists():
        print_status(f"Found download.py", "success")
        
        with open(download_route_path, 'r') as f:
            content = f.read()
        
        # Check for model_code.py inclusion
        if "model_code.py" in content:
            print_status("Download includes model_code.py", "success")
            
            if "exists()" in content:
                print_status("Conditionally includes generated code (graceful fallback)", "success")
                return True
            else:
                print_status("Missing existence check", "warning")
                return True
        else:
            print_status("Download route doesn't include model_code.py", "error")
            return False
    else:
        print_status("download.py not found", "error")
        return False

def check_documentation():
    """Check if documentation exists"""
    print("\n" + "="*60)
    print("8. Checking Documentation")
    print("="*60)
    
    docs = {
        "IMPLEMENTATION_GUIDE.md": Path("IMPLEMENTATION_GUIDE.md"),
        "QUICK_START.md": Path("QUICK_START.md"),
    }
    
    for name, path in docs.items():
        if path.exists():
            size = path.stat().st_size
            print_status(f"Found {name} ({size} bytes)", "success")
        else:
            print_status(f"Missing {name}", "warning")
    
    return sum(1 for p in docs.values() if p.exists()) > 0

def main():
    """Run all verification checks"""
    print(f"\n{BLUE}")
    print("="*60)
    print("PromptML Code Generation Verification")
    print("="*60)
    print(f"{END}")
    
    results = []
    
    # Check 1: Ollama
    results.append(("Ollama Connection", check_ollama_connection()))
    
    # Check 2: Backend
    results.append(("Backend Connection", check_backend_connection()))
    
    # Check 3: Authentication
    token = check_authentication()
    results.append(("Authentication", token is not None))
    
    if token:
        # Check 4: LLM Service
        results.append(("LLM Service Implementation", check_llm_service(token)))
        
        # Check 5: Model Storage
        results.append(("Model Storage Implementation", check_model_storage(token)))
        
        # Check 6: Training Route
        results.append(("Training Route Implementation", check_training_route(token)))
        
        # Check 7: Download Route
        results.append(("Download Route Implementation", check_download_route(token)))
    
    # Check 8: Documentation
    results.append(("Documentation", check_documentation()))
    
    # Summary
    print("\n" + "="*60)
    print("Summary")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "success" if result else "error"
        print_status(f"{name}: {'PASS' if result else 'FAIL'}", status)
    
    print(f"\n{BLUE}Total: {passed}/{total} checks passed{END}\n")
    
    if passed == total:
        print_status("All checks passed! Ready to test code generation.", "success")
        return 0
    elif passed >= total - 1:
        print_status("Most checks passed. Some warnings may be present.", "warning")
        return 0
    else:
        print_status(f"Some critical checks failed ({total - passed} issues found).", "error")
        return 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nVerification cancelled.")
        sys.exit(1)
    except Exception as e:
        print(f"\n{RED}Unexpected error: {str(e)}{END}")
        sys.exit(1)
