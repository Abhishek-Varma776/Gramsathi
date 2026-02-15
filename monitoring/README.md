# GramSathi AI Monitoring and Logging

This document describes the comprehensive monitoring and logging infrastructure for GramSathi AI.

## Overview

The monitoring system consists of:
- **Prometheus**: Metrics collection and storage
- **Grafana**: Visualization and dashboards
- **Structured Logging**: JSON-formatted logs with PII filtering
- **Health Checks**: Component health monitoring
- **Alerting**: Automated alert generation and delivery

## Architecture

```
┌─────────────────┐
│  GramSathi AI   │
│   Application   │
└────────┬────────┘
         │
         ├─── Metrics ────────► Prometheus ────► Grafana
         │                                          │
         ├─── Logs ──────────► Structured Logs     │
         │                                          │
         └─── Health Checks ─► Health Monitor ─────┘
                                     │
                                     └─── Alerts
```

## Metrics Collection

### Available Metrics

#### HTTP Metrics
- `http_requests_total`: Total HTTP requests by method, endpoint, and status
- `http_request_duration_seconds`: Request duration histogram

#### Speech Processing Metrics
- `speech_processing_duration_seconds`: Speech processing time by operation and language
- `speech_api_errors_total`: Speech API errors by service and error type
- `audio_duration_seconds`: Audio file duration distribution

#### AI Service Metrics
- `ai_api_requests_total`: AI API requests by model and operation
- `ai_api_errors_total`: AI API errors by model and error type
- `ai_response_duration_seconds`: AI response generation time
- `ai_tokens_used_total`: Total AI tokens consumed

#### Language Processing Metrics
- `language_detection_total`: Language detections by language and confidence
- `intent_classification_total`: Intent classifications by intent, language, and confidence

#### Knowledge Base Metrics
- `knowledge_base_queries_total`: KB queries by intent and language
- `knowledge_base_query_duration_seconds`: KB query duration
- `knowledge_base_results_count`: Number of results returned

#### Database Metrics
- `database_connection_errors_total`: Database connection errors
- `database_query_duration_seconds`: Database query duration

#### Cache Metrics
- `cache_requests_total`: Total cache requests
- `cache_hits_total`: Cache hits
- `cache_misses_total`: Cache misses

#### System Metrics
- `active_sessions`: Number of active conversation sessions
- `system_errors_total`: System errors by component and type

### Accessing Metrics

Metrics are exposed at the `/api/v1/monitoring/metrics` endpoint in Prometheus format.

```bash
# View metrics
curl http://localhost:8000/api/v1/monitoring/metrics

# Prometheus scrapes this endpoint every 10 seconds
```

## Health Monitoring

### Health Check Endpoints

#### Comprehensive Health Check
```bash
GET /api/v1/monitoring/health
```

Returns detailed health status of all components:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00Z",
  "uptime_seconds": 3600,
  "checks": {
    "database": {
      "status": "healthy",
      "duration": 0.015,
      "critical": true
    },
    "redis": {
      "status": "healthy",
      "duration": 0.003,
      "critical": false
    },
    "elasticsearch": {
      "status": "healthy",
      "duration": 0.025,
      "critical": false
    }
  },
  "summary": {
    "total_checks": 3,
    "healthy": 3,
    "unhealthy": 0,
    "degraded": 0,
    "health_percentage": 100.0
  }
}
```

#### Liveness Probe (Kubernetes)
```bash
GET /api/v1/monitoring/health/live
```

Simple check if service is running.

#### Readiness Probe (Kubernetes)
```bash
GET /api/v1/monitoring/health/ready
```

Check if service is ready to accept traffic.

#### Specific Component Check
```bash
GET /api/v1/monitoring/health/{check_name}
```

Check specific component (e.g., `database`, `redis`, `elasticsearch`).

### Health Status Values

- **healthy**: All systems operational
- **degraded**: Non-critical components failing, service still operational
- **unhealthy**: Critical components failing, service unavailable
- **unknown**: Unable to determine health status

## Logging

### Log Configuration

Logging is configured in `gramsathi_ai/core/config.py`:

```python
class MonitoringConfig:
    log_level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    log_format: str = "json"  # json or text
    log_file_path: Optional[str] = None
```

Environment variables:
```bash
MONITORING_LOG_LEVEL=INFO
MONITORING_LOG_FORMAT=json
MONITORING_LOG_FILE_PATH=/app/logs/gramsathi.log
```

### Log Format

Logs are structured in JSON format with PII filtering:

```json
{
  "timestamp": "2024-01-01T00:00:00.000Z",
  "level": "INFO",
  "logger": "gramsathi_ai.services.orchestration",
  "message": "Processing voice query",
  "module": "orchestration",
  "function": "process_voice_query",
  "line": 123,
  "request_id": "req_abc123",
  "language": "hi",
  "intent": "scheme",
  "duration": 1.234
}
```

### PII Filtering

All logs automatically filter personally identifiable information:
- Phone numbers
- Email addresses
- Audio data
- Personal information
- Credentials and tokens

Configure PII filtering:
```bash
SECURITY_ANONYMIZE_LOGS=true
SECURITY_LOG_USER_QUERIES=false
```

### Log Levels

- **DEBUG**: Detailed diagnostic information
- **INFO**: General informational messages
- **WARNING**: Warning messages for potentially harmful situations
- **ERROR**: Error messages for failures
- **CRITICAL**: Critical errors requiring immediate attention

### Accessing Logs

#### Docker Logs
```bash
# View application logs
docker-compose logs -f gramsathi-ai

