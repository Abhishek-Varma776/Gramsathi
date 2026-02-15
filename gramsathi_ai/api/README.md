# Knowledge Base API

This directory contains the FastAPI REST API implementation for the GramSathi AI knowledge base service.

## Overview

The Knowledge Base API provides RESTful endpoints for managing and searching government schemes, job opportunities, education programs, and skill development programs. It integrates:

- **MongoDB** for persistent storage
- **Elasticsearch** for full-text search
- **Redis** for caching frequently accessed data

## Architecture

```
┌─────────────────┐
│   FastAPI API   │
└────────┬────────┘
         │
         ├──────────────────────────────────┐
         │                                  │
┌────────▼────────┐              ┌─────────▼────────┐
│ Knowledge Base  │              │  Cache Service   │
│    Service      │              │     (Redis)      │
└────────┬────────┘              └──────────────────┘
         │
         ├──────────────────┬──────────────────┐
         │                  │                  │
┌────────▼────────┐  ┌──────▼──────┐  ┌───────▼──────┐
│   Database      │  │   Search    │  │    Cache     │
│   (MongoDB)     │  │(Elasticsearch)│  │   (Redis)    │
└─────────────────┘  └─────────────┘  └──────────────┘
```

## Components

### 1. Knowledge Base Service (`knowledge_base.py`)

The main service layer that orchestrates database, search, and cache operations:

- **CRUD Operations**: Create, Read, Update, Delete for all entity types
- **Search**: Full-text search with Elasticsearch
- **Caching**: Automatic caching of frequently accessed data
- **Cache Invalidation**: Automatic cache invalidation on updates

### 2. Search Service (`search.py`)

Elasticsearch integration for full-text search:

- **Multilingual Search**: Supports Telugu, Hindi, and English
- **Fuzzy Matching**: Handles typos and variations
- **Relevance Scoring**: Returns results sorted by relevance
- **Filtering**: Supports filtering by entity attributes

### 3. API Endpoints (`knowledge_base.py`)

RESTful API endpoints for all operations:

#### Government Schemes
- `POST /api/v1/knowledge-base/schemes` - Create scheme
- `GET /api/v1/knowledge-base/schemes/{id}` - Get scheme by ID
- `PUT /api/v1/knowledge-base/schemes/{id}` - Update scheme
- `DELETE /api/v1/knowledge-base/schemes/{id}` - Delete scheme (soft delete)
- `GET /api/v1/knowledge-base/schemes` - List schemes with pagination
- `POST /api/v1/knowledge-base/schemes/search` - Search schemes

#### Job Opportunities
- `POST /api/v1/knowledge-base/jobs` - Create job
- `GET /api/v1/knowledge-base/jobs/{id}` - Get job by ID
- `PUT /api/v1/knowledge-base/jobs/{id}` - Update job
- `DELETE /api/v1/knowledge-base/jobs/{id}` - Delete job (soft delete)
- `GET /api/v1/knowledge-base/jobs` - List jobs with pagination
- `POST /api/v1/knowledge-base/jobs/search` - Search jobs

#### Education Programs
- `POST /api/v1/knowledge-base/education` - Create education program
- `GET /api/v1/knowledge-base/education/{id}` - Get education program by ID
- `PUT /api/v1/knowledge-base/education/{id}` - Update education program
- `DELETE /api/v1/knowledge-base/education/{id}` - Delete education program (soft delete)
- `GET /api/v1/knowledge-base/education` - List education programs with pagination
- `POST /api/v1/knowledge-base/education/search` - Search education programs

#### Skill Programs
- `POST /api/v1/knowledge-base/skills` - Create skill program
- `GET /api/v1/knowledge-base/skills/{id}` - Get skill program by ID
- `PUT /api/v1/knowledge-base/skills/{id}` - Update skill program
- `DELETE /api/v1/knowledge-base/skills/{id}` - Delete skill program (soft delete)
- `GET /api/v1/knowledge-base/skills` - List skill programs with pagination
- `POST /api/v1/knowledge-base/skills/search` - Search skill programs

#### Statistics and Health
- `GET /api/v1/knowledge-base/stats` - Get knowledge base statistics
- `GET /api/v1/knowledge-base/health` - Health check for all services

## Setup

### Prerequisites

1. **MongoDB** (version 4.4+)
2. **Elasticsearch** (version 8.x)
3. **Redis** (version 6.x+)
4. **Python** (version 3.11+)

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables (create `.env` file):
```env
# Database
DB_MONGODB_URL=mongodb://localhost:27017
DB_MONGODB_DATABASE=gramsathi_ai
DB_ELASTICSEARCH_URL=http://localhost:9200
DB_REDIS_URL=redis://localhost:6379
DB_CACHE_TTL=3600

# Security
SECURITY_SECRET_KEY=your-secret-key-at-least-32-characters-long

# Application
APP_ENVIRONMENT=development
APP_DEBUG=true
```

3. Start required services:

**Using Docker Compose:**
```bash
docker-compose up -d
```

**Or manually:**
```bash
# Start MongoDB
mongod --dbpath /path/to/data

# Start Elasticsearch
elasticsearch

# Start Redis
redis-server
```

