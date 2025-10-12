#!/bin/bash
# Ollama Integration Setup & Test Script

echo "=========================================="
echo "PocketLLM - Ollama Integration Setup"
echo "=========================================="
echo ""

# Check if Ollama is installed
echo "1. Checking if Ollama is installed..."
if command -v ollama &> /dev/null; then
    echo "   ✓ Ollama is installed"
    ollama --version
else
    echo "   ✗ Ollama is NOT installed"
    echo ""
    echo "   Install Ollama:"
    echo "   macOS/Linux: curl -fsSL https://ollama.com/install.sh | sh"
    echo "   Windows: Download from https://ollama.com/download"
    exit 1
fi

echo ""

# Check if Ollama is running
echo "2. Checking if Ollama server is running..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "   ✓ Ollama server is running on localhost:11434"
else
    echo "   ✗ Ollama server is NOT running"
    echo ""
    echo "   Start Ollama server:"
    echo "   Run: ollama serve"
    echo ""
    echo "   (Open a new terminal and run 'ollama serve', then re-run this script)"
    exit 1
fi

echo ""

# Check if deepseek-r1:1.5b model is installed
echo "3. Checking if deepseek-r1:1.5b model is installed..."
if ollama list | grep -q "deepseek-r1:1.5b"; then
    echo "   ✓ deepseek-r1:1.5b model is installed"
else
    echo "   ✗ deepseek-r1:1.5b model is NOT installed"
    echo ""
    echo "   Installing deepseek-r1:1.5b..."
    ollama pull deepseek-r1:1.5b
    
    if [ $? -eq 0 ]; then
        echo "   ✓ Model installed successfully"
    else
        echo "   ✗ Model installation failed"
        exit 1
    fi
fi

echo ""

# Check Python dependencies
echo "4. Checking Python dependencies..."
cd "$(dirname "$0")"

if [ -f "requirements.txt" ]; then
    if pip list | grep -q "requests"; then
        echo "   ✓ requests library is installed"
    else
        echo "   ✗ requests library is NOT installed"
        echo "   Installing Python dependencies..."
        pip install -r requirements.txt
        
        if [ $? -eq 0 ]; then
            echo "   ✓ Dependencies installed successfully"
        else
            echo "   ✗ Dependency installation failed"
            exit 1
        fi
    fi
else
    echo "   ✗ requirements.txt not found"
    exit 1
fi

echo ""

# Check .env configuration
echo "5. Checking backend configuration..."
if [ -f ".env" ]; then
    if grep -q "OLLAMA_MODEL=deepseek-r1:1.5b" .env && grep -q "OLLAMA_URL=http://localhost:11434" .env; then
        echo "   ✓ .env file is configured correctly"
    else
        echo "   ⚠ .env file exists but may need updating"
        echo "   Ensure these lines are in .env:"
        echo "   OLLAMA_MODEL=deepseek-r1:1.5b"
        echo "   OLLAMA_URL=http://localhost:11434"
    fi
else
    echo "   ✗ .env file not found"
    exit 1
fi

echo ""

# Test Ollama with a simple request
echo "6. Testing Ollama inference..."
TEST_RESPONSE=$(curl -s -X POST http://localhost:11434/api/generate \
    -d '{"model": "deepseek-r1:1.5b", "prompt": "Say hello", "stream": false}' \
    2>&1)

if echo "$TEST_RESPONSE" | grep -q "response"; then
    echo "   ✓ Ollama inference test successful"
    # Extract and show a snippet of the response
    RESPONSE_TEXT=$(echo "$TEST_RESPONSE" | grep -o '"response":"[^"]*"' | head -1 | cut -d'"' -f4)
    echo "   Sample response: ${RESPONSE_TEXT:0:50}..."
else
    echo "   ✗ Ollama inference test failed"
    echo "   Response: $TEST_RESPONSE"
fi

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Start the backend:"
echo "   python run.py"
echo ""
echo "2. Test the inference endpoint:"
echo "   curl -X POST http://localhost:5000/api/v1/inference \\"
echo "     -H \"Content-Type: application/json\" \\"
echo "     -d '{\"messages\": [{\"role\": \"user\", \"content\": \"Hello!\"}], \"sessionId\": \"test\"}'"
echo ""
echo "3. Check health endpoint:"
echo "   curl http://localhost:5000/api/v1/inference/health"
echo ""
echo "Happy chatting with DeepSeek-R1! 🤖"
