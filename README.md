# PocketLLM Portal - Backend

A Flask-based backend for PocketLLM Portal that provides:
- LLM inference with conversation history support
- Response caching (cache-aside pattern)
- Session management
- System monitoring and admin controls
- Telemetry and logging

## Project Structure

```
backend/
├── app/
│   ├── __init__.py              # Flask app factory
│   ├── services/                # Business logic
│   │   ├── cache_manager.py     # Caching with TTL & LRU eviction
│   │   ├── model_manager.py     # Model loading & config
│   │   ├── session_manager.py   # Session & history management
│   │   ├── telemetry_service.py # Logging & monitoring
│   │   └── inference_service.py # LLM inference (simulated)
│   └── routes/                  # API endpoints
│       ├── inference_routes.py  # POST /inference
│       ├── session_routes.py    # Session CRUD
│       ├── admin_routes.py      # Admin controls
│       └── health_routes.py     # GET /health
├── run.py                       # Entry point
├── requirements.txt             # Python dependencies
├── Dockerfile                   # Docker configuration
└── .env                         # Environment variables
```

## Installation

### Prerequisites
- Python 3.9+
- pip

### Setup

```bash
# Navigate to backend directory
cd backend

# Run setup script (Linux/Mac)
bash setup.sh

# OR manual setup (Windows)
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Running the Server

```bash
# Activate virtual environment
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows

# Start the server
python run.py
```

Server runs on `http://localhost:5000`

## API Endpoints

### Inference
```
POST /api/v1/inference
Content-Type: application/json

{
  "messages": [
    {"role": "system", "content": "You are helpful..."},
    {"role": "user", "content": "What is AI?"}
  ],
  "sessionId": "sess_...",
  "parameters": {"temperature": 0.7, "maxTokens": 256}
}
```

### Sessions
```
POST   /api/v1/sessions                    - Create session
GET    /api/v1/sessions/<id>               - Get session
GET    /api/v1/sessions/<id>/messages      - Get messages
DELETE /api/v1/sessions/<id>               - Delete session
POST   /api/v1/sessions/<id>/clear         - Clear history
```

### Health
```
GET /api/v1/health                         - System health check
```

### Admin
```
GET    /api/v1/admin/metrics               - Get metrics
POST   /api/v1/admin/cache/config          - Update cache
GET    /api/v1/admin/cache/stats           - Cache stats
POST   /api/v1/admin/cache/clear           - Clear cache
GET    /api/v1/admin/model/status          - Model status
POST   /api/v1/admin/model/reload          - Reload model
GET    /api/v1/admin/logs                  - Get logs
GET    /api/v1/admin/report                - Telemetry report
GET    /api/v1/admin/health                - Health status
```

## Services

### CacheManager
- Cache-aside pattern
- TTL-based expiration
- LRU eviction when full
- Hit/miss statistics

### ModelManager
- Support for 3 models (TinyLLaMA, Phi-2, Mistral)
- Model loading/unloading
- Status tracking

### SessionManager
- Create/delete sessions
- Message storage
- Session statistics

### TelemetryService
- Structured logging
- Metrics recording
- Report generation

### InferenceService
- Simulated LLM inference
- Context-aware responses
- Conversation history support

## Docker Deployment

```bash
# Build image
docker build -t pocketllm-backend .

# Run container
docker run -p 5000:5000 pocketllm-backend
```

## Environment Variables

```
FLASK_ENV=development
API_HOST=0.0.0.0
API_PORT=5000
REACT_APP_API_URL=http://localhost:5000/api/v1
DEFAULT_MODEL=tinyllama-1.1b
CACHE_TTL=3600
CACHE_MAX_SIZE_MB=500
```

## Requirements

- Flask 2.3.0
- flask-cors 4.0.0
- psutil 5.9.0
- python-dotenv 1.0.0
