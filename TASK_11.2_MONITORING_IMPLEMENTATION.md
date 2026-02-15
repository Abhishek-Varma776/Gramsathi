# Task 11.2: Monitoring and Logging Implementation

## Summary

Successfully implemented comprehensive monitoring and logging infrastructure for GramSathi AI, including:
- Prometheus metrics collection
- Health monitoring system
- Alerting framework
- Structured logging with PII filtering
- Monitoring API endpoints
- Grafana dashboard configuration

## Implementation Details

### 1. Metrics Collection (`gramsathi_ai/core/metrics.py`)

Implemented Prometheus-based metrics collection with the following metric types:

#### HTTP Metrics
- `http_requests_total`: Total requests by method, endpoint, and status
- `http_request_duration_seconds`: Request duration histogram

#### Speech Processing Metrics
- `speech_processing_duration_seconds`: Processing time by operation and language
- `speech_api_errors_total`: API errors by service and error type
- `audio_duration_seconds`: Audio file duration distribution

#### AI Service Metrics
- `ai_api_requests_total`: API requests by model and operation
- `ai_api_errors_total`: API errors by model and error type
- `ai_response_duration_seconds`: Response generation time
- `ai_tokens_used_total`: Token consumption tracking

#### Language Processing Metrics
- `language_detection_total`: Detections by language and confidence
- `intent_classification_total`: Classifications by intent, language, and confidence

#### Knowledge Base Metrics
- `knowledge_base_queries_total`: Queries by intent and language
- `knowledge_base_query_duration_seconds`: Query duration
- `knowledge_base_results_count`: Results returned

#### Database & Cache Metrics
- `database_connection_errors_total`: Connection errors
- `database_query_duration_seconds`: Query duration
- `cache_requests_total`, `cache_hits_total`, `cache_misses_total`: Cache performance

#### System Metrics
- `active_sessions`: Active conversation sessions
- `system_errors_total`: System errors by component and type

### 2. Health Monitoring (`gramsathi_ai/core/health.py`)

Implemented comprehensive health monitoring system:

#### Features
- **Health Checks**: Pluggable health check system for components
- **Health Status**: healthy, unhealthy, degraded, unknown
- **Continuous Monitoring**: Background monitoring with configurable intervals
- **Critical vs Non-Critical**: Differentiate between critical and non-critical checks
- **Timeout Handling**: Configurable timeouts for health checks
- **Alert Integration**: Automatic alert triggering on health issues

#### Health Check Functions
- `check_database_connection()`: MongoDB connectivity
- `check_redis_connection()`: Redis connectivity
- `check_elasticsearch_connection()`: Elasticsearch cluster health
- `check_external_api()`: Generic external API health check

### 3. Alerting System (`gramsathi_ai/core/alerts.py`)

Implemented flexible alerting framework:

#### Features
- **Alert Severity**: INFO, WARNING, ERROR, CRITICAL
- **Alert Channels**: LOG, EMAIL, SLACK, WEBHOOK, SMS (extensible)
- **Alert Rules**: Condition-based alert triggering with cooldown
- **Alert History**: Queryable alert history with filtering
- **Default Rules**: Pre-configured rules for common issues

#### Default Alert Rules
1. High Error Rate (>5%)
2. High Latency (>5s at 95th percentile)
3. Service Unavailable
4. High Memory Usage (>1024MB)
5. Database Connection Failure
6. Speech API Failure (>10% error rate)
7. AI API Failure (>10% error rate)
8. High Cache Miss Rate (>80%)

### 4. Monitoring API (`gramsathi_ai/api/monitoring.py`)

Created comprehensive monitoring API endpoints:

