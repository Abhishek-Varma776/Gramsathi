"""Health monitoring and checks for GramSathi AI."""

import asyncio
import time
from typing import Dict, Any, Optional, Callable, List
from datetime import datetime, timedelta
from enum import Enum

from .config import get_config
from .logging import get_logger

logger = get_logger("health")


class HealthStatus(str, Enum):
    """Health check status values."""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


class HealthCheck:
    """Individual health check."""
    
    def __init__(self, name: str, check_func: Callable, 
                 timeout: float = 5.0, critical: bool = True):
        """
        Initialize health check.
        
        Args:
            name: Check name
            check_func: Async function that returns bool or dict
            timeout: Check timeout in seconds
            critical: Whether this check is critical for overall health
        """
        self.name = name
        self.check_func = check_func
        self.timeout = timeout
        self.critical = critical
        self.last_result: Optional[Dict[str, Any]] = None
        self.last_check_time: Optional[datetime] = None
    
    async def run(self) -> Dict[str, Any]:
        """Run the health check."""
        start_time = time.time()
        
        try:
            # Run check with timeout
            result = await asyncio.wait_for(
                self.check_func(),
                timeout=self.timeout
            )
            
            duration = time.time() - start_time
            
            # Determine status
            if isinstance(result, bool):
                status = HealthStatus.HEALTHY if result else HealthStatus.UNHEALTHY
                details = {}
            elif isinstance(result, dict):
                status = result.get('status', HealthStatus.HEALTHY)
                details = {k: v for k, v in result.items() if k != 'status'}
            else:
                status = HealthStatus.UNKNOWN
                details = {'result': str(result)}
            
            check_result = {
                'status': status,
                'duration': round(duration, 3),
                'timestamp': datetime.utcnow().isoformat(),
                'critical': self.critical,
                **details
            }
            
            self.last_result = check_result
            self.last_check_time = datetime.utcnow()
            
            return check_result
            
        except asyncio.TimeoutError:
            duration = time.time() - start_time
            logger.warning(f"Health check '{self.name}' timed out after {duration:.2f}s")
            
            check_result = {
                'status': HealthStatus.UNHEALTHY,
                'duration': round(duration, 3),
                'timestamp': datetime.utcnow().isoformat(),
                'critical': self.critical,
                'error': 'Check timed out',
                'timeout': self.timeout
            }
            
            self.last_result = check_result
            self.last_check_time = datetime.utcnow()
            
            return check_result
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Health check '{self.name}' failed: {str(e)}", exc_info=True)
            
            check_result = {
                'status': HealthStatus.UNHEALTHY,
                'duration': round(duration, 3),
                'timestamp': datetime.utcnow().isoformat(),
                'critical': self.critical,
                'error': str(e),
                'error_type': type(e).__name__
            }
            
            self.last_result = check_result
            self.last_check_time = datetime.utcnow()
            
            return check_result


class HealthMonitor:
    """Health monitoring system."""
    
    def __init__(self):
        """Initialize health monitor."""
        self.config = get_config()
        self.checks: Dict[str, HealthCheck] = {}
        self.startup_time = datetime.utcnow()
        self._monitoring_task: Optional[asyncio.Task] = None
        self._alert_callbacks: List[Callable] = []
    
    def register_check(self, name: str, check_func: Callable, 
                      timeout: Optional[float] = None, critical: bool = True):
        """
        Register a health check.
        
        Args:
            name: Unique check name
            check_func: Async function that performs the check
            timeout: Check timeout (uses config default if None)
            critical: Whether this check is critical
        """
        if timeout is None:
            timeout = self.config.monitoring.health_check_timeout
        
        self.checks[name] = HealthCheck(name, check_func, timeout, critical)
        logger.info(f"Registered health check: {name} (critical={critical})")
    
    def register_alert_callback(self, callback: Callable):
        """Register callback for health alerts."""
        self._alert_callbacks.append(callback)
    
    async def run_check(self, name: str) -> Dict[str, Any]:
        """Run a specific health check."""
        if name not in self.checks:
            return {
                'status': HealthStatus.UNKNOWN,
                'error': f"Check '{name}' not found"
            }
        
        return await self.checks[name].run()
    
    async def run_all_checks(self) -> Dict[str, Any]:
        """Run all health checks."""
        if not self.checks:
            return {
                'status': HealthStatus.UNKNOWN,
                'message': 'No health checks registered',
                'timestamp': datetime.utcnow().isoformat()
            }
        
        # Run all checks concurrently
        check_tasks = {
            name: check.run()
            for name, check in self.checks.items()
        }
        
        results = {}
        for name, task in check_tasks.items():
            try:
                results[name] = await task
            except Exception as e:
                logger.error(f"Failed to run health check '{name}': {str(e)}")
                results[name] = {
                    'status': HealthStatus.UNHEALTHY,
                    'error': str(e)
                }
        
        # Determine overall status
        overall_status = self._calculate_overall_status(results)
        
        # Calculate uptime
        uptime = datetime.utcnow() - self.startup_time
        
        health_report = {
            'status': overall_status,
            'timestamp': datetime.utcnow().isoformat(),
            'uptime_seconds': int(uptime.total_seconds()),
            'checks': results,
            'summary': self._generate_summary(results)
        }
        
        # Trigger alerts if needed
        if overall_status in [HealthStatus.UNHEALTHY, HealthStatus.DEGRADED]:
            await self._trigger_alerts(health_report)
        
        return health_report
    
    def _calculate_overall_status(self, results: Dict[str, Dict[str, Any]]) -> HealthStatus:
        """Calculate overall health status from check results."""
        if not results:
            return HealthStatus.UNKNOWN
        
        critical_checks = {
            name: result for name, result in results.items()
            if result.get('critical', True)
        }
        
        non_critical_checks = {
            name: result for name, result in results.items()
            if not result.get('critical', True)
        }
        
        # If any critical check is unhealthy, overall is unhealthy
        critical_unhealthy = any(
            result['status'] == HealthStatus.UNHEALTHY
            for result in critical_checks.values()
        )
        
        if critical_unhealthy:
            return HealthStatus.UNHEALTHY
        
        # If any non-critical check is unhealthy, overall is degraded
        non_critical_unhealthy = any(
            result['status'] == HealthStatus.UNHEALTHY
            for result in non_critical_checks.values()
        )
        
        if non_critical_unhealthy:
            return HealthStatus.DEGRADED
        
        # All checks passed
        return HealthStatus.HEALTHY
    
    def _generate_summary(self, results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Generate summary statistics from check results."""
        total = len(results)
        healthy = sum(1 for r in results.values() if r['status'] == HealthStatus.HEALTHY)
        unhealthy = sum(1 for r in results.values() if r['status'] == HealthStatus.UNHEALTHY)
        degraded = sum(1 for r in results.values() if r['status'] == HealthStatus.DEGRADED)
        
        return {
            'total_checks': total,
            'healthy': healthy,
            'unhealthy': unhealthy,
            'degraded': degraded,
            'health_percentage': round((healthy / total * 100) if total > 0 else 0, 2)
        }
    
    async def _trigger_alerts(self, health_report: Dict[str, Any]):
        """Trigger registered alert callbacks."""
        for callback in self._alert_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(health_report)
                else:
                    callback(health_report)
            except Exception as e:
                logger.error(f"Alert callback failed: {str(e)}", exc_info=True)
    
    async def start_monitoring(self, interval: Optional[int] = None):
        """Start continuous health monitoring."""
        if self._monitoring_task and not self._monitoring_task.done():
            logger.warning("Health monitoring already running")
            return
        
        if interval is None:
            interval = self.config.monitoring.health_check_interval
        
        logger.info(f"Starting health monitoring (interval={interval}s)")
        self._monitoring_task = asyncio.create_task(self._monitoring_loop(interval))
    
    async def stop_monitoring(self):
        """Stop continuous health monitoring."""
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
            logger.info("Health monitoring stopped")
    
    async def _monitoring_loop(self, interval: int):
        """Continuous monitoring loop."""
        while True:
            try:
                health_report = await self.run_all_checks()
                
                # Log health status
                status = health_report['status']
                # Avoid passing top-level keys that may collide with LogRecord
                extra_payload = {"health_report": health_report}

                if status == HealthStatus.HEALTHY:
                    logger.debug("Health check: All systems healthy", extra=extra_payload)
                elif status == HealthStatus.DEGRADED:
                    logger.warning("Health check: System degraded", extra=extra_payload)
                else:
                    logger.error("Health check: System unhealthy", extra=extra_payload)
                
                await asyncio.sleep(interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in health monitoring loop: {str(e)}", exc_info=True)
                await asyncio.sleep(interval)
    
    def get_check_history(self, name: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get history of a specific check (if available)."""
        if name not in self.checks:
            return []
        
        check = self.checks[name]
        if check.last_result:
            return [check.last_result]
        return []


# Global health monitor instance
_health_monitor: Optional[HealthMonitor] = None


def get_health_monitor() -> HealthMonitor:
    """Get global health monitor instance."""
    global _health_monitor
    if _health_monitor is None:
        _health_monitor = HealthMonitor()
    return _health_monitor


# Common health check functions
async def check_database_connection(db_client) -> Dict[str, Any]:
    """Check database connectivity."""
    try:
        # Ping database
        await db_client.admin.command('ping')
        return {
            'status': HealthStatus.HEALTHY,
            'message': 'Database connection OK'
        }
    except Exception as e:
        return {
            'status': HealthStatus.UNHEALTHY,
            'message': f'Database connection failed: {str(e)}'
        }


async def check_redis_connection(redis_client) -> Dict[str, Any]:
    """Check Redis connectivity."""
    try:
        await redis_client.ping()
        return {
            'status': HealthStatus.HEALTHY,
            'message': 'Redis connection OK'
        }
    except Exception as e:
        return {
            'status': HealthStatus.UNHEALTHY,
            'message': f'Redis connection failed: {str(e)}'
        }


async def check_elasticsearch_connection(es_client) -> Dict[str, Any]:
    """Check Elasticsearch connectivity."""
    try:
        health = await es_client.cluster.health()
        status = health.get('status', 'unknown')
        
        if status == 'green':
            return {
                'status': HealthStatus.HEALTHY,
                'message': 'Elasticsearch cluster healthy',
                'cluster_status': status
            }
        elif status == 'yellow':
            return {
                'status': HealthStatus.DEGRADED,
                'message': 'Elasticsearch cluster degraded',
                'cluster_status': status
            }
        else:
            return {
                'status': HealthStatus.UNHEALTHY,
                'message': 'Elasticsearch cluster unhealthy',
                'cluster_status': status
            }
    except Exception as e:
        return {
            'status': HealthStatus.UNHEALTHY,
            'message': f'Elasticsearch connection failed: {str(e)}'
        }


async def check_external_api(api_name: str, check_func: Callable) -> Dict[str, Any]:
    """Generic external API health check."""
    try:
        result = await check_func()
        return {
            'status': HealthStatus.HEALTHY if result else HealthStatus.UNHEALTHY,
            'message': f'{api_name} API {"available" if result else "unavailable"}'
        }
    except Exception as e:
        return {
            'status': HealthStatus.UNHEALTHY,
            'message': f'{api_name} API check failed: {str(e)}'
        }
