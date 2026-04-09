@echo off
echo ========================================
echo PromptML - Ollama Setup Script
echo ========================================
echo.

echo Step 1: Checking for Ollama installation...
where ollama >nul 2>&1
if %errorlevel% neq 0 (
    echo Ollama not found. Please install it from: https://ollama.ai
    echo.
    echo After installation, run this script again.
    pause
    exit /b 1
)

echo Ollama found!
echo.

echo Step 2: Starting Ollama service...
echo Note: On Windows, Ollama runs as a background service automatically.
echo.

echo Step 3: Pulling Mistral model (this may take a while on first run)...
ollama pull mistral

if %errorlevel% neq 0 (
    echo.
    echo Warning: Failed to pull Mistral model.
    echo Please check your internet connection and try manually:
    echo   ollama pull mistral
    pause
    exit /b 1
)

echo.
echo ========================================
echo Ollama setup complete!
echo ========================================
echo.
echo Model: mistral
echo You can now start PromptML.
echo.
pause
