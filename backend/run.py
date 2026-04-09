# Fix Windows console encoding for Unicode - MUST be at the very top before any other imports
import sys
import os

if sys.platform == 'win32':
    # Set console to UTF-8 (must happen before any output)
    os.system('chcp 65001 > nul 2>&1')
    # Set environment variable for Python to use UTF-8 encoding
    os.environ['PYTHONIOENCODING'] = 'utf-8'

import uvicorn
from app.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
