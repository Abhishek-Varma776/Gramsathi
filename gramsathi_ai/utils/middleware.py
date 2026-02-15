"""Security middleware for GramSathi AI."""

import time
import logging
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from gramsathi_ai.core.config import get_config
from gramsathi_ai.utils.security import PIIDetector, get_data_anonymizer

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware to add security headers to all responses."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add security headers to response."""
        response = await call_next(request)
        
        # Security headers
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Content-Security-Policy'] = "default-src 'self'"
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        return response


class HTTPSRedirectMiddleware(BaseHTTPMiddleware):
    """Middleware to enforce HTTPS connections."""
    
    def __init__(self, app: ASGIApp):
        """Initialize HTTPS redirect middleware."""
        super().__init__(app)
        self.config = get_config()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Redirect HTTP to HTTPS if force_https is enabled."""
        # Skip in development mode
        if not self.config.security.force_https or self.config.app.environment == 'development':
            return await call_next(request)
        
        # Check if request is HTTPS
        if request.url.scheme != 'https':
            # Check for proxy headers
            forwarded_proto = request.headers.get('X-Forwarded-Proto', '')
            if forwarded_proto != 'https':
                # Redirect to HTTPS
                https_url = request.url.replace(scheme='https')
                return JSONResponse(
                    status_code=301,
                    content={'detail': 'Redirecting to HTTPS'},
                    headers={'Location': str(https_url)}
                )
        
        return await call_next(request)


class PIIFilterMiddleware(BaseHTTPMiddleware):
    """Middleware to detect and filter PII from requests and responses."""
    
    def __init__(self, app: ASGIApp):
        """Initialize PII filter middleware."""
        super().__init__(app)
        self.config = get_config()
        self.anonymizer = get_data_anonymizer()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Filter PII from request and response."""
        # Only filter if anonymization is enabled
        if not self.config.security.anonymize_logs:
            return await call_next(request)
        
        # Check request body for PII (for logging purposes)
        if request.method in ['POST', 'PUT', 'PATCH']:
            try:
                # Read body
                body = await request.body()
                
                # Check for PII in body
                if body:
                    body_text = body.decode('utf-8', errors='ignore')
                    if PIIDetector.has_pii(body_text):
                        logger.warning(
                            f"PII detected in request to {request.url.path}",
                            extra={'path': request.url.path, 'method': request.method}
                        )
                
                # Restore body for downstream processing
                async def receive():
                    return {'type': 'http.request', 'body': body}
                
                request._receive = receive
                
            except Exception as e:
                logger.error(f"Error checking request for PII: {str(e)}")
        
        # Process request
        response = await call_next(request)
        
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware to log requests with PII filtering."""
    
    def __init__(self, app: ASGIApp):
        """Initialize request logging middleware."""
        super().__init__(app)
        self.config = get_config()
        self.anonymizer = get_data_anonymizer()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Log request with anonymization."""
        start_time = time.time()
        
        # Anonymize client IP
        client_ip = request.client.host if request.client else 'unknown'
        anonymized_ip = self.anonymizer.anonymize_ip_address(client_ip)
        
        # Process request
        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            
            # Log request (with anonymized data)
            log_data = {
                'method': request.method,
                'path': request.url.path,
                'status_code': response.status_code,
                'process_time': f"{process_time:.3f}s",
                'client_ip': anonymized_ip if self.config.security.anonymize_logs else client_ip,
                'user_agent': request.headers.get('user-agent', 'unknown')[:100]  # Truncate
            }
            
            logger.info(
                f"{request.method} {request.url.path} - {response.status_code}",
                extra=log_data
            )
            
            # Add processing time header
            response.headers['X-Process-Time'] = f"{process_time:.3f}"
            
            return response
            
        except Exception as e:
            process_time = time.time() - start_time
            
            logger.error(
                f"{request.method} {request.url.path} - Error: {str(e)}",
                extra={
                    'method': request.method,
                    'path': request.url.path,
                    'process_time': f"{process_time:.3f}s",
                    'client_ip': anonymized_ip if self.config.security.anonymize_logs else client_ip,
                    'error': str(e)
                },
                exc_info=True
            )
            
            raise


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple rate limiting middleware."""
    
    def __init__(self, app: ASGIApp):
        """Initialize rate limit middleware."""
        super().__init__(app)
        self.config = get_config()
        self.requests = {}  # IP -> (count, window_start)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Apply rate limiting."""
        # Skip rate limiting in development
        if self.config.app.environment == 'development':
            return await call_next(request)
        
        # Get client IP
        client_ip = request.client.host if request.client else 'unknown'
        
        # Check rate limit
        current_time = time.time()
        window_size = self.config.security.rate_limit_window
        max_requests = self.config.security.rate_limit_requests
        
        if client_ip in self.requests:
            count, window_start = self.requests[client_ip]
            
            # Check if window has expired
            if current_time - window_start > window_size:
                # Reset window
                self.requests[client_ip] = (1, current_time)
            else:
                # Increment count
                if count >= max_requests:
                    # Rate limit exceeded
                    return JSONResponse(
                        status_code=429,
                        content={
                            'detail': 'Rate limit exceeded. Please try again later.',
                            'retry_after': int(window_size - (current_time - window_start))
                        },
                        headers={
                            'Retry-After': str(int(window_size - (current_time - window_start)))
                        }
                    )
                
                self.requests[client_ip] = (count + 1, window_start)
        else:
            # First request from this IP
            self.requests[client_ip] = (1, current_time)
        
        # Clean up old entries periodically
        if len(self.requests) > 10000:  # Prevent memory bloat
            self._cleanup_old_entries(current_time, window_size)
        
        return await call_next(request)
    
    def _cleanup_old_entries(self, current_time: float, window_size: int):
        """Remove expired rate limit entries."""
        expired_ips = [
            ip for ip, (_, window_start) in self.requests.items()
            if current_time - window_start > window_size
        ]
        for ip in expired_ips:
            del self.requests[ip]


def setup_security_middleware(app):
    """
    Add all security middleware to the FastAPI app.
    
    Args:
        app: FastAPI application instance
    """
    # Add middleware in reverse order (last added is executed first)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(HTTPSRedirectMiddleware)
    app.add_middleware(PIIFilterMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(RateLimitMiddleware)
    
    logger.info("Security middleware configured")
