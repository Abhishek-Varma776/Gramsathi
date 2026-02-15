# How to Run GramSathi AI

## Quick Start (Recommended)

**The easiest way to run the application (without Docker):**

```bash
python -m uvicorn gramsathi_ai.api.main:app --host 0.0.0.0 --port 8000 --reload
```

Then open your browser to:
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

**Note**: The application is currently running and accessible at these URLs!

## Alternative Methods

### Method 1: Using Python directly

```bash
# Start the server
python -m uvicorn gramsathi_ai.api.main:app --reload

# Or specify host and port
python -m uvicorn gramsathi_ai.api.main:app --host 127.0.0.1 --port 8000
```

### Method 2: Using Docker Compose (Full Stack) - OPTIONAL

**Note**: Docker setup requires additional configuration. For quick testing, use Method 1 above.

If you want to run with full infrastructure (MongoDB, Redis, Elasticsearch):

```bash
# Build and start all services
docker-compose up --build

# Or run in background
docker-compose up -d

# Stop services
docker-compose down
```

**Known Issue**: The Docker build may fail due to audio processing library dependencies. 
**Workaround**: Run the application directly with Python (Method 1) which works perfectly.

**Services started with Docker:**
- GramSathi AI API: http://localhost:8000
- MongoDB: localhost:27017
- Redis: localhost:6379
- Elasticsearch: http://localhost:9200
- Kibana: http://localhost:5601
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

### Method 3: Using Python Script

Create a `run.py` file:

```python
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "gramsathi_ai.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
```

Then run:
```bash
python run.py
```

## Accessing the Application

Once running, you can access:

### Web Interface
- **Swagger UI (Interactive API Docs)**: http://localhost:8000/docs
- **ReDoc (Alternative Docs)**: http://localhost:8000/redoc

### API Endpoints

#### Voice Interface
```bash
# Upload voice query (audio file)
curl -X POST "http://localhost:8000/api/v1/voice/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "audio=@your_audio.wav" \
  -F "language=te"

# Submit text query
curl -X POST "http://localhost:8000/api/v1/voice/text" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "రైతులకు ఏ పథకాలు అందుబాటులో ఉన్నాయి?",
    "language": "te",
    "session_id": "test-session"
  }'
```

#### Health Check
```bash
curl http://localhost:8000/health
```

#### Metrics
```bash
curl http://localhost:8000/metrics
```

## Environment Variables

You can configure the application using environment variables:

```bash
# Application
export APP_ENVIRONMENT=development
export APP_DEBUG=true

# Database
export DB_MONGODB_URL=mongodb://localhost:27017
export DB_REDIS_URL=redis://localhost:6379
export DB_ELASTICSEARCH_URL=http://localhost:9200

# Speech Services (Optional - for real API calls)
export SPEECH_GOOGLE_CREDENTIALS_PATH=/path/to/credentials.json
export SPEECH_AZURE_KEY=your_azure_key
export SPEECH_AZURE_REGION=your_region

# AI Services (Optional - for real API calls)
export AI_OPENAI_API_KEY=your_openai_key
export AI_AZURE_OPENAI_KEY=your_azure_key
export AI_AZURE_OPENAI_ENDPOINT=your_endpoint

# Security
export SECURITY_SECRET_KEY=your-secret-key-here
export SECURITY_FORCE_HTTPS=false
```

## Testing the Application

### Using the Swagger UI
1. Open http://localhost:8000/docs
2. Click on any endpoint (e.g., "POST /api/v1/voice/text")
3. Click "Try it out"
4. Fill in the request body
5. Click "Execute"

### Using curl

**Test with Telugu text:**
```bash
curl -X POST "http://localhost:8000/api/v1/voice/text" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "ప్రభుత్వ పథకాల గురించి చెప్పండి",
    "language": "te"
  }'
```

**Test with Hindi text:**
```bash
curl -X POST "http://localhost:8000/api/v1/voice/text" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "सरकारी योजनाओं के बारे में बताएं",
    "language": "hi"
  }'
```

## Stopping the Application

### If running directly:
- Press `Ctrl+C` in the terminal

### If running with Docker:
```bash
docker-compose down
```

### If running as background process:
```bash
# Find the process
Get-Process python* | Where-Object {$_.StartTime -gt (Get-Date).AddMinutes(-10)}

# Kill by process ID
Stop-Process -Id <process_id>
```

## Troubleshooting

### Port already in use
```bash
# Windows: Find and kill process on port 8000
netstat -ano | findstr :8000
taskkill /PID <process_id> /F

# Linux/Mac: Find and kill process on port 8000
lsof -ti:8000 | xargs kill -9
```

### Module not found errors
```bash
# Install dependencies
pip install -r requirements.txt
```

### Database connection errors
- Make sure MongoDB, Redis, and Elasticsearch are running
- Or use Docker Compose to start all services together

## Development Mode

For development with auto-reload:

```bash
# With reload on code changes
python -m uvicorn gramsathi_ai.api.main:app --reload --log-level debug

# With specific reload directories
python -m uvicorn gramsathi_ai.api.main:app --reload --reload-dir gramsathi_ai
```

## Production Deployment

For production, use multiple workers:

```bash
# With Gunicorn (recommended for production)
gunicorn gramsathi_ai.api.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000

# Or with uvicorn and multiple workers
python -m uvicorn gramsathi_ai.api.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4
```

## Next Steps

1. **Explore the API**: Visit http://localhost:8000/docs
2. **Test voice queries**: Try the `/api/v1/voice/text` endpoint
3. **Check system health**: Visit http://localhost:8000/health
4. **View metrics**: Visit http://localhost:8000/metrics
5. **Load sample data**: Use the sample data loader in `tests/sample_data/`

## Sample Data

To load sample data into the system:

```python
from tests.sample_data.loader import sample_data

# Get sample schemes, jobs, education programs, and skills
schemes = sample_data.schemes
jobs = sample_data.jobs
education = sample_data.education_programs
skills = sample_data.skill_programs

# Use the API to load them into the database
# (See API documentation for endpoints)
```

## Support

For issues or questions:
- Check the logs in the terminal where the server is running
- Review the API documentation at http://localhost:8000/docs
- Check the test files in `tests/` for usage examples
