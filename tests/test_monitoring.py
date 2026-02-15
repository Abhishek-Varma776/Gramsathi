"""Tests for monitoring, metrics, health checks, and alerting."""

import pytest
import asyncio
from datetime import datetime

from gramsathi_ai.core.metrics import PrometheusMetrics, get_metrics
from gramsathi_ai.core.health import (
    HealthMonitor, HealthCheck, HealthStatus,
    check_database_connection, check_redis_connection
)
from gramsathi_ai.core.alerts import (
    AlertManager, Alert, AlertRule, AlertSeverity, AlertChannel
)


class TestPrometheusMetrics:
    """Test Prometheus metrics collection."""
    
    def test_metrics_initialization(self):
        """Test metrics are initialized correctly."""
        metrics = PrometheusMetrics()
        assert metrics is not None
        
        # Check if metrics are enabled
        if metrics.enabled:
            assert metrics.http_requests_total is not None
            assert metrics.speech_processing_duration_seconds is not None
            assert metrics.ai_api_requests_total is not None
    
    def test_record_http_request(self):
        """Test recording HTTP request metrics."""
        metrics = PrometheusMetrics()
        
        if metrics.enabled:
            metrics.record_http_request(
                method="GET",
                endpoint="/api/v1/health",
                status=200,
                duration=0.123
            )
            
            # Verify metric was recorded (no exception)
            assert True
    
    def test_record_speech_processing(self):
        """Test recording speech processing metrics."""
        metrics = PrometheusMetrics()
        
        if metrics.enabled:
            metrics.record_speech_processing(
                operation="transcribe",
                language="hi",
                duration=1.5,
                audio_duration=3.0,
                success=True
            )
            
            assert True
    
    def test_record_ai_request(self):
        """Test recording AI request metrics."""
        metrics = PrometheusMetrics()
        
        if metrics.enabled:
            metrics.record_ai_request(
                model="gpt-4",
                operation="generate_response",
                duration=2.3,
                tokens_used=150,
                success=True
            )
            
            assert True
    
    def test_record_language_detection(self):
        """Test recording language detection metrics."""
        metrics = PrometheusMetrics()
        
        if metrics.enabled:
            metrics.record_language_detection(
                detected_language="hi",
                confidence=0.95
            )
            
            assert True
    
    def test_record_intent_classification(self):
        """Test recording intent classification metrics."""
        metrics = PrometheusMetrics()
        
        if metrics.enabled:
            metrics.record_intent_classification(
                intent="scheme",
                language="hi",
                confidence=0.88
            )
            
            assert True
    
    def test_record_knowledge_base_query(self):
        """Test recording knowledge base query metrics."""
        metrics = PrometheusMetrics()
        
        if metrics.enabled:
            metrics.record_knowledge_base_query(
                intent="scheme",
                language="hi",
                duration=0.5,
                results_count=5
            )
            
            assert True
    
    def test_record_cache_operation(self):
        """Test recording cache operation metrics."""
        metrics = PrometheusMetrics()
        
        if metrics.enabled:
            metrics.record_cache_operation(operation="get", hit=True)
            metrics.record_cache_operation(operation="get", hit=False)
            metrics.record_cache_operation(operation="set")
            
            assert True
    
    def test_record_system_error(self):
        """Test recording system error metrics."""
        metrics = PrometheusMetrics()
        
        if metrics.enabled:
            metrics.record_system_error(
                component="speech_processing",
                error_type="TimeoutError"
            )
            
            assert True
    
    def test_generate_metrics(self):
        """Test generating Prometheus metrics output."""
        metrics = PrometheusMetrics()
        
        if metrics.enabled:
            output = metrics.generate_metrics()
            assert isinstance(output, bytes)
            
            # Should contain some metric names
            output_str = output.decode('utf-8')
            assert 'gramsathi_ai_app_info' in output_str or len(output_str) > 0


