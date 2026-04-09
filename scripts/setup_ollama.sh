#!/bin/bash

echo "========================================"
echo "PromptML - Ollama Setup Script"
echo "========================================"
echo ""

echo "Step 1: Checking for Ollama installation..."
if ! command -v ollama &> /dev/null; then
    echo "Ollama not found. Installing..."
    
    if [[ "$OSTYPE" == "darwin"* ]]; then
        echo "For macOS, please install from: https://ollama.ai"
        echo "Or run: brew install ollama"
        exit 1
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        echo "Installing Ollama on Linux..."
        curl -fsSL https://ollama.ai/install.sh | sh
    else
        echo "Please install Ollama from: https://ollama.ai"
        exit 1
    fi
fi

echo "Ollama found!"
echo ""

echo "Step 2: Pulling Mistral model (this may take a while on first run)..."
ollama pull mistral

if [ $? -ne 0 ]; then
    echo ""
    echo "Warning: Failed to pull Mistral model."
    echo "Please check your internet connection and try manually:"
    echo "  ollama pull mistral"
    exit 1
fi

echo ""
echo "========================================"
echo "Ollama setup complete!"
echo "========================================"
echo ""
echo "Model: mistral"
echo "You can now start PromptML."
echo ""
