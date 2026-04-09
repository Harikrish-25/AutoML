# Fix Windows console encoding for Unicode - MUST be at the very top before any other imports
import sys
import os

if sys.platform == 'win32':
    # Set console to UTF-8
    os.system('chcp 65001 > nul 2>&1')
    # Set environment variable for Python to use UTF-8 encoding
    os.environ['PYTHONIOENCODING'] = 'utf-8'

import uvicorn

# Change to backend directory
os.chdir(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_level="info"
    )