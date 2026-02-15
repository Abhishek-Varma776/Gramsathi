"""Service registry for dependency injection and service discovery."""

from typing import Any, Dict, Optional, Type, TypeVar, get_type_hints
from functools import lru_cache
import inspect

from .interfaces import ServiceRegistry
from .logging import get_logger

T = TypeVar('T')
logger = get_logger("service_registry")


class SimpleServiceRegistry(ServiceRegistry):
    """Simple in-memory service registry implementation."""
    
    def __init__(self):
        self._services: Dict[str, Any] = {}
        self._metadata: Dict[str, Dict[str, Any]] = {}
        self._health_checks: Dict[str, callable] = {}
    
    def register_service(self, name: str, instance: Any, 
                        metadata: Optional[Dict[str, Any]] = None):
        """Register a service instance."""
        self._services[name] = instance
        self._metadata[name] = metadata or {}
        
        logger.info(f"Registered service: {name}", extra={
            "service_name": name,
            "service_type": type(instance).__name__,
            "metadata": metadata
        })
    
    def get_service(self, name: str) -> Optional[Any]:
        """Get service instance by name."""
        service = self._services.get(name)
        if service is None:
            logger.warning(f"Service not found: {name}", extra={"service_name": name})
        return service
    
    def get_service_typed(self, name: str, service_type: Type[T]) -> Optional[T]:
        """Get service instance with type checking."""
        service = self.get_service(name)
        if service is not None and isinstance(service, service_type):
            return service
        return None
    
    def list_services(self) -> Dict[str, Any]:
        """List all registered services."""
        return {
            name: {
                "instance": service,
                "type": type(service).__name__,
                "metadata": self._metadata.get(name, {})
            }
            for name, service in self._services.items()
        }
    
    def unregister_service(self, name: str) -> bool:
        """Unregister a service."""
        if name in self._services:
            del self._services[name]
            self._metadata.pop(name, None)
            self._health_checks.pop(name, None)
            logger.info(f"Unregistered service: {name}", extra={"service_name": name})
            return True
        return False
    
    def register_health_check(self, service_name: str, health_check_func: callable):
        """Register a health check function for a service."""
        self._health_checks[service_name] = health_check_func
    
    def health_check(self, service_name: str) -> bool:
        """Check if service is healthy."""
        if service_name not in self._services:
            return False
        
        health_check_func = self._health_checks.get(service_name)
        if health_check_func:
            try:
                return health_check_func()
            except Exception as e:
                logger.error(f"Health check failed for {service_name}: {e}", 
                           extra={"service_name": service_name, "error": str(e)})
                return False
        
        # Default health check - just verify service exists
        return True
    
    def get_healthy_services(self) -> Dict[str, Any]:
        """Get all healthy services."""
        healthy = {}
        for name, service in self._services.items():
            if self.health_check(name):
                healthy[name] = service
        return healthy


class DependencyInjector:
    """Simple dependency injection container."""
    
    def __init__(self, registry: ServiceRegistry):
        self.registry = registry
        self._singletons: Dict[Type, Any] = {}
    
    def inject(self, cls: Type[T]) -> T:
        """Create instance with dependency injection."""
        # Check if it's a singleton
        if cls in self._singletons:
            return self._singletons[cls]
        
        # Get constructor signature
        signature = inspect.signature(cls.__init__)
        type_hints = get_type_hints(cls.__init__)
        
        # Prepare constructor arguments
        kwargs = {}
        for param_name, param in signature.parameters.items():
            if param_name == 'self':
                continue
            
            # Try to resolve dependency from registry
            param_type = type_hints.get(param_name)
            if param_type:
                # Look for service by type name
                service_name = param_type.__name__.lower().replace('service', '')
                service = self.registry.get_service(service_name)
                if service:
                    kwargs[param_name] = service
                    continue
            
            # Check if parameter has default value
            if param.default is not inspect.Parameter.empty:
                continue
            
            raise ValueError(f"Cannot resolve dependency: {param_name} for {cls.__name__}")
        
        # Create instance
        instance = cls(**kwargs)
        
        # Store as singleton if marked
        if hasattr(cls, '_singleton') and cls._singleton:
            self._singletons[cls] = instance
        
        return instance


# Global service registry instance
_registry = SimpleServiceRegistry()


def get_registry() -> ServiceRegistry:
    """Get the global service registry."""
    return _registry


def register_service(name: str, instance: Any, metadata: Optional[Dict[str, Any]] = None):
    """Register a service in the global registry."""
    _registry.register_service(name, instance, metadata)


def get_service(name: str) -> Optional[Any]:
    """Get a service from the global registry."""
    return _registry.get_service(name)


def get_service_typed(name: str, service_type: Type[T]) -> Optional[T]:
    """Get a typed service from the global registry."""
    return _registry.get_service_typed(name, service_type)


# Decorators for service registration
def service(name: Optional[str] = None, singleton: bool = True):
    """Decorator to mark a class as a service."""
    def decorator(cls):
        cls._service_name = name or cls.__name__.lower()
        cls._singleton = singleton
        return cls
    return decorator


def auto_register(*service_classes):
    """Auto-register service classes."""
    injector = DependencyInjector(_registry)
    
    for cls in service_classes:
        service_name = getattr(cls, '_service_name', cls.__name__.lower())
        instance = injector.inject(cls)
        _registry.register_service(service_name, instance)


# Context manager for service lifecycle
class ServiceContext:
    """Context manager for service lifecycle management."""
    
    def __init__(self, registry: ServiceRegistry):
        self.registry = registry
        self._started_services = []
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        # Stop services in reverse order
        for service_name in reversed(self._started_services):
            service = self.registry.get_service(service_name)
            if hasattr(service, 'stop'):
                try:
                    service.stop()
                    logger.info(f"Stopped service: {service_name}")
                except Exception as e:
                    logger.error(f"Error stopping service {service_name}: {e}")
    
    def start_service(self, service_name: str):
        """Start a service if it has a start method."""
        service = self.registry.get_service(service_name)
        if service and hasattr(service, 'start'):
            try:
                service.start()
                self._started_services.append(service_name)
                logger.info(f"Started service: {service_name}")
            except Exception as e:
                logger.error(f"Error starting service {service_name}: {e}")
                raise