#### Endpoints
- `GET /api/v1/monitoring/metrics`: Prometheus metrics
- `GET /api/v1/monitoring/health`: Comprehensive health check
- `GET /api/v1/monitoring/health/live`: Kubernetes liveness probe
- `GET /api/v1/monitoring/health/ready`: Kubernetes readiness probe
- `GET /api/v1/monitoring/health/{name}`: Specific component health
- `GET /api/v1/monitoring/alerts`: Alert history with filtering
- `GET /api/v1/monitoring/stats`: System statistics summary
- `POST /api/v1/monitoring/test-alert`: Test alert system

### 5. Logging Enhancements

Enhanced existing logging infrastructure:
- Integrated metrics collection into orchestration service
- Added structured logging with JSON format
- PII filtering for all logs
- Performance monitoring decorators
- Request/response logging middleware

### 6. Configuration

Updated monitoring configuration in `gramsathi_ai/core/config.py`:

```python
class MonitoringConfig:
    log_level: str = "INFO"
    log_format: str = "json"
    enable_metrics: bool = True
    metrics_port: int = 8080
    metrics_path: str = "/metrics"
    health_check_interval: int = 30
    health_check_timeout: int = 5
    enable_tracing: bool = True
    trace_sample_rate: float = 0.1
    slow_query_threshold: float = 1.0
```

### 7. Docker Integration

Updated `docker-compose.yml` with monitoring services:
- Prometheus for metrics collection
- Grafana for visualization
- Pre-configured datasources and dashboards

### 8. Documentation

Created comprehensive monitoring documentation:
- `monitoring/README.md`: Complete monitoring guide
- Prometheus configuration examples
- Grafana dashboard setup
- Troubleshooting guide
- API reference

## Files Created

1. `gramsathi_ai/core/metrics.py` - Prometheus metrics collection
2. `gramsathi_ai/core/health.py` - Health monitoring system
3. `gramsathi_ai/core/alerts.py` - Alerting framework
4. `gramsathi_ai/api/monitoring.py` - Monitoring API endpoints
5. `monitoring/README.md` - Comprehensive monitoring documentation
6. `monitoring/grafana/datasources/prometheus.yml` - Grafana datasource config
7. `monitoring/grafana/dashboards/dashboard.yml` - Grafana dashboard config
8. `tests/test_monitoring.py` - Comprehensive test suite (32 tests)
9. `TASK_11.2_MONITORING_IMPLEMENTATION.md` - This summary document

## Files Modified

1. `gramsathi_ai/api/main.py` - Integrated monitoring into main app
2. `gramsathi_ai/core/__init__.py` - Updated exports for new modules
3. `gramsathi_ai/services/orchestration.py` - Added metrics collection

## Testing

Created comprehensive test suite with 32 tests covering:
- Metrics collection and recording
- Health check registration and execution
- Health status calculation
- Alert creation and management
- Alert rule evaluation
- Alert history and filtering

**Test Results**: All 32 tests passing ✓

## Usage Examples

### Recording Metrics

```python
from gramsathi_ai.core.metrics import get_metrics

metrics = get_metrics()

# Record HTTP request
metrics.record_http_request("GET", "/api/v1/health", 200, 0.123)

# Record speech processing
metrics.record_speech_processing(
    operation="transcribe",
    language="hi",
    duration=1.5,
    audio_duration=3.0,
    success=True
)

# Record AI request
metrics.record_ai_request(
    model="gpt-4",
    operation="generate_response",
    duration=2.3,
    tokens_used=150,
    success=True
)
```

### Health Monitoring

```python
from gramsathi_ai.core.health import get_health_monitor

monitor = get_health_monitor()

# Register health check
async def check_service():
    # Check service health
    return True

monitor.register_check("my_service", check_service, critical=True)

# Run all checks
health_report = await monitor.run_all_checks()
print(health_report['status'])  # healthy, degraded, or unhealthy
```

### Alerting

```python
from gramsathi_ai.core.alerts import get_alert_manager, AlertSeverity

manager = get_alert_manager()

# Send custom alert
await manager.send_custom_alert(
    title="High Error Rate",
    message="Error rate exceeded threshold",
    severity=AlertSeverity.CRITICAL,
    component="speech_processing",
    metadata={"error_rate": 0.15}
)

# Get alert history
alerts = manager.get_alert_history(limit=100, severity=AlertSeverity.CRITICAL)
```

