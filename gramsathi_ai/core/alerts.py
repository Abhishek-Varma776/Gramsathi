"""Alerting system for GramSathi AI."""

import asyncio
import json
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from enum import Enum

from .config import get_config
from .logging import get_logger

logger = get_logger("alerts")


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertChannel(str, Enum):
    """Alert delivery channels."""
    LOG = "log"
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    SMS = "sms"


class Alert:
    """Alert message."""
    
    def __init__(self, title: str, message: str, severity: AlertSeverity,
                 component: str, metadata: Optional[Dict[str, Any]] = None):
        """
        Initialize alert.
        
        Args:
            title: Alert title
            message: Alert message
            severity: Alert severity
            component: Component that triggered the alert
            metadata: Additional alert metadata
        """
        self.id = f"{component}_{datetime.utcnow().timestamp()}"
        self.title = title
        self.message = message
        self.severity = severity
        self.component = component
        self.metadata = metadata or {}
        self.timestamp = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert alert to dictionary."""
        return {
            'id': self.id,
            'title': self.title,
            'message': self.message,
            'severity': self.severity,
            'component': self.component,
            'metadata': self.metadata,
            'timestamp': self.timestamp.isoformat()
        }
    
    def to_json(self) -> str:
        """Convert alert to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False)


class AlertRule:
    """Alert rule definition."""
    
    def __init__(self, name: str, condition: Callable[[Dict[str, Any]], bool],
                 severity: AlertSeverity, message_template: str,
                 cooldown: int = 300):
        """
        Initialize alert rule.
        
        Args:
            name: Rule name
            condition: Function that evaluates if alert should trigger
            severity: Alert severity
            message_template: Message template (can use {key} placeholders)
            cooldown: Cooldown period in seconds before re-alerting
        """
        self.name = name
        self.condition = condition
        self.severity = severity
        self.message_template = message_template
        self.cooldown = cooldown
        self.last_triggered: Optional[datetime] = None
    
    def should_trigger(self, data: Dict[str, Any]) -> bool:
        """Check if rule should trigger."""
        # Check cooldown
        if self.last_triggered:
            time_since_last = datetime.utcnow() - self.last_triggered
            if time_since_last.total_seconds() < self.cooldown:
                return False
        
        # Evaluate condition
        try:
            return self.condition(data)
        except Exception as e:
            logger.error(f"Error evaluating alert rule '{self.name}': {str(e)}")
            return False
    
    def create_alert(self, component: str, data: Dict[str, Any]) -> Alert:
        """Create alert from rule."""
        message = self.message_template.format(**data)
        self.last_triggered = datetime.utcnow()
        
        return Alert(
            title=self.name,
            message=message,
            severity=self.severity,
            component=component,
            metadata=data
        )


