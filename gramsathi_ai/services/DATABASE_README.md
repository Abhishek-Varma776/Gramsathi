# Database Service Documentation

## Overview

The Database Service provides a comprehensive MongoDB-based storage solution for the GramSathi AI knowledge base. It manages government schemes, job opportunities, education programs, and skill development programs with full CRUD operations, search capabilities, and data integrity validation.

## Features

- **Async MongoDB Operations**: Built on Motor (async MongoDB driver) for high-performance async operations
- **Comprehensive CRUD**: Create, Read, Update, Delete operations for all knowledge base entities
- **Text Search**: Full-text search capabilities using MongoDB text indexes
- **Data Validation**: Pydantic models ensure data integrity and type safety
- **Soft Deletes**: Records are marked inactive rather than permanently deleted
- **Pagination**: Built-in pagination support for listing operations
- **Health Checks**: Database connectivity monitoring
- **Statistics**: Knowledge base statistics and metrics

## Data Models

### Government Schemes
- Multilingual support (Telugu, Hindi, English)
- Eligibility criteria
- Benefits and application process
- Contact information
- Geographical coverage

### Job Opportunities
- Job type (government, private, contract)
- Qualifications and skills required
- Salary range
- Application deadlines
- Reservation details

### Education Programs
- Education level (primary, secondary, higher, vocational)
- Institution details
- Fee structure and scholarships
- Admission process
- Career prospects

### Skill Programs
- Skill category and level
- Training provider
- Certification information
- Job prospects and placement assistance
- Industry partnerships

## Usage

### Initialization

```python
from gramsathi_ai.services.database import get_database_service

# Get database service instance (singleton)
db_service = get_database_service()

# Connect to MongoDB
await db_service.connect()
```

### Creating Records

```python
from gramsathi_ai.models.knowledge import GovernmentScheme
from gramsathi_ai.models.base import MultilingualText, EligibilityCriteria

# Create a government scheme
scheme = GovernmentScheme(
    name=MultilingualText(
        hi="प्रधानमंत्री आवास योजना",
        te="ప్రధాన మంత్రి ఆవాస్ యోజన",
        en="Pradhan Mantri Awas Yojana"
    ),
    description=MultilingualText(
        hi="सभी के लिए आवास योजना",
        te="అందరికీ గృహ పథకం"
    ),
    benefits=["Free housing", "Subsidized loans"],
    eligibility=[
        EligibilityCriteria(
            type="income",
            condition="less_than",
            value=300000
        )
    ]
)

# Save to database
created_scheme = await db_service.create_scheme(scheme)
```

### Reading Records

```python
# Get by ID
scheme = await db_service.get_scheme(scheme_id)

# List with pagination
schemes = await db_service.list_schemes(skip=0, limit=10)

# List with filters
active_schemes = await db_service.list_schemes(
    filters={"scheme_type": "central"},
    active_only=True
)

# Search by text
results = await db_service.search_schemes("housing")
```

### Updating Records

```python
# Update scheme
scheme.benefits.append("Tax benefits")
updated_scheme = await db_service.update_scheme(scheme.id, scheme)
```

### Deleting Records (Soft Delete)

```python
# Soft delete (sets is_active=False)
success = await db_service.delete_scheme(scheme_id)
```

### Statistics

```python
# Get knowledge base statistics
stats = await db_service.get_knowledge_base_stats()
print(f"Total schemes: {stats.total_schemes}")
print(f"Total jobs: {stats.total_jobs}")
print(f"Total records: {stats.total_records}")
```

### Health Check

```python
# Check database connectivity
is_healthy = await db_service.health_check()
```

### Cleanup

```python
# Disconnect from database
await db_service.disconnect()
```

## Database Schema

### Collections

- `schemes`: Government schemes
- `jobs`: Job opportunities
- `education`: Education programs
- `skills`: Skill development programs
- `stats`: Knowledge base statistics

### Indexes

The service automatically creates the following indexes for optimal query performance:

**Schemes Collection:**
- Text index on name and description (all languages)
- Index on is_active
- Index on scheme_type
- Index on keywords
- Index on geographical_coverage
- Index on created_at (descending)

**Jobs Collection:**
- Text index on title and organization
- Index on is_active
- Index on job_type
- Index on location
- Index on application_deadline
- Index on created_at (descending)

**Education Collection:**
- Text index on name and institution
- Index on is_active
- Index on level
- Index on institution_type
- Index on created_at (descending)

**Skills Collection:**
- Text index on name and provider
- Index on is_active
- Index on category
- Index on skill_level
- Index on created_at (descending)

## Configuration

Database configuration is managed through the `DatabaseConfig` class in `gramsathi_ai/core/config.py`:

```python
class DatabaseConfig(BaseSettings):
    # MongoDB
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "gramsathi_ai"
    mongodb_connection_timeout: int = 10000  # milliseconds
    
    # Elasticsearch (for advanced search)
    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_index_prefix: str = "gramsathi"
    
    # Redis (for caching)
    redis_url: str = "redis://localhost:6379"
    cache_ttl: int = 3600  # seconds
```

Environment variables can override these defaults:
- `DB_MONGODB_URL`
- `DB_MONGODB_DATABASE`
- `DB_MONGODB_CONNECTION_TIMEOUT`

## Error Handling

The service includes comprehensive error handling:

- **Connection Errors**: Logged and re-raised for proper handling
- **Duplicate Key Errors**: Converted to ValueError with descriptive message
- **Not Found**: Returns None for get operations
- **Validation Errors**: Pydantic validation ensures data integrity

## Best Practices

1. **Use the Singleton**: Always use `get_database_service()` to get the service instance
2. **Connect Once**: Call `connect()` once at application startup
3. **Disconnect on Shutdown**: Call `disconnect()` during application shutdown
4. **Use Filters**: Leverage filters for efficient queries instead of fetching all records
5. **Pagination**: Always use pagination for list operations to avoid memory issues
6. **Soft Deletes**: Use soft deletes to maintain data history
7. **Text Search**: Use text search for user-facing search features
8. **Health Checks**: Implement periodic health checks for monitoring

## Testing

The service includes comprehensive unit tests in `tests/test_database.py`:

```bash
# Run database tests
pytest tests/test_database.py -v

# Run with coverage
pytest tests/test_database.py --cov=gramsathi_ai.services.database
```

## Requirements

- Python 3.11+
- motor (async MongoDB driver)
- pymongo (MongoDB driver)
- pydantic (data validation)

## Future Enhancements

- Elasticsearch integration for advanced search
- Redis caching layer for frequently accessed data
- Bulk operations for efficient data loading
- Data migration utilities
- Backup and restore functionality
- Audit logging for data changes