### API Usage

```bash
# Get metrics
curl http://localhost:8000/api/v1/monitoring/metrics

# Check health
curl http://localhost:8000/api/v1/monitoring/health

# Get alerts
curl http://localhost:8000/api/v1/monitoring/alerts?severity=critical

# Get system stats
curl http://localhost:8000/api/v1/monitoring/stats
```

## Prometheus Queries

Example PromQL queries for monitoring:

```promql
# Request rate
rate(http_requests_total[5m])

# Error rate
rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])

# 95th percentile latency
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Cache hit rate
rate(cache_hits_total[5m]) / rate(cache_requests_total[5m])

# Active sessions
active_sessions

# Speech processing errors
rate(speech_api_errors_total[5m])
```

## Grafana Dashboards

Access Grafana at http://localhost:3000 (default: admin/admin)

Recommended dashboard panels:
1. System Overview (request rate, error rate, latency)
2. Speech Processing (STT/TTS duration, API errors)
3. AI Services (response time, token usage)
4. Database & Cache (query duration, cache hit rate)
5. Health Status (component health, uptime)

## Key Performance Indicators (KPIs)

Monitoring targets:
- **Response Time**: < 5 seconds (95th percentile)
- **Error Rate**: < 1%
- **Availability**: > 99.5%
- **Cache Hit Rate**: > 80%
- **Speech Processing Time**: < 3 seconds
- **AI Response Time**: < 2 seconds

## Production Deployment

### Environment Variables

```bash
# Monitoring
MONITORING_LOG_LEVEL=INFO
MONITORING_LOG_FORMAT=json
MONITORING_ENABLE_METRICS=true
MONITORING_ENABLE_TRACING=true
MONITORING_HEALTH_CHECK_INTERVAL=30

# Security
SECURITY_ANONYMIZE_LOGS=true
SECURITY_LOG_USER_QUERIES=false
```

### Kubernetes Integration

The health endpoints support Kubernetes probes:
- Liveness: `/api/v1/monitoring/health/live`
- Readiness: `/api/v1/monitoring/health/ready`

Example Kubernetes configuration:

```yaml
livenessProbe:
  httpGet:
    path: /api/v1/monitoring/health/live
    port: 8000
  initialDelaySeconds: 30
  periodSeconds: 10

readinessProbe:
  httpGet:
    path: /api/v1/monitoring/health/ready
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 5
```

## Benefits

1. **Comprehensive Visibility**: Full observability into system behavior
2. **Proactive Monitoring**: Early detection of issues through alerts
3. **Performance Optimization**: Identify bottlenecks and optimize
4. **Reliability**: Health checks ensure system availability
5. **Debugging**: Detailed logs and metrics for troubleshooting
6. **Compliance**: PII filtering ensures privacy compliance
7. **Scalability**: Metrics help identify scaling needs

## Next Steps

1. Configure external alerting channels (email, Slack, PagerDuty)
2. Create custom Grafana dashboards for specific use cases
3. Set up log aggregation (ELK stack or similar)
4. Implement distributed tracing (Jaeger or Zipkin)
5. Add business metrics (user engagement, query success rate)
6. Configure alert escalation policies
7. Set up automated incident response

## Validation

Task 11.2 is complete and validated:
- ✓ Comprehensive logging throughout the system
- ✓ Performance metrics collection (Prometheus)
- ✓ Health monitoring and checks
- ✓ Alerting system with default rules
- ✓ Monitoring API endpoints
- ✓ Documentation and examples
- ✓ All tests passing (32/32)
- ✓ Docker integration with Prometheus and Grafana

The monitoring and logging infrastructure is production-ready and provides comprehensive observability for the GramSathi AI system.
