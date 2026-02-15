"""Core components and interfaces for GramSathi AI."""

from .error_handler import (
    ErrorHandler,
    ErrorContext,
    ErrorResponse,
    ErrorSeverity,
    FallbackStrategy,
    handle_error
)

from .fallback import (
    FallbackManager,
    FallbackChain,
    FallbackResult,
    FallbackProvider,
    ServiceType,
    CachedResponseFallback,
    AlternativeServiceFallback,
    SimplifiedResponseFallback,
    TextModeFallback,
    get_fallback_manager,
    create_speech_to_text_fallback_chain,
    create_text_to_speech_fallback_chain,
    create_ai_reasoning_fallback_chain,
    create_knowledge_base_fallback_chain
)

from .health import (
    HealthMonitor,
    HealthCheck,
    HealthStatus,
    get_health_monitor,
    check_database_connection,
    check_redis_connection,
    check_elasticsearch_connection,
    check_external_api
)

__all__ = [
    'ErrorHandler',
    'ErrorContext',
    'ErrorResponse',
    'ErrorSeverity',
    'FallbackStrategy',
    'handle_error',
    'FallbackManager',
    'FallbackChain',
    'FallbackResult',
    'FallbackProvider',
    'ServiceType',
    'CachedResponseFallback',
    'AlternativeServiceFallback',
    'SimplifiedResponseFallback',
    'TextModeFallback',
    'get_fallback_manager',
    'create_speech_to_text_fallback_chain',
    'create_text_to_speech_fallback_chain',
    'create_ai_reasoning_fallback_chain',
    'create_knowledge_base_fallback_chain',
    'HealthMonitor',
    'HealthCheck',
    'HealthStatus',
    'get_health_monitor',
    'check_database_connection',
    'check_redis_connection',
    'check_elasticsearch_connection',
    'check_external_api'
]