class TestHealthMonitor:
    """Test health monitoring system."""
    
    @pytest.fixture
    def health_monitor(self):
        """Create health monitor instance."""
        return HealthMonitor()
    
    def test_health_monitor_initialization(self, health_monitor):
        """Test health monitor is initialized correctly."""
        assert health_monitor is not None
        assert health_monitor.checks == {}
        assert health_monitor.startup_time is not None
    
    def test_register_check(self, health_monitor):
        """Test registering a health check."""
        async def dummy_check():
            return True
        
        health_monitor.register_check(
            "test_check",
            dummy_check,
            timeout=5.0,
            critical=True
        )
        
        assert "test_check" in health_monitor.checks
        assert health_monitor.checks["test_check"].critical is True
    
    @pytest.mark.asyncio
    async def test_run_check_success(self, health_monitor):
        """Test running a successful health check."""
        async def healthy_check():
            return True
        
        health_monitor.register_check("healthy", healthy_check)
        result = await health_monitor.run_check("healthy")
        
        assert result['status'] == HealthStatus.HEALTHY
        assert 'duration' in result
        assert 'timestamp' in result
    
    @pytest.mark.asyncio
    async def test_run_check_failure(self, health_monitor):
        """Test running a failing health check."""
        async def unhealthy_check():
            return False
        
        health_monitor.register_check("unhealthy", unhealthy_check)
        result = await health_monitor.run_check("unhealthy")
        
        assert result['status'] == HealthStatus.UNHEALTHY
    
    @pytest.mark.asyncio
    async def test_run_check_exception(self, health_monitor):
        """Test health check that raises exception."""
        async def error_check():
            raise ValueError("Test error")
        
        health_monitor.register_check("error", error_check)
        result = await health_monitor.run_check("error")
        
        assert result['status'] == HealthStatus.UNHEALTHY
        assert 'error' in result
        assert result['error'] == "Test error"
    
    @pytest.mark.asyncio
    async def test_run_check_timeout(self, health_monitor):
        """Test health check timeout."""
        async def slow_check():
            await asyncio.sleep(10)
            return True
        
        health_monitor.register_check("slow", slow_check, timeout=0.1)
        result = await health_monitor.run_check("slow")
        
        assert result['status'] == HealthStatus.UNHEALTHY
        assert 'timeout' in result or 'error' in result
    
    @pytest.mark.asyncio
    async def test_run_all_checks(self, health_monitor):
        """Test running all health checks."""
        async def check1():
            return True
        
        async def check2():
            return True
        
        health_monitor.register_check("check1", check1)
        health_monitor.register_check("check2", check2)
        
        report = await health_monitor.run_all_checks()
        
        assert 'status' in report
        assert 'timestamp' in report
        assert 'checks' in report
        assert 'summary' in report
        assert len(report['checks']) == 2
    
    @pytest.mark.asyncio
    async def test_overall_status_healthy(self, health_monitor):
        """Test overall status when all checks pass."""
        async def check1():
            return True
        
        async def check2():
            return True
        
        health_monitor.register_check("check1", check1, critical=True)
        health_monitor.register_check("check2", check2, critical=True)
        
        report = await health_monitor.run_all_checks()
        assert report['status'] == HealthStatus.HEALTHY
    
    @pytest.mark.asyncio
    async def test_overall_status_unhealthy(self, health_monitor):
        """Test overall status when critical check fails."""
        async def check1():
            return False
        
        async def check2():
            return True
        
        health_monitor.register_check("check1", check1, critical=True)
        health_monitor.register_check("check2", check2, critical=True)
        
        report = await health_monitor.run_all_checks()
        assert report['status'] == HealthStatus.UNHEALTHY
    
    @pytest.mark.asyncio
    async def test_overall_status_degraded(self, health_monitor):
        """Test overall status when non-critical check fails."""
        async def check1():
            return True
        
        async def check2():
            return False
        
        health_monitor.register_check("check1", check1, critical=True)
        health_monitor.register_check("check2", check2, critical=False)
        
        report = await health_monitor.run_all_checks()
        assert report['status'] == HealthStatus.DEGRADED