class AlertManager:
    """Alert management system."""
    
    def __init__(self):
        """Initialize alert manager."""
        self.config = get_config()
        self.rules: Dict[str, AlertRule] = {}
        self.channels: Dict[AlertChannel, Callable] = {}
        self.alert_history: List[Alert] = []
        self.max_history = 1000
        
        # Register default log channel
        self.register_channel(AlertChannel.LOG, self._log_alert)
        
        # Initialize default rules
        self._register_default_rules()
    
    def register_rule(self, rule: AlertRule):
        """Register an alert rule."""
        self.rules[rule.name] = rule
        logger.info(f"Registered alert rule: {rule.name}")
    
    def register_channel(self, channel: AlertChannel, handler: Callable):
        """Register an alert channel handler."""
        self.channels[channel] = handler
        logger.info(f"Registered alert channel: {channel}")
    
    async def evaluate_rules(self, component: str, data: Dict[str, Any]):
        """Evaluate all rules against data."""
        for rule in self.rules.values():
            if rule.should_trigger(data):
                alert = rule.create_alert(component, data)
                await self.send_alert(alert)
    
    async def send_alert(self, alert: Alert, 
                        channels: Optional[List[AlertChannel]] = None):
        """
        Send alert through specified channels.
        
        Args:
            alert: Alert to send
            channels: List of channels (uses all if None)
        """
        if channels is None:
            channels = list(self.channels.keys())
        
        # Add to history
        self.alert_history.append(alert)
        if len(self.alert_history) > self.max_history:
            self.alert_history.pop(0)
        
        # Send through channels
        for channel in channels:
            if channel in self.channels:
                try:
                    handler = self.channels[channel]
                    if asyncio.iscoroutinefunction(handler):
                        await handler(alert)
                    else:
                        handler(alert)
                except Exception as e:
                    logger.error(f"Failed to send alert via {channel}: {str(e)}")
    
    async def send_custom_alert(self, title: str, message: str, 
                               severity: AlertSeverity, component: str,
                               metadata: Optional[Dict[str, Any]] = None,
                               channels: Optional[List[AlertChannel]] = None):
        """Send a custom alert."""
        alert = Alert(title, message, severity, component, metadata)
        await self.send_alert(alert, channels)
    
    def get_alert_history(self, limit: int = 100, 
                         severity: Optional[AlertSeverity] = None,
                         component: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get alert history with optional filters."""
        filtered = self.alert_history
        
        if severity:
            filtered = [a for a in filtered if a.severity == severity]
        
        if component:
            filtered = [a for a in filtered if a.component == component]
        
        # Return most recent first
        filtered = sorted(filtered, key=lambda a: a.timestamp, reverse=True)
        
        return [a.to_dict() for a in filtered[:limit]]
    
    def _log_alert(self, alert: Alert):
        """Log alert to application logs."""
        log_level = {
            AlertSeverity.INFO: logger.info,
            AlertSeverity.WARNING: logger.warning,
            AlertSeverity.ERROR: logger.error,
            AlertSeverity.CRITICAL: logger.critical
        }.get(alert.severity, logger.info)
        
        log_level(
            f"ALERT: {alert.title} - {alert.message}",
            extra={
                'alert_id': alert.id,
                'component': alert.component,
                'severity': alert.severity,
                **alert.metadata
            }
        )
    
    def _register_default_rules(self):
        """Register default alert rules."""
        # High error rate
        self.register_rule(AlertRule(
            name="High Error Rate",
            condition=lambda d: d.get('error_rate', 0) > 0.05,
            severity=AlertSeverity.CRITICAL,
            message_template="Error rate is {error_rate:.2%} (threshold: 5%)",
            cooldown=300
        ))
        
        # High latency
        self.register_rule(AlertRule(
            name="High Latency",
            condition=lambda d: d.get('latency_p95', 0) > 5.0,
            severity=AlertSeverity.WARNING,
            message_template="95th percentile latency is {latency_p95:.2f}s (threshold: 5s)",
            cooldown=300
        ))
        
        # Service unavailable
        self.register_rule(AlertRule(
            name="Service Unavailable",
            condition=lambda d: d.get('status') == 'unhealthy',
            severity=AlertSeverity.CRITICAL,
            message_template="Service is unhealthy: {message}",
            cooldown=180
        ))
        
        # High memory usage
        self.register_rule(AlertRule(
            name="High Memory Usage",
            condition=lambda d: d.get('memory_mb', 0) > 1024,
            severity=AlertSeverity.WARNING,
            message_template="Memory usage is {memory_mb}MB (threshold: 1024MB)",
            cooldown=600
        ))
        
        # Database connection failure
        self.register_rule(AlertRule(
            name="Database Connection Failure",
            condition=lambda d: d.get('database_error', False),
            severity=AlertSeverity.CRITICAL,
            message_template="Database connection failed: {error_message}",
            cooldown=120
        ))
        
        # Speech API failure
        self.register_rule(AlertRule(
            name="Speech API Failure",
            condition=lambda d: d.get('speech_api_error_rate', 0) > 0.1,
            severity=AlertSeverity.WARNING,
            message_template="Speech API error rate is {speech_api_error_rate:.2%} (threshold: 10%)",
            cooldown=300
        ))
        
        # AI API failure
        self.register_rule(AlertRule(
            name="AI API Failure",
            condition=lambda d: d.get('ai_api_error_rate', 0) > 0.1,
            severity=AlertSeverity.WARNING,
            message_template="AI API error rate is {ai_api_error_rate:.2%} (threshold: 10%)",
            cooldown=300
        ))
        
        # Cache miss rate too high
        self.register_rule(AlertRule(
            name="High Cache Miss Rate",
            condition=lambda d: d.get('cache_miss_rate', 0) > 0.8,
            severity=AlertSeverity.INFO,
            message_template="Cache miss rate is {cache_miss_rate:.2%} (threshold: 80%)",
            cooldown=600
        ))


# Global alert manager instance
_alert_manager: Optional[AlertManager] = None


def get_alert_manager() -> AlertManager:
    """Get global alert manager instance."""
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager


# Convenience functions
async def send_alert(title: str, message: str, severity: AlertSeverity, 
                    component: str, metadata: Optional[Dict[str, Any]] = None):
    """Send an alert."""
    manager = get_alert_manager()
    await manager.send_custom_alert(title, message, severity, component, metadata)


async def send_critical_alert(title: str, message: str, component: str,
                              metadata: Optional[Dict[str, Any]] = None):
    """Send a critical alert."""
    await send_alert(title, message, AlertSeverity.CRITICAL, component, metadata)


async def send_error_alert(title: str, message: str, component: str,
                          metadata: Optional[Dict[str, Any]] = None):
    """Send an error alert."""
    await send_alert(title, message, AlertSeverity.ERROR, component, metadata)


async def send_warning_alert(title: str, message: str, component: str,
                            metadata: Optional[Dict[str, Any]] = None):
    """Send a warning alert."""
    await send_alert(title, message, AlertSeverity.WARNING, component, metadata)
