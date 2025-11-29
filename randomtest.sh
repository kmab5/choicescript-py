#!/bin/bash
# ChoiceScript Python Engine - RandomTest Script
# Runs 1000 random playthroughs by default to find runtime errors

cd "$(dirname "$0")"

# Check if Python is available
PYTHON=$(command -v python3 || command -v python)
if [ -z "$PYTHON" ]; then
    echo "Error: Python is not installed or not in PATH"
    exit 1
fi

# Default to 1000 iterations, but allow override
ITERATIONS=${1:-1000}

echo "Running RandomTest with $ITERATIONS iterations..."
$PYTHON run.py randomtest --iterations "$ITERATIONS" --no-show-choices "${@:2}"
