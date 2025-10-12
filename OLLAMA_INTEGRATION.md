# Ollama Integration Guide

## Overview

The PocketLLM backend now connects to your local Ollama instance running DeepSeek-R1:1.5b for real LLM inference.

---

## Prerequisites

### 1. Install Ollama

**macOS/Linux:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**Windows:**
Download from https://ollama.com/download

### 2. Pull DeepSeek-R1 Model

```bash
ollama pull deepseek-r1:1.5b
```

### 3. Start Ollama Server

```bash
ollama serve
```

Ollama will start on `http://localhost:11434` by default.

---

## Backend Setup

### 1. Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

This installs the `requests` library needed for Ollama API calls.

### 2. Configure Environment Variables

The backend `.env` already includes:

```env
# Ollama Configuration
OLLAMA_MODEL=deepseek-r1:1.5b
OLLAMA_URL=http://localhost:11434
```

**To use a different model:**
```env
OLLAMA_MODEL=llama2:7b
# or
OLLAMA_MODEL=mistral:latest
```

**To use Ollama on a different machine:**
```env
OLLAMA_URL=http://192.168.1.100:11434
```

### 3. Start Backend

```bash
python run.py
```

The backend will automatically connect to Ollama on startup.

---

## How It Works

### Inference Flow

```
1. Frontend sends POST /api/v1/inference
2. Backend receives request (guest or authenticated)
3. Backend calls Ollama API:
   POST http://localhost:11434/api/chat
   {
     "model": "deepseek-r1:1.5b",
     "messages": [...],
     "stream": false
   }
4. Ollama generates response using DeepSeek-R1
5. Backend caches response
6. Backend saves to Firestore (authenticated only)
7. Backend returns response to frontend
```

### Message Format

Ollama uses OpenAI-compatible message format:

```json
[
  {"role": "system", "content": "You are a helpful assistant"},
  {"role": "user", "content": "Hello!"},
  {"role": "assistant", "content": "Hi! How can I help?"},
  {"role": "user", "content": "What's the weather?"}
]
```

---

## New API Endpoints

### Check Ollama Health

**GET** `/api/v1/inference/health`

**Response (Healthy):**
```json
{
  "status": "healthy",
  "ollama_url": "http://localhost:11434",
  "model": "deepseek-r1:1.5b",
  "message": "Connected to Ollama at http://localhost:11434"
}
```

**Response (Unhealthy):**
```json
{
  "status": "unhealthy",
  "ollama_url": "http://localhost:11434",
  "model": "deepseek-r1:1.5b",
  "message": "Cannot connect to Ollama at http://localhost:11434"
}
```

### List Available Models

**GET** `/api/v1/inference/models`

**Response:**
```json
{
  "models": [
    "deepseek-r1:1.5b",
    "llama2:7b",
    "mistral:latest"
  ],
  "current_model": "deepseek-r1:1.5b",
  "ollama_url": "http://localhost:11434"
}
```

---

## Testing

### Test 1: Check Ollama Connection

```bash
curl http://localhost:5000/api/v1/inference/health
```

**Expected**: `"status": "healthy"`

### Test 2: List Models

```bash
curl http://localhost:5000/api/v1/inference/models
```

**Expected**: List of installed Ollama models

### Test 3: Guest Inference

```bash
curl -X POST http://localhost:5000/api/v1/inference \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "Hello! Who are you?"}
    ],
    "sessionId": "test_guest"
  }'
```

**Expected**: Real response from DeepSeek-R1

### Test 4: Multi-turn Conversation

```bash
curl -X POST http://localhost:5000/api/v1/inference \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "What is 2+2?"},
      {"role": "assistant", "content": "2+2 equals 4."},
      {"role": "user", "content": "What about 3+3?"}
    ],
    "sessionId": "test_math"
  }'
```

**Expected**: Response understands conversation context

---

## Configuration Options

### Parameters Supported

You can pass these parameters in the inference request:

```json
{
  "messages": [...],
  "sessionId": "...",
  "parameters": {
    "temperature": 0.7,
    "maxTokens": 512,
    "top_p": 0.9
  }
}
```

**Parameter Mapping:**

| Frontend Parameter | Ollama Option | Description |
|-------------------|---------------|-------------|
| `temperature` | `temperature` | Randomness (0.0-2.0) |
| `maxTokens` | `num_predict` | Max tokens to generate |
| `top_p` | `top_p` | Nucleus sampling |

### Default Values

```python
temperature: 0.7
maxTokens: None (model default, usually 2048)
top_p: 0.9
```

---

## Performance Considerations

### Response Time

DeepSeek-R1:1.5b on typical hardware:
- **Short responses** (< 50 tokens): 1-3 seconds
- **Medium responses** (50-200 tokens): 3-10 seconds
- **Long responses** (> 200 tokens): 10-30+ seconds

### Caching

Responses are cached based on conversation history:
- **First request**: Full Ollama inference
- **Identical request**: Instant cached response
- **Cache TTL**: 3600 seconds (1 hour)

### Hardware Requirements

**Minimum:**
- 8GB RAM
- Modern CPU (4+ cores)
- 3GB disk space