# View specific service logs
docker-compose logs -f mongodb
docker-compose logs -f redis
```

#### Log Files
Logs are stored in `./logs/` directory when `log_file_path` is configured.

## Alerting

### Alert System

The alerting system monitors metrics and health checks, triggering alerts when thresholds are exceeded.

### Default Alert Rules

1. **High Error Rate**: Error rate > 5%
2. **High Latency**: 95th percentile latency > 5 seconds
3. **Service Unavailable**: Service health check fails
4. **High Memory Usage**: Memory usage > 1024MB
5. **Database Connection Failure**: Database connection errors
6. **Speech API Failure**: Speech API error rate > 10%
7. **AI API Failure**: AI API error rate > 10%
8. **High Cache Miss Rate**: Cache miss rate > 80%

### Alert Severity Levels

- **INFO**: Informational alerts
- **WARNING**: Warning conditions
- **ERROR**: Error conditions
- **CRITICAL**: Critical conditions requiring immediate action

### Viewing Alerts

```bash
# Get recent alerts
GET /api/v1/monitoring/alerts?limit=100

# Filter by severity
GET /api/v1/monitoring/alerts?severity=critical

# Filter by component
GET /api/v1/monitoring/alerts?component=speech_processing
```

### Testing Alerts

```bash
# Send test alert
POST /api/v1/monitoring/test-alert
{
  "title": "Test Alert",
  "message": "This is a test",
  "severity": "info"
}
```

## Prometheus Configuration

Prometheus configuration is in `monitoring/prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'gramsathi-ai'
    static_configs:
      - targets: ['gramsathi-ai:8000']
    metrics_path: '/api/v1/monitoring/metrics'
    scrape_interval: 10s
```

### Accessing Prometheus

- URL: http://localhost:9090
- Query metrics using PromQL
- View targets and alerts

Example queries:
```promql
# Request rate
rate(http_requests_total[5m])

# Error rate
rate(http_requests_total{status=~"5.."}[5m])

# 95th percentile latency
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Cache hit rate
rate(cache_hits_total[5m]) / rate(cache_requests_total[5m])
```

## Grafana Dashboards

### Accessing Grafana

- URL: http://localhost:3000
- Default credentials: admin/admin
- Prometheus datasource pre-configured

### Dashboard Panels

1. **System Overview**
   - Request rate
   - Error rate
   - Latency percentiles
   - Active sessions

2. **Speech Processing**
   - Speech-to-text duration
   - Text-to-speech duration
   - Audio processing metrics
   - API error rates

3. **AI Services**
   - AI response time
   - Token usage
   - Model performance
   - Error rates

4. **Database & Cache**
   - Query duration
   - Connection errors
   - Cache hit/miss rates
   - Active connections

5. **Health Status**
   - Component health
   - Uptime
   - Alert history

## Performance Monitoring

### Key Performance Indicators (KPIs)

1. **Response Time**: < 5 seconds (95th percentile)
2. **Error Rate**: < 1%
3. **Availability**: > 99.5%
4. **Cache Hit Rate**: > 80%
5. **Speech Processing Time**: < 3 seconds
6. **AI Response Time**: < 2 seconds

### Monitoring Best Practices

1. **Set up alerts** for critical metrics
2. **Review dashboards** regularly
3. **Analyze trends** over time
4. **Investigate anomalies** promptly
5. **Optimize based on metrics**

## Troubleshooting

### High Error Rate

1. Check error logs: `docker-compose logs gramsathi-ai | grep ERROR`
2. Review alert history: `GET /api/v1/monitoring/alerts?severity=error`
3. Check component health: `GET /api/v1/monitoring/health`
4. Investigate specific errors in Grafana

### High Latency

1. Check slow queries in logs
2. Review database query duration metrics
3. Check external API response times
4. Analyze cache hit rates

### Service Unavailable

1. Check health endpoint: `GET /api/v1/monitoring/health`
2. Verify database connectivity
3. Check Redis and Elasticsearch status
4. Review recent deployments or changes

### Memory Issues

1. Monitor `process_resident_memory_bytes` metric
2. Check for memory leaks in logs
3. Review active sessions count
4. Consider scaling resources

## Production Deployment

### Recommended Configuration

```bash
# Application
APP_ENVIRONMENT=production
APP_DEBUG=false

# Monitoring
MONITORING_LOG_LEVEL=INFO
MONITORING_LOG_FORMAT=json
MONITORING_ENABLE_METRICS=true
MONITORING_ENABLE_TRACING=true

# Security
SECURITY_FORCE_HTTPS=true
SECURITY_ANONYMIZE_LOGS=true
SECURITY_LOG_USER_QUERIES=false

# Health Checks
MONITORING_HEALTH_CHECK_INTERVAL=30
MONITORING_HEALTH_CHECK_TIMEOUT=5
```

### External Monitoring Services

Consider integrating with:
- **Datadog**: Full-stack monitoring
- **New Relic**: Application performance monitoring
- **Sentry**: Error tracking
- **PagerDuty**: Incident management

## API Reference

### Monitoring Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/monitoring/metrics` | GET | Prometheus metrics |
| `/api/v1/monitoring/health` | GET | Comprehensive health check |
| `/api/v1/monitoring/health/live` | GET | Liveness probe |
| `/api/v1/monitoring/health/ready` | GET | Readiness probe |
| `/api/v1/monitoring/health/{name}` | GET | Specific health check |
| `/api/v1/monitoring/alerts` | GET | Alert history |
| `/api/v1/monitoring/stats` | GET | System statistics |
| `/api/v1/monitoring/test-alert` | POST | Send test alert |

## Support

For issues or questions:
1. Check logs and metrics
2. Review health status
3. Consult this documentation
4. Contact the development team
