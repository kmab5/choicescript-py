#!/bin/bash
# ChoiceScript Python Engine - Quick Start Script
# This script starts the game server and opens it in a browser

cd "$(dirname "$0")"

# Check if Python is available
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo "Error: Python is not installed or not in PATH"
    exit 1
fi

# Use python3 if available, otherwise python
PYTHON=$(command -v python3 || command -v python)

# Check if frontend is built
if [ ! -f "frontend/dist/index.html" ]; then
    echo "Frontend not built. Building now..."
    cd frontend
    if command -v npm &> /dev/null; then
        npm install && npm run build
    else
        echo "Warning: npm not found. Frontend will not be available."
        echo "Install Node.js and run 'npm install && npm run build' in frontend/"
    fi
    cd ..
fi

# Run the game
echo "Starting ChoiceScript game..."
$PYTHON run.py