**Recommended:**
- 16GB RAM
- 8+ core CPU or Apple Silicon
- GPU (optional, speeds up inference)

---

## Troubleshooting

### Issue: "Cannot connect to Ollama"

**Causes:**
1. Ollama not running
2. Wrong URL/port
3. Firewall blocking

**Solutions:**
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama
ollama serve

# Test direct connection
curl -X POST http://localhost:11434/api/generate \
  -d '{"model": "deepseek-r1:1.5b", "prompt": "test"}'
```

### Issue: "Model not found"

**Cause**: Model not pulled

**Solution:**
```bash
# List installed models
ollama list

# Pull the model
ollama pull deepseek-r1:1.5b
```

### Issue: Slow responses

**Causes:**
1. CPU-only inference (no GPU)
2. Large model size
3. Long conversation history

**Solutions:**
- Use smaller model: `deepseek-r1:1.5b` ✅ (already optimal)
- Limit conversation history (keep last 10 messages)
- Reduce `maxTokens` parameter
- Use GPU if available

### Issue: Responses seem generic

**Cause**: Not enough context or low temperature

**Solution:**
```json
{
  "parameters": {
    "temperature": 0.8,  // Increase for more creative
    "maxTokens": 256     // Ensure enough space for full response
  }
}
```

---

## Advanced Configuration

### Using Different Models

**Update `.env`:**
```env
OLLAMA_MODEL=llama2:7b
```

**Available models:**
- `deepseek-r1:1.5b` - Best for this setup ✅
- `llama2:7b` - Larger, slower
- `mistral:7b` - Good alternative
- `phi-2:2.7b` - Faster, less accurate
- `tinyllama:1.1b` - Fastest, least accurate

**Pull any model:**
```bash
ollama pull <model-name>
```

### Custom Ollama Port

If Ollama runs on a different port:

```env
OLLAMA_URL=http://localhost:8080
```

### Remote Ollama Instance

To use Ollama on another machine:

```env
OLLAMA_URL=http://192.168.1.100:11434
```

**Note**: Ensure firewall allows connections.

---

## Comparison: Old vs New

### Before (Simulated)
```python
def generate_response(messages):
    return "This is a simulated response"
```

- ❌ No real AI
- ✅ Instant responses
- ❌ No context understanding

### After (Ollama + DeepSeek-R1)
```python
def generate(messages):
    return ollama.chat(model="deepseek-r1:1.5b", messages=messages)
```

- ✅ Real AI model (DeepSeek-R1)
- ⚠️ Slower (1-30s depending on length)
- ✅ Full context understanding
- ✅ Multi-turn conversations
- ✅ Reasoning capabilities (R1 model)

---

## Monitoring

### Backend Logs

The backend logs every Ollama request:

```
[INFO] INFERENCE: Calling Ollama at http://localhost:11434 with model deepseek-r1:1.5b
[INFO] INFERENCE: Generated response for guest user, session: guest_123, latency: 2340.56ms, model: deepseek-r1:1.5b
```

### Check Ollama Logs

```bash
# On macOS/Linux
journalctl -u ollama

# Or check Ollama terminal output
```

### Performance Metrics

Every response includes:
```json
{
  "latency": 2340.56,  // Time in milliseconds
  "tokens": 45,         // Approximate token count
  "model": "deepseek-r1:1.5b"  // Model used
}
```

---

## Production Considerations

### Scaling

For production with many users:

1. **Use GPU**: Much faster inference
2. **Load Balancing**: Multiple Ollama instances
3. **Queueing**: Rate limit requests
4. **Model Size**: Consider quantized models (Q4, Q5)

### Security

- Don't expose Ollama port publicly
- Use backend as proxy (already implemented)
- Implement rate limiting
- Monitor for abuse

### Cost

Ollama is **free** and runs locally:
- ✅ No API costs
- ✅ No per-token charges
- ✅ Full data privacy
- ❌ Requires hardware
- ❌ Slower than cloud APIs

---

## Migration Guide

If you want to switch back to simulated responses:

### Option 1: Environment Variable
```env
USE_OLLAMA=false  # Add this to .env
```

### Option 2: Fallback in Code
The service already has fallback when Ollama is unavailable.

---

## Summary

✅ **What's New:**
- Real AI inference with DeepSeek-R1:1.5b
- Ollama integration via REST API
- Health check endpoint
- Model listing endpoint
- Automatic fallback if Ollama unavailable
- Full conversation context support

✅ **What's Unchanged:**
- Guest vs authenticated user flow
- Caching behavior
- Firebase storage (authenticated users)
- Frontend UI and experience

🚀 **Ready to Use:**
1. Start Ollama: `ollama serve`
2. Start backend: `python run.py`
3. Chat with real AI! 🤖

---

## Additional Resources

- **Ollama Docs**: https://ollama.com/docs
- **DeepSeek-R1**: https://ollama.com/library/deepseek-r1
- **API Reference**: https://github.com/ollama/ollama/blob/main/docs/api.md
- **Model Library**: https://ollama.com/library
