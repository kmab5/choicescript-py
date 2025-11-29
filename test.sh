#!/bin/bash
# ChoiceScript Python Engine - Full Test Suite
# Runs QuickTest + 1000 RandomTest iterations

cd "$(dirname "$0")"

# Check if Python is available
PYTHON=$(command -v python3 || command -v python)
if [ -z "$PYTHON" ]; then
    echo "Error: Python is not installed or not in PATH"
    exit 1
fi

# Default to 1000 iterations, but allow override
ITERATIONS=${1:-1000}

echo "=============================================="
echo "  ChoiceScript Full Test Suite"
echo "=============================================="
echo ""

# Run QuickTest
echo "Step 1: Running QuickTest..."
echo "----------------------------------------------"
$PYTHON run.py quicktest
QUICK_RESULT=$?

if [ $QUICK_RESULT -ne 0 ]; then
    echo ""
    echo "QuickTest FAILED - Fix errors before running RandomTest"
    exit 1
fi

echo ""

# Run RandomTest
echo "Step 2: Running RandomTest ($ITERATIONS iterations)..."
echo "----------------------------------------------"
$PYTHON run.py randomtest --iterations "$ITERATIONS" --no-show-choices
RANDOM_RESULT=$?

echo ""
echo "=============================================="
if [ $RANDOM_RESULT -eq 0 ]; then
    echo "  ALL TESTS PASSED"
else
    echo "  TESTS FAILED"
fi
echo "=============================================="

exit $RANDOM_RESULT