### Running the API

```bash
# Development mode with auto-reload
python -m gramsathi_ai.api.main

# Or using uvicorn directly
uvicorn gramsathi_ai.api.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc

## Usage Examples

### Create a Government Scheme

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/schemes" \
  -H "Content-Type: application/json" \
  -d '{
    "name": {
      "te": "ప్రధాన మంత్రి ఆవాస్ యోజన",
      "hi": "प्रधानमंत्री आवास योजना",
      "en": "Pradhan Mantri Awas Yojana"
    },
    "description": {
      "te": "అందరికీ గృహాలు అందించే పథకం",
      "hi": "सभी के लिए आवास योजना"
    },
    "ministry": "Ministry of Housing and Urban Affairs",
    "scheme_type": "central",
    "benefits": ["Housing subsidy", "Low interest loans"],
    "keywords": ["housing", "awas", "home"]
  }'
```

### Search Schemes

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/schemes/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "housing scheme",
    "limit": 10
  }'
```

### Get Scheme by ID

```bash
curl "http://localhost:8000/api/v1/knowledge-base/schemes/{scheme_id}"
```

### List Schemes with Pagination

```bash
curl "http://localhost:8000/api/v1/knowledge-base/schemes?skip=0&limit=20&scheme_type=central"
```

### Get Statistics

```bash
curl "http://localhost:8000/api/v1/knowledge-base/stats"
```

## Caching Strategy

The API implements a multi-level caching strategy:

1. **Entity Cache**: Individual entities are cached with configurable TTL (default: 1 hour)
2. **Search Cache**: Search results are cached with shorter TTL (default: 30 minutes)
3. **Cache Invalidation**: Caches are automatically invalidated on updates/deletes

### Cache Keys

- Entity: `kb:{entity_type}:{entity_id}`
- Search: `kb:search:{entity_type}:{query}:{filters}`
- Stats: `kb:stats`

### Disabling Cache

You can bypass the cache for individual requests:

```bash
curl "http://localhost:8000/api/v1/knowledge-base/schemes/{id}?use_cache=false"
```

## Error Handling

The API returns standard HTTP status codes:

- `200 OK` - Successful GET/PUT request
- `201 Created` - Successful POST request
- `204 No Content` - Successful DELETE request
- `400 Bad Request` - Invalid request data
- `404 Not Found` - Entity not found
- `422 Unprocessable Entity` - Validation error
- `500 Internal Server Error` - Server error

Error responses include detailed messages:

```json
{
  "detail": "Scheme not found"
}
```

## Performance Considerations

### Database Indexes

The service automatically creates indexes for:
- Text search fields (name, description)
- Filter fields (scheme_type, job_type, level, category)
- Sort fields (created_at, application_deadline)

### Search Optimization

- Elasticsearch provides fast full-text search
- Results are cached to reduce search load
- Fuzzy matching handles typos without performance impact

### Caching

- Redis caching reduces database load
- Frequently accessed entities are cached
- Cache invalidation ensures data consistency

## Testing

Run the test suite:

```bash
# All tests
pytest tests/test_knowledge_base_api.py -v

# Specific test class
pytest tests/test_knowledge_base_api.py::TestKnowledgeBaseService -v

# With coverage
pytest tests/test_knowledge_base_api.py --cov=gramsathi_ai.services --cov-report=html
```

**Note**: Tests require MongoDB, Elasticsearch, and Redis to be running.

## Monitoring

### Health Check

```bash
curl "http://localhost:8000/api/v1/knowledge-base/health"
```

Response:
```json
{
  "status": "healthy",
  "services": {
    "database": true,
    "search": true,
    "cache": true,
    "overall": true
  }
}
```

### Statistics

```bash
curl "http://localhost:8000/api/v1/knowledge-base/stats"
```

Response:
```json
{
  "total_schemes": 150,
  "total_jobs": 75,
  "total_education_programs": 50,
  "total_skill_programs": 100,
  "total_records": 375,
  "last_updated": "2024-01-15T10:30:00Z"
}
```

## Security

- All endpoints support HTTPS
- CORS is configured for cross-origin requests
- Input validation using Pydantic models
- SQL injection protection (NoSQL database)
- Rate limiting (configured in main app)

## Future Enhancements

- [ ] Authentication and authorization
- [ ] API rate limiting per user
- [ ] Bulk import/export endpoints
- [ ] Advanced filtering and sorting
- [ ] Geospatial search for location-based queries
- [ ] Real-time updates via WebSockets
- [ ] API versioning
- [ ] GraphQL endpoint

## Troubleshooting

### MongoDB Connection Issues

```
Error: ServerSelectionTimeoutError
```

**Solution**: Ensure MongoDB is running and accessible at the configured URL.

### Elasticsearch Connection Issues

```
Error: ConnectionError
```

**Solution**: Ensure Elasticsearch is running. The API will fall back to MongoDB search if Elasticsearch is unavailable.

### Redis Connection Issues

```
Error: ConnectionError
```

**Solution**: Ensure Redis is running. The API will fall back to in-memory caching if Redis is unavailable.

## License

This project is part of the GramSathi AI system.
