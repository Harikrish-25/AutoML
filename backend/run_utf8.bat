@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
python -c "import uvicorn; uvicorn.run('app.main:app', host='127.0.0.1', port=8000, reload=False)"