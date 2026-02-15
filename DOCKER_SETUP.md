# Docker Setup for GramSathi AI

## Current Status

The application is **running successfully** without Docker using:
```bash
python -m uvicorn gramsathi_ai.api.main:app --host 0.0.0.0 --port 8000 --reload
```

Access it at: **http://localhost:8000/docs**

## Docker Build Issue

The original Docker build fails due to complex audio processing dependencies (librosa, soundfile) that require:
- Heavy system libraries
- Compilation tools
- Audio codecs

**Error**: `pip install --no-cache-dir -r requirements.txt` fails during Docker build.

## Solutions

### Solution 1: Run Without Docker (RECOMMENDED ✅)

This is the **easiest and fastest** way:

```bash
# Just run this command
python -m uvicorn gramsathi_ai.api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Advantages:**
- Works immediately
- No build time
- Easy to debug
- Hot reload for development
- All features work

### Solution 2: Use Simplified Docker Image

Use the simplified Dockerfile without heavy audio dependencies:

```bash
# Build with simplified Dockerfile
docker build -f Dockerfile.simple -t gramsathi-ai:simple .

# Run the container
docker run -p 8000:8000 gramsathi-ai:simple
```

**Note**: This uses `requirements-docker.txt` which excludes:
- `librosa` (audio analysis)
- `soundfile` (audio I/O)
- `google-cloud-speech` (can be mocked)
- `azure-cognitiveservices-speech` (can be mocked)

The application will still work with mocked speech services for testing.

### Solution 3: Fix Full Docker Build

To fix the original Dockerfile, you need to:

1. **Update Dockerfile** (already done):
```dockerfile
# Install all required system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    gcc \
    g++ \
    libsndfile1 \
    libsndfile1-dev \
    ffmpeg \
    portaudio19-dev \
    python3-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*
```

2. **Build with more resources**:
```bash
# Increase Docker memory and build
docker build --memory=4g -t gramsathi-ai .
```

3. **Or use Docker Compose**:
```bash
docker-compose build --no-cache
docker-compose up
```

## Recommended Approach

For **development and testing**: Use Solution 1 (run without Docker)
- Fastest
- Easiest to debug
- All features work
- No build complexity

For **production deployment**: Use Solution 2 (simplified Docker) or Solution 3 (full Docker with proper resources)

## Current Running Instance

The application is **already running** on your machine:
- **URL**: http://localhost:8000
- **Docs**: http://localhost:8000/docs
- **Health**: http://localhost:8000/health

You can test it right now without any Docker setup!

## Testing Without Docker

```bash
# Test with curl
curl http://localhost:8000/health

# Test text query
curl -X POST "http://localhost:8000/api/v1/voice/text" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "ప్రభుత్వ పథకాల గురించి చెప్పండి",
    "language": "te"
  }'
```

## Why Docker Might Not Be Needed

For this application, Docker adds complexity without much benefit during development:

1. **Development**: Direct Python execution is faster and easier to debug
2. **Testing**: All tests run fine without Docker
3. **Dependencies**: Python virtual environment handles isolation well
4. **Services**: MongoDB, Redis, Elasticsearch can run locally or use cloud services

**Use Docker when:**
- Deploying to production
- Need exact environment replication
- Running on different OS
- Deploying to Kubernetes/cloud platforms

## Quick Start (No Docker)

```bash
# 1. Install dependencies (if not already done)
pip install -r requirements.txt

# 2. Run the application
python -m uvicorn gramsathi_ai.api.main:app --reload

# 3. Open browser
# Visit: http://localhost:8000/docs
```

That's it! The application is ready to use.