class TestAlertSystem:
    """Test alerting system."""
    
    @pytest.fixture
    def alert_manager(self):
        """Create alert manager instance."""
        return AlertManager()
    
    def test_alert_creation(self):
        """Test creating an alert."""
        alert = Alert(
            title="Test Alert",
            message="This is a test",
            severity=AlertSeverity.INFO,
            component="test"
        )
        
        assert alert.title == "Test Alert"
        assert alert.message == "This is a test"
        assert alert.severity == AlertSeverity.INFO
        assert alert.component == "test"
        assert alert.timestamp is not None
    
    def test_alert_to_dict(self):
        """Test converting alert to dictionary."""
        alert = Alert(
            title="Test",
            message="Message",
            severity=AlertSeverity.WARNING,
            component="test",
            metadata={"key": "value"}
        )
        
        alert_dict = alert.to_dict()
        assert alert_dict['title'] == "Test"
        assert alert_dict['message'] == "Message"
        assert alert_dict['severity'] == AlertSeverity.WARNING
        assert alert_dict['metadata']['key'] == "value"
    
    def test_alert_rule_creation(self):
        """Test creating an alert rule."""
        rule = AlertRule(
            name="High Error Rate",
            condition=lambda d: d.get('error_rate', 0) > 0.05,
            severity=AlertSeverity.CRITICAL,
            message_template="Error rate is {error_rate}",
            cooldown=300
        )
        
        assert rule.name == "High Error Rate"
        assert rule.severity == AlertSeverity.CRITICAL
        assert rule.cooldown == 300
    
    def test_alert_rule_should_trigger(self):
        """Test alert rule triggering logic."""
        rule = AlertRule(
            name="Test Rule",
            condition=lambda d: d.get('value', 0) > 10,
            severity=AlertSeverity.WARNING,
            message_template="Value is {value}",
            cooldown=0.5  # Shorter cooldown for testing
        )
        
        # Should trigger (first time)
        assert rule.should_trigger({'value': 15}) is True
        
        # Create alert to set last_triggered
        alert = rule.create_alert("test", {'value': 15})
        assert alert is not None
        
        # Should not trigger immediately (cooldown)
        assert rule.should_trigger({'value': 20}) is False
        
        # Wait for cooldown
        import time
        time.sleep(0.6)
        
        # Should trigger again after cooldown
        assert rule.should_trigger({'value': 25}) is True
    
    def test_alert_manager_initialization(self, alert_manager):
        """Test alert manager initialization."""
        assert alert_manager is not None
        assert len(alert_manager.rules) > 0  # Default rules registered
        assert AlertChannel.LOG in alert_manager.channels
    
    def test_register_rule(self, alert_manager):
        """Test registering an alert rule."""
        rule = AlertRule(
            name="Custom Rule",
            condition=lambda d: d.get('test', False),
            severity=AlertSeverity.INFO,
            message_template="Test message"
        )
        
        alert_manager.register_rule(rule)
        assert "Custom Rule" in alert_manager.rules
    
    @pytest.mark.asyncio
    async def test_send_alert(self, alert_manager):
        """Test sending an alert."""
        alert = Alert(
            title="Test Alert",
            message="Test message",
            severity=AlertSeverity.INFO,
            component="test"
        )
        
        await alert_manager.send_alert(alert)
        
        # Check alert was added to history
        history = alert_manager.get_alert_history(limit=1)
        assert len(history) > 0
        assert history[0]['title'] == "Test Alert"
    
    @pytest.mark.asyncio
    async def test_send_custom_alert(self, alert_manager):
        """Test sending a custom alert."""
        await alert_manager.send_custom_alert(
            title="Custom Alert",
            message="Custom message",
            severity=AlertSeverity.WARNING,
            component="test",
            metadata={"key": "value"}
        )
        
        history = alert_manager.get_alert_history(limit=1)
        assert len(history) > 0
        assert history[0]['title'] == "Custom Alert"
        assert history[0]['metadata']['key'] == "value"
    
    def test_get_alert_history(self, alert_manager):
        """Test retrieving alert history."""
        # Clear history first
        alert_manager.alert_history = []
        
        # Add some alerts
        alert1 = Alert("Alert 1", "Message 1", AlertSeverity.INFO, "test")
        alert2 = Alert("Alert 2", "Message 2", AlertSeverity.ERROR, "test")
        alert3 = Alert("Alert 3", "Message 3", AlertSeverity.CRITICAL, "other")
        
        alert_manager.alert_history = [alert1, alert2, alert3]
        
        # Get all
        history = alert_manager.get_alert_history(limit=10)
        assert len(history) == 3
        
        # Filter by severity
        history = alert_manager.get_alert_history(severity=AlertSeverity.ERROR)
        assert len(history) == 1
        assert history[0]['title'] == "Alert 2"
        
        # Filter by component
        history = alert_manager.get_alert_history(component="other")
        assert len(history) == 1
        assert history[0]['title'] == "Alert 3"
    
    @pytest.mark.asyncio
    async def test_evaluate_rules(self, alert_manager):
        """Test evaluating alert rules."""
        # Register a test rule
        rule = AlertRule(
            name="Test Evaluation",
            condition=lambda d: d.get('trigger', False),
            severity=AlertSeverity.WARNING,
            message_template="Triggered with value {trigger}",
            cooldown=1
        )
        alert_manager.register_rule(rule)
        
        # Evaluate with triggering data
        await alert_manager.evaluate_rules("test", {'trigger': True})
        
        # Check alert was created
        history = alert_manager.get_alert_history(limit=1)
        assert len(history) > 0
        assert "Test Evaluation" in history[0]['title']


class TestHealthCheckFunctions:
    """Test health check utility functions."""
    
    @pytest.mark.asyncio
    async def test_check_database_connection_mock(self):
        """Test database connection check with mock."""
        class MockDBClient:
            class Admin:
                async def command(self, cmd):
                    if cmd == 'ping':
                        return {'ok': 1}
            
            admin = Admin()
        
        result = await check_database_connection(MockDBClient())
        assert result['status'] == HealthStatus.HEALTHY
    
    @pytest.mark.asyncio
    async def test_check_redis_connection_mock(self):
        """Test Redis connection check with mock."""
        class MockRedisClient:
            async def ping(self):
                return True
        
        result = await check_redis_connection(MockRedisClient())
        assert result['status'] == HealthStatus.HEALTHY


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
