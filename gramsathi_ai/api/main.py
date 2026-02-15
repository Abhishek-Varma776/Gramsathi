"""Main FastAPI application for GramSathi AI."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from gramsathi_ai.core.config import get_config
kb_router = None
voice_router = None
monitoring_router = None
get_knowledge_base_service = None
from gramsathi_ai.utils.middleware import setup_security_middleware
from gramsathi_ai.core.metrics import get_metrics
from gramsathi_ai.core.health import get_health_monitor
from gramsathi_ai.core.logging import setup_logging

# Setup logging first
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting GramSathi AI API...")
    config = get_config()
    
    # Initialize metrics
    metrics = get_metrics()
    logger.info("Metrics collection initialized")
    
    # Initialize health monitor
    health_monitor = get_health_monitor()
    
    # Register health checks
    from gramsathi_ai.core.health import (
        check_database_connection,
        check_redis_connection,
        check_elasticsearch_connection
    )
    
    # Initialize knowledge base service (optional)
    try:
        if get_knowledge_base_service is None:
            # Import lazily to avoid import-time failures when optional DB deps are missing
            from gramsathi_ai.services.knowledge_base import get_knowledge_base_service as _get_kb
            get_kb = _get_kb
        else:
            get_kb = get_knowledge_base_service

        kb_service = get_kb()
        await kb_service.initialize()
        logger.info("Knowledge base service initialized")
    except Exception as exc:  # pragma: no cover - best-effort startup
        logger.warning("Knowledge base service unavailable at startup: %s", exc)
        kb_service = None
    
    # Register health checks with actual service instances
    if hasattr(kb_service, 'db_client'):
        health_monitor.register_check(
            "database",
            lambda: check_database_connection(kb_service.db_client),
            critical=True
        )
    
    if hasattr(kb_service, 'redis_client'):
        health_monitor.register_check(
            "redis",
            lambda: check_redis_connection(kb_service.redis_client),
            critical=False
        )
    
    if hasattr(kb_service, 'es_client'):
        health_monitor.register_check(
            "elasticsearch",
            lambda: check_elasticsearch_connection(kb_service.es_client),
            critical=False
        )
    
    # Start health monitoring (best-effort)
    try:
        await health_monitor.start_monitoring()
        logger.info("Health monitoring started")
    except Exception as exc:  # pragma: no cover - best-effort startup
        logger.warning("Health monitoring failed to start: %s", exc)
    
    yield
    
    # Shutdown
    logger.info("Shutting down GramSathi AI API...")
    try:
        await health_monitor.stop_monitoring()
    except Exception:
        logger.debug("Health monitor stop failed or was not running")

    if kb_service is not None:
        try:
            await kb_service.shutdown()
        except Exception:
            logger.debug("Knowledge base service shutdown failed or was not initialized")

    logger.info("GramSathi AI API shut down")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    config = get_config()
    
    app = FastAPI(
        title=config.app.app_name,
        version=config.app.app_version,
        description="Voice-based multilingual AI assistant for Indian communities",
        docs_url=config.app.api_docs_url,
        lifespan=lifespan
    )
    
    # Add trusted host middleware (security)
    if config.app.environment == 'production':
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=["*"]  # Configure with actual allowed hosts in production
        )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.security.cors_origins,
        allow_credentials=True,
        allow_methods=config.security.cors_methods,
        allow_headers=config.security.cors_headers,
    )
    
    # Add security middleware (HTTPS, PII filtering, rate limiting, etc.)
    setup_security_middleware(app)
    
    # Include routers if available (import lazily)
    try:
        from gramsathi_ai.api.monitoring import router as monitoring_router
        app.include_router(monitoring_router, prefix=config.app.api_prefix)
    except Exception:
        logger.debug("Monitoring router not available")

    try:
        from gramsathi_ai.api.knowledge_base import router as kb_router
        app.include_router(kb_router, prefix=config.app.api_prefix)
    except Exception:
        logger.debug("Knowledge base router not available")

    try:
        from gramsathi_ai.api.voice import router as voice_router
        app.include_router(voice_router, prefix=config.app.api_prefix)
    except Exception:
        logger.debug("Voice router not available")
    
    @app.get("/")
    async def root():
        """Root endpoint."""
        return {
            "name": config.app.app_name,
            "version": config.app.app_version,
            "status": "running",
            "security": {
                "https_enforced": config.security.force_https,
                "pii_filtering": config.security.anonymize_logs,
                "rate_limiting": True
            }
        }
    
    @app.get("/health")
    async def health():
        """Health check endpoint."""
        return {"status": "healthy"}
    
    logger.info(f"GramSathi AI application created (environment: {config.app.environment})")
    
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    config = get_config()
    
    uvicorn.run(
        "gramsathi_ai.api.main:app",
        host=config.app.api_host,
        port=config.app.api_port,
        reload=config.app.debug
    )
