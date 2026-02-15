"""Tests for orchestration service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from gramsathi_ai.services.orchestration import (
    OrchestrationService,
    get_orchestration_service,
    CircuitBreaker,
    CircuitBreakerState,
    ComponentStatus
)
from gramsathi_ai.models.query import UserQuery, UserMetadata, AIResponse
from gramsathi_ai.models.base import LanguageCode, IntentType
from gramsathi_ai.core.exceptions import ServiceUnavailableError


class TestCircuitBreaker:
    """Test circuit breaker functionality."""
    
    def test_circuit_breaker_initial_state(self):
        """Test circuit breaker starts in closed state."""
        breaker = CircuitBreaker(failure_threshold=3, timeout=60)
        assert breaker.state == CircuitBreakerState.CLOSED
        assert breaker.can_attempt() is True
    
    def test_circuit_breaker_opens_after_failures(self):
        """Test circuit breaker opens after threshold failures."""
        breaker = CircuitBreaker(failure_threshold=3, timeout=60)
        
        # Record failures
        breaker.record_failure()
        assert breaker.state == CircuitBreakerState.CLOSED
        breaker.record_failure()
        assert breaker.state == CircuitBreakerState.CLOSED
        breaker.record_failure()
        assert breaker.state == CircuitBreakerState.OPEN
        assert breaker.can_attempt() is False
    
    def test_circuit_breaker_resets_on_success(self):
        """Test circuit breaker resets on successful call."""
        breaker = CircuitBreaker(failure_threshold=3, timeout=60)
        
        breaker.record_failure()
        breaker.record_failure()
        assert breaker.failure_count == 2
        
        breaker.record_success()
        assert breaker.failure_count == 0
        assert breaker.state == CircuitBreakerState.CLOSED


class TestOrchestrationService:
    """Test orchestration service."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create orchestration service instance."""
        return OrchestrationService()
    
    @pytest.fixture
    def mock_user_query(self):
        """Create mock user query."""
        return UserQuery(
            text_input="मुझे सरकारी योजनाओं के बारे में बताएं",
            language=LanguageCode.HINDI,
            session_id="test-session-123",
            metadata=UserMetadata()
        )
    
    def test_orchestrator_initialization(self, orchestrator):
        """Test orchestrator initializes correctly."""
        assert orchestrator is not None
        assert len(orchestrator.circuit_breakers) == 5
        assert len(orchestrator.component_status) == 5
        assert all(
            status == ComponentStatus.HEALTHY 
            for status in orchestrator.component_status.values()
        )
    
    def test_get_or_create_context(self, orchestrator):
        """Test conversation context creation."""
        session_id = "test-session-456"
        
        # First call creates context
        context1 = orchestrator.get_or_create_context(session_id)
        assert context1.session_id == session_id
        
        # Second call returns same context
        context2 = orchestrator.get_or_create_context(session_id)
        assert context1 is context2
    
    @pytest.mark.asyncio
    async def test_process_text_query_with_mocks(self, orchestrator, mock_user_query):
        """Test text query processing with mocked services."""
        # Mock all service components
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.95)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SCHEME, 0.85, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id=mock_user_query.id,
            response_text="यहाँ सरकारी योजनाओं की जानकारी है...",
            language=LanguageCode.HINDI,
            follow_up_questions=["क्या आप किसी विशेष योजना के बारे में जानना चाहते हैं?"],
            sources=[],
            confidence=0.9
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio_data")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=5.0)
        
        # Process query
        response = await orchestrator.process_text_query(mock_user_query)
        
        # Verify response
        assert response is not None
        assert response.language == LanguageCode.HINDI
        assert response.response_text == "यहाँ सरकारी योजनाओं की जानकारी है..."
        assert len(response.follow_up_questions) > 0
        assert response.processing_time is not None
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_prevents_calls(self, orchestrator):
        """Test circuit breaker prevents calls when open."""
        # Open the circuit breaker for language detection
        breaker = orchestrator.circuit_breakers['language']
        for _ in range(5):
            breaker.record_failure()
        
        assert breaker.state == CircuitBreakerState.OPEN
        
        # Attempt to execute with circuit breaker
        with pytest.raises(ServiceUnavailableError):
            await orchestrator._execute_with_circuit_breaker(
                'language',
                AsyncMock(),
                "test text"
            )
    
    @pytest.mark.asyncio
    async def test_error_response_creation(self, orchestrator, mock_user_query):
        """Test error response creation."""
        from gramsathi_ai.models.query import QueryAnalytics
        
        error = Exception("Test error")
        analytics = QueryAnalytics(
            query_id=mock_user_query.id,
            processing_stages={},
            total_processing_time=1.5,
            success=False
        )
        
        response = await orchestrator._create_error_response(
            mock_user_query,
            error,
            analytics
        )
        
        assert response is not None
        assert response.language == LanguageCode.HINDI
        assert response.confidence == 0.0
        assert "क्षमा करें" in response.response_text or "समस्या" in response.response_text
    
    @pytest.mark.asyncio
    async def test_health_status(self, orchestrator):
        """Test health status reporting."""
        status = await orchestrator.get_health_status()
        
        assert "status" in status
        assert "components" in status
        assert "circuit_breakers" in status
        assert "active_sessions" in status
        assert status["status"] == "healthy"


def test_singleton_pattern():
    """Test orchestration service singleton pattern."""
    service1 = get_orchestration_service()
    service2 = get_orchestration_service()
    
    assert service1 is service2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
