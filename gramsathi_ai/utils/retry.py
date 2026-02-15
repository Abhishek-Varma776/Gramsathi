"""Retry handling utilities for GramSathi AI."""

import asyncio
import logging
import random
from typing import Any, Callable, Dict, List, Optional, Type, Union
from functools import wraps

from ..core.exceptions import (
    GramSathiError, 
    ServiceUnavailableError, 
    RateLimitError,
    ExternalServiceError,
    CircuitBreakerError
)


logger = logging.getLogger(__name__)


class RetryConfig:
    """Configuration for retry behavior."""
    
    def __init__(self, 
                 max_attempts: int = 3,
                 base_delay: float = 1.0,
                 max_delay: float = 60.0,
                 backoff_multiplier: float = 2.0,
                 jitter: bool = True,
                 retryable_exceptions: Optional[List[Type[Exception]]] = None):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.backoff_multiplier = backoff_multiplier
        self.jitter = jitter
        self.retryable_exceptions = retryable_exceptions or [
            ConnectionError,
            TimeoutError,
            ServiceUnavailableError,
            ExternalServiceError
        ]


class CircuitBreaker:
    """Circuit breaker implementation for external services."""
    
    def __init__(self, 
                 failure_threshold: int = 5,
                 recovery_timeout: float = 60.0,
                 expected_exception: Type[Exception] = Exception):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'closed'  # closed, open, half-open
    
    def __call__(self, func):
        """Decorator for circuit breaker."""
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await self.call(func, *args, **kwargs)
        return wrapper
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection."""
        if self.state == 'open':
            if self._should_attempt_reset():
                self.state = 'half-open'
                logger.info(f"Circuit breaker half-open for {func.__name__}")
            else:
                raise CircuitBreakerError(
                    f"Circuit breaker open for {func.__name__}",
                    service_name=func.__name__,
                    failure_count=self.failure_count
                )
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
            
        except self.expected_exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt reset."""
        if self.last_failure_time is None:
            return True
        
        import time
        return time.time() - self.last_failure_time >= self.recovery_timeout
    
    def _on_success(self):
        """Handle successful call."""
        self.failure_count = 0
        self.state = 'closed'
        if self.state == 'half-open':
            logger.info("Circuit breaker reset to closed")
    
    def _on_failure(self):
        """Handle failed call."""
        self.failure_count += 1
        import time
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = 'open'
            logger.warning(f"Circuit breaker opened after {self.failure_count} failures")


class RetryHandler:
    """Handles retry logic with exponential backoff and circuit breaker."""
    
    def __init__(self, default_config: Optional[RetryConfig] = None):
        self.default_config = default_config or RetryConfig()
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
    
    def get_circuit_breaker(self, service_name: str) -> CircuitBreaker:
        """Get or create circuit breaker for service."""
        if service_name not in self.circuit_breakers:
            self.circuit_breakers[service_name] = CircuitBreaker()
        return self.circuit_breakers[service_name]
    
    async def execute_with_retry(self, 
                               func: Callable,
                               *args,
                               config: Optional[RetryConfig] = None,
                               service_name: Optional[str] = None,
                               **kwargs) -> Any:
        """Execute function with retry logic."""
        retry_config = config or self.default_config
        service_name = service_name or func.__name__
        
        # Get circuit breaker for service
        circuit_breaker = self.get_circuit_breaker(service_name)
        
        last_exception = None
        
        for attempt in range(retry_config.max_attempts):
            try:
                # Execute with circuit breaker protection
                result = await circuit_breaker.call(func, *args, **kwargs)
                
                if attempt > 0:
                    logger.info(f"Function {func.__name__} succeeded on attempt {attempt + 1}")
                
                return result
                
            except Exception as e:
                last_exception = e
                
                # Check if exception is retryable
                if not self._is_retryable(e, retry_config.retryable_exceptions):
                    logger.error(f"Non-retryable error in {func.__name__}: {e}")
                    raise e
                
                # Check if we should retry
                if attempt < retry_config.max_attempts - 1:
                    delay = self._calculate_delay(attempt, retry_config)
                    logger.warning(
                        f"Attempt {attempt + 1} failed for {func.__name__}: {e}. "
                        f"Retrying in {delay:.2f}s"
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(
                        f"All {retry_config.max_attempts} attempts failed for {func.__name__}: {e}"
                    )
        
        # All attempts failed
        raise last_exception
    
    def _is_retryable(self, exception: Exception, retryable_exceptions: List[Type[Exception]]) -> bool:
        """Check if exception is retryable."""
        # Handle rate limiting specially
        if isinstance(exception, RateLimitError):
            return True
        
        # Check against retryable exception types
        return any(isinstance(exception, exc_type) for exc_type in retryable_exceptions)
    
    def _calculate_delay(self, attempt: int, config: RetryConfig) -> float:
        """Calculate delay for next retry attempt."""
        # Exponential backoff
        delay = config.base_delay * (config.backoff_multiplier ** attempt)
        
        # Cap at max delay
        delay = min(delay, config.max_delay)
        
        # Add jitter to avoid thundering herd
        if config.jitter:
            jitter_range = delay * 0.1  # 10% jitter
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0, delay)


# Decorator for automatic retry
def retry(max_attempts: int = 3, 
          base_delay: float = 1.0,
          backoff_multiplier: float = 2.0,
          retryable_exceptions: Optional[List[Type[Exception]]] = None):
    """Decorator for automatic retry with exponential backoff."""
    
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            config = RetryConfig(
                max_attempts=max_attempts,
                base_delay=base_delay,
                backoff_multiplier=backoff_multiplier,
                retryable_exceptions=retryable_exceptions
            )
            
            handler = RetryHandler()
            return await handler.execute_with_retry(func, *args, config=config, **kwargs)
        
        return wrapper
    return decorator


# Decorator for circuit breaker
def circuit_breaker(failure_threshold: int = 5, 
                   recovery_timeout: float = 60.0,
                   expected_exception: Type[Exception] = Exception):
    """Decorator for circuit breaker pattern."""
    
    def decorator(func):
        breaker = CircuitBreaker(
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
            expected_exception=expected_exception
        )
        return breaker(func)
    
    return decorator


# Service-specific retry configurations
SPEECH_SERVICE_RETRY_CONFIG = RetryConfig(
    max_attempts=3,
    base_delay=1.0,
    max_delay=10.0,
    backoff_multiplier=2.0,
    retryable_exceptions=[
        ConnectionError,
        TimeoutError,
        ServiceUnavailableError,
        ExternalServiceError,
        # Add speech-specific exceptions
    ]
)

AI_SERVICE_RETRY_CONFIG = RetryConfig(
    max_attempts=2,  # AI services are usually more expensive
    base_delay=2.0,
    max_delay=30.0,
    backoff_multiplier=3.0,
    retryable_exceptions=[
        ConnectionError,
        TimeoutError,
        ServiceUnavailableError,
        RateLimitError,
        ExternalServiceError
    ]
)

DATABASE_RETRY_CONFIG = RetryConfig(
    max_attempts=5,
    base_delay=0.5,
    max_delay=5.0,
    backoff_multiplier=1.5,
    retryable_exceptions=[
        ConnectionError,
        TimeoutError,
        # Add database-specific exceptions
    ]
)