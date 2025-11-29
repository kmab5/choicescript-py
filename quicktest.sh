#!/bin/bash
# ChoiceScript Python Engine - QuickTest Script
# Validates syntax and checks all branches are reachable

cd "$(dirname "$0")"

# Check if Python is available
PYTHON=$(command -v python3 || command -v python)
if [ -z "$PYTHON" ]; then
    echo "Error: Python is not installed or not in PATH"
    exit 1
fi

echo "Running QuickTest..."
$PYTHON run.py quicktest "$@"
