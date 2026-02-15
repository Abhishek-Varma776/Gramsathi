"""Prometheus metrics collection for GramSathi AI."""

import time
from typing import Dict, Any, Optional
from functools import wraps
from contextlib import contextmanager

try:
    from prometheus_client import (
        Counter, Histogram, Gauge, Info, Summary,
        CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST
    )
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

from .config import get_config
from .logging import get_logger

logger = get_logger("metrics")


class PrometheusMetrics:
    """Prometheus metrics collector for GramSathi AI."""
    
    def __init__(self, registry: Optional[CollectorRegistry] = None):
        """Initialize Prometheus metrics."""
        self.config = get_config()
        self.registry = registry or CollectorRegistry()
        self.enabled = self.config.monitoring.enable_metrics and PROMETHEUS_AVAILABLE
        
        if not self.enabled:
            if not PROMETHEUS_AVAILABLE:
                logger.warning("Prometheus client not available. Metrics disabled.")
            else:
                logger.info("Metrics collection disabled in configuration.")
            return
        
        # HTTP Request metrics
        self.http_requests_total = Counter(
            'http_requests_total',
            'Total HTTP requests',
            ['method', 'endpoint', 'status'],
            registry=self.registry
        )
        
        self.http_request_duration_seconds = Histogram(
            'http_request_duration_seconds',
            'HTTP request duration in seconds',
            ['method', 'endpoint'],
            registry=self.registry
        )
        
        # Speech processing metrics
        self.speech_processing_duration_seconds = Histogram(
            'speech_processing_duration_seconds',
            'Speech processing duration in seconds',
            ['operation', 'language'],
            registry=self.registry
        )
        
        self.speech_api_errors_total = Counter(
            'speech_api_errors_total',
            'Total speech API errors',
            ['service', 'operation', 'error_type'],
            registry=self.registry
        )
        
        self.audio_duration_seconds = Histogram(
            'audio_duration_seconds',
            'Audio file duration in seconds',
            ['language'],
            registry=self.registry
        )
        
        # AI service metrics
        self.ai_api_requests_total = Counter(
            'ai_api_requests_total',
            'Total AI API requests',
            ['model', 'operation'],
            registry=self.registry
        )
        
        self.ai_api_errors_total = Counter(
            'ai_api_errors_total',
            'Total AI API errors',
            ['model', 'error_type'],
            registry=self.registry
        )
        
        self.ai_response_duration_seconds = Histogram(
            'ai_response_duration_seconds',
            'AI response generation duration in seconds',
            ['model'],
            registry=self.registry
        )
        
        self.ai_tokens_used_total = Counter(
            'ai_tokens_used_total',
            'Total AI tokens used',
            ['model', 'operation'],
            registry=self.registry
        )
        
        # Language detection metrics
        self.language_detection_total = Counter(
            'language_detection_total',
            'Total language detections',
            ['detected_language', 'confidence_level'],
            registry=self.registry
        )
        
        # Intent classification metrics
        self.intent_classification_total = Counter(
            'intent_classification_total',
            'Total intent classifications',
            ['intent', 'language', 'confidence_level'],
            registry=self.registry
        )
        
        # Knowledge base metrics
        self.knowledge_base_queries_total = Counter(
            'knowledge_base_queries_total',
            'Total knowledge base queries',
            ['intent', 'language'],
            registry=self.registry
        )
        
        self.knowledge_base_query_duration_seconds = Histogram(
            'knowledge_base_query_duration_seconds',
            'Knowledge base query duration in seconds',
            ['intent'],
            registry=self.registry
        )
        
        self.knowledge_base_results_count = Histogram(
            'knowledge_base_results_count',
            'Number of results returned from knowledge base',
            ['intent'],
            registry=self.registry
        )
        
        # Database metrics
        self.database_connection_errors_total = Counter(
            'database_connection_errors_total',
            'Total database connection errors',
            ['database', 'operation'],
            registry=self.registry
        )
        
        self.database_query_duration_seconds = Histogram(
            'database_query_duration_seconds',
            'Database query duration in seconds',
            ['database', 'operation'],
            registry=self.registry
        )
        
        # Cache metrics
        self.cache_requests_total = Counter(
            'cache_requests_total',
            'Total cache requests',
            ['operation'],
            registry=self.registry
        )
        
        self.cache_hits_total = Counter(
            'cache_hits_total',
            'Total cache hits',
            registry=self.registry
        )
        
        self.cache_misses_total = Counter(
            'cache_misses_total',
            'Total cache misses',
            registry=self.registry
        )
        
        # System metrics
        self.active_sessions = Gauge(
            'active_sessions',
            'Number of active conversation sessions',
            registry=self.registry
        )
        
        self.system_errors_total = Counter(
            'system_errors_total',
            'Total system errors',
            ['component', 'error_type'],
            registry=self.registry
        )
        
        # Application info
        self.app_info = Info(
            'gramsathi_ai_app',
            'GramSathi AI application information',
            registry=self.registry
        )
        self.app_info.info({
            'version': self.config.app.app_version,
            'environment': self.config.app.environment
        })
        
        logger.info("Prometheus metrics initialized")
    
    def record_http_request(self, method: str, endpoint: str, status: int, duration: float):
        """Record HTTP request metrics."""
        if not self.enabled:
            return
        
        self.http_requests_total.labels(
            method=method,
            endpoint=endpoint,
            status=str(status)
        ).inc()
        
        self.http_request_duration_seconds.labels(
            method=method,
            endpoint=endpoint
        ).observe(duration)
    
    def record_speech_processing(self, operation: str, language: str, 
                                duration: float, audio_duration: Optional[float] = None,
                                success: bool = True, error_type: Optional[str] = None,
                                service: str = "google"):
        """Record speech processing metrics."""
        if not self.enabled:
            return
        
        self.speech_processing_duration_seconds.labels(
            operation=operation,
            language=language
        ).observe(duration)
        
        if audio_duration:
            self.audio_duration_seconds.labels(language=language).observe(audio_duration)
        
        if not success and error_type:
            self.speech_api_errors_total.labels(
                service=service,
                operation=operation,
                error_type=error_type
            ).inc()
    
    def record_ai_request(self, model: str, operation: str, duration: float,
                         tokens_used: Optional[int] = None, success: bool = True,
                         error_type: Optional[str] = None):
        """Record AI service request metrics."""
        if not self.enabled:
            return
        
        self.ai_api_requests_total.labels(
            model=model,
            operation=operation
        ).inc()
        
        self.ai_response_duration_seconds.labels(model=model).observe(duration)
        
        if tokens_used:
            self.ai_tokens_used_total.labels(
                model=model,
                operation=operation
            ).inc(tokens_used)
        
        if not success and error_type:
            self.ai_api_errors_total.labels(
                model=model,
                error_type=error_type
            ).inc()
    
    def record_language_detection(self, detected_language: str, confidence: float):
        """Record language detection metrics."""
        if not self.enabled:
            return
        
        confidence_level = self._get_confidence_level(confidence)
        self.language_detection_total.labels(
            detected_language=detected_language,
            confidence_level=confidence_level
        ).inc()
    
    def record_intent_classification(self, intent: str, language: str, confidence: float):
        """Record intent classification metrics."""
        if not self.enabled:
            return
        
        confidence_level = self._get_confidence_level(confidence)
        self.intent_classification_total.labels(
            intent=intent,
            language=language,
            confidence_level=confidence_level
        ).inc()
    
    def record_knowledge_base_query(self, intent: str, language: str, 
                                   duration: float, results_count: int):
        """Record knowledge base query metrics."""
        if not self.enabled:
            return
        
        self.knowledge_base_queries_total.labels(
            intent=intent,
            language=language
        ).inc()
        
        self.knowledge_base_query_duration_seconds.labels(intent=intent).observe(duration)
        self.knowledge_base_results_count.labels(intent=intent).observe(results_count)
    
    def record_database_operation(self, database: str, operation: str, 
                                 duration: float, success: bool = True):
        """Record database operation metrics."""
        if not self.enabled:
            return
        
        self.database_query_duration_seconds.labels(
            database=database,
            operation=operation
        ).observe(duration)
        
        if not success:
            self.database_connection_errors_total.labels(
                database=database,
                operation=operation
            ).inc()
    
    def record_cache_operation(self, operation: str, hit: Optional[bool] = None):
        """Record cache operation metrics."""
        if not self.enabled:
            return
        
        self.cache_requests_total.labels(operation=operation).inc()
        
        if hit is True:
            self.cache_hits_total.inc()
        elif hit is False:
            self.cache_misses_total.inc()
    
    def record_system_error(self, component: str, error_type: str):
        """Record system error metrics."""
        if not self.enabled:
            return
        
        self.system_errors_total.labels(
            component=component,
            error_type=error_type
        ).inc()
    
    def set_active_sessions(self, count: int):
        """Set active sessions gauge."""
        if not self.enabled:
            return
        
        self.active_sessions.set(count)
    
    @contextmanager
    def measure_time(self, metric_name: str, **labels):
        """Context manager to measure operation time."""
        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            # This is a generic timer - specific metrics should use dedicated methods
            logger.debug(f"Operation {metric_name} took {duration:.3f}s", extra=labels)
    
    def _get_confidence_level(self, confidence: float) -> str:
        """Convert confidence score to level."""
        if confidence >= 0.9:
            return "high"
        elif confidence >= 0.7:
            return "medium"
        else:
            return "low"
    
    def generate_metrics(self) -> bytes:
        """Generate Prometheus metrics output."""
        if not self.enabled:
            return b""
        
        return generate_latest(self.registry)
    
    def get_content_type(self) -> str:
        """Get Prometheus content type."""
        return CONTENT_TYPE_LATEST


# Global metrics instance
_metrics_instance: Optional[PrometheusMetrics] = None


def get_metrics() -> PrometheusMetrics:
    """Get global metrics instance."""
    global _metrics_instance
    if _metrics_instance is None:
        _metrics_instance = PrometheusMetrics()
    return _metrics_instance


def metrics_decorator(operation: str, component: str):
    """Decorator to automatically record metrics for functions."""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            metrics = get_metrics()
            start_time = time.time()
            success = True
            error_type = None
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                success = False
                error_type = type(e).__name__
                raise
            finally:
                duration = time.time() - start_time
                if not success:
                    metrics.record_system_error(component, error_type)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            metrics = get_metrics()
            start_time = time.time()
            success = True
            error_type = None
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                success = False
                error_type = type(e).__name__
                raise
            finally:
                duration = time.time() - start_time
                if not success:
                    metrics.record_system_error(component, error_type)
        
        # Return appropriate wrapper based on function type
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator
