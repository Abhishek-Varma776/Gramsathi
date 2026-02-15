"""Monitoring API endpoints for GramSathi AI."""

from fastapi import APIRouter, Response, HTTPException
from typing import Dict, Any, Optional

from gramsathi_ai.core.metrics import get_metrics
from gramsathi_ai.core.health import get_health_monitor, HealthStatus
from gramsathi_ai.core.alerts import get_alert_manager, AlertSeverity
from gramsathi_ai.core.logging import get_logger

logger = get_logger("api.monitoring")
router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/metrics")
async def get_prometheus_metrics():
    """
    Get Prometheus metrics.
    
    Returns metrics in Prometheus exposition format.
    """
    try:
        metrics = get_metrics()
        content = metrics.generate_metrics()
        content_type = metrics.get_content_type()
        
        return Response(content=content, media_type=content_type)
    except Exception as e:
        logger.error(f"Failed to generate metrics: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to generate metrics")


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Comprehensive health check endpoint.
    
    Returns:
        Health status of all system components
    """
    try:
        monitor = get_health_monitor()
        health_report = await monitor.run_all_checks()
        
        # Set HTTP status based on health
        status_code = 200
        if health_report['status'] == HealthStatus.UNHEALTHY:
            status_code = 503
        elif health_report['status'] == HealthStatus.DEGRADED:
            status_code = 200  # Still operational
        
        return health_report
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}", exc_info=True)
        return {
            'status': HealthStatus.UNHEALTHY,
            'error': str(e),
            'timestamp': None
        }


@router.get("/health/live")
async def liveness_probe() -> Dict[str, str]:
    """
    Kubernetes liveness probe endpoint.
    
    Returns simple OK if service is running.
    """
    return {"status": "ok"}


@router.get("/health/ready")
async def readiness_probe() -> Dict[str, Any]:
    """
    Kubernetes readiness probe endpoint.
    
    Returns OK only if service is ready to accept traffic.
    """
    try:
        monitor = get_health_monitor()
        health_report = await monitor.run_all_checks()
        
        # Only ready if healthy or degraded (not unhealthy)
        if health_report['status'] in [HealthStatus.HEALTHY, HealthStatus.DEGRADED]:
            return {
                "status": "ready",
                "health": health_report['status']
            }
        else:
            raise HTTPException(
                status_code=503,
                detail={
                    "status": "not_ready",
                    "health": health_report['status']
                }
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Readiness check failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=503, detail="Service not ready")


@router.get("/health/{check_name}")
async def specific_health_check(check_name: str) -> Dict[str, Any]:
    """
    Run a specific health check.
    
    Args:
        check_name: Name of the health check to run
    
    Returns:
        Result of the specific health check
    """
    try:
        monitor = get_health_monitor()
        result = await monitor.run_check(check_name)
        
        if result.get('status') == HealthStatus.UNKNOWN:
            raise HTTPException(status_code=404, detail=f"Health check '{check_name}' not found")
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to run health check '{check_name}': {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Health check failed")


@router.get("/alerts")
async def get_alerts(
    limit: int = 100,
    severity: Optional[AlertSeverity] = None,
    component: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get alert history.
    
    Args:
        limit: Maximum number of alerts to return
        severity: Filter by severity
        component: Filter by component
    
    Returns:
        List of alerts
    """
    try:
        manager = get_alert_manager()
        alerts = manager.get_alert_history(
            limit=min(limit, 1000),  # Cap at 1000
            severity=severity,
            component=component
        )
        
        return {
            "total": len(alerts),
            "alerts": alerts
        }
    except Exception as e:
        logger.error(f"Failed to get alerts: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve alerts")


@router.get("/stats")
async def get_system_stats() -> Dict[str, Any]:
    """
    Get system statistics and metrics summary.
    
    Returns:
        System statistics
    """
    try:
        monitor = get_health_monitor()
        alert_manager = get_alert_manager()
        
        # Get health summary
        health_report = await monitor.run_all_checks()
        
        # Get recent alerts by severity
        recent_alerts = alert_manager.get_alert_history(limit=100)
        alert_counts = {
            'critical': sum(1 for a in recent_alerts if a['severity'] == AlertSeverity.CRITICAL),
            'error': sum(1 for a in recent_alerts if a['severity'] == AlertSeverity.ERROR),
            'warning': sum(1 for a in recent_alerts if a['severity'] == AlertSeverity.WARNING),
            'info': sum(1 for a in recent_alerts if a['severity'] == AlertSeverity.INFO)
        }
        
        return {
            "health": {
                "status": health_report['status'],
                "uptime_seconds": health_report.get('uptime_seconds', 0),
                "checks": health_report.get('summary', {})
            },
            "alerts": {
                "recent_count": len(recent_alerts),
                "by_severity": alert_counts
            },
            "timestamp": health_report.get('timestamp')
        }
    except Exception as e:
        logger.error(f"Failed to get system stats: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve system stats")


@router.post("/test-alert")
async def test_alert(
    title: str = "Test Alert",
    message: str = "This is a test alert",
    severity: AlertSeverity = AlertSeverity.INFO
) -> Dict[str, str]:
    """
    Send a test alert (for testing alert system).
    
    Args:
        title: Alert title
        message: Alert message
        severity: Alert severity
    
    Returns:
        Confirmation message
    """
    try:
        manager = get_alert_manager()
        await manager.send_custom_alert(
            title=title,
            message=message,
            severity=severity,
            component="test"
        )
        
        return {
            "status": "success",
            "message": "Test alert sent"
        }
    except Exception as e:
        logger.error(f"Failed to send test alert: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to send test alert")
