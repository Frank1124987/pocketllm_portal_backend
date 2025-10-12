#!/bin/bash
# Setup and run PocketLLM Backend

echo "=========================================="
echo "PocketLLM Portal - Backend Setup"
echo "=========================================="

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "Python 3 is not installed. Please install Python 3.9 or higher."
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "To start the backend server, run:"
echo "  source venv/bin/activate"
echo "  python run.py"
echo ""
echo "The API will be available at: http://localhost:5000/api/v1"
echo "=========================================="
