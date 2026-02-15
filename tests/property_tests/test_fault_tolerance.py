"""Property-based tests for system fault tolerance."""

import pytest
import asyncio
import os
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from hypothesis.strategies import composite
from unittest.mock import Mock, patch, AsyncMock
from typing import List, Dict, Any

# Set up test environment variables
os.environ['SECURITY_SECRET_KEY'] = 'test_secret_key_32_characters_long_minimum'
os.environ['APP_ENVIRONMENT'] = 'development'

from gramsathi_ai.models.base import LanguageCode
from gramsathi_ai.core.graceful_degradation import (
    GracefulDegradationManager,
    ComponentState,
    ComponentStatus,
    FeatureFlag,
    DegradationLevel,
    get_degradation_manager,
    initialize_degradation_tracking
)
from gramsathi_ai.core.fallback import (
    FallbackManager,
    FallbackChain,
    FallbackResult,
    ServiceType,
    CachedResponseFallback,
    AlternativeServiceFallback,
    SimplifiedResponseFallback,
    TextModeFallback
)
from gramsathi_ai.utils.retry import (
    CircuitBreaker,
    RetryHandler,
    RetryConfig
)
from gramsathi_ai.core.exceptions import (
    ServiceUnavailableError,
    CircuitBreakerError,
    ExternalServiceError
)


# Hypothesis strategies

component_names = st.sampled_from([
    "speech_to_text",
    "text_to_speech",
    "language_detector",
    "intent_classifier",
    "ai_service",
    "knowledge_base",
    "cache",
    "database"
])


@composite
def component_failure_sequence_strategy(draw):
    """Generate a sequence of component failures."""
    num_failures = draw(st.integers(min_value=1, max_value=10))
    component = draw(component_names)
    return [(component, i) for i in range(num_failures)]


@composite
def mixed_success_failure_sequence_strategy(draw):
    """Generate a mixed sequence of successes and failures."""
    sequence_length = draw(st.integers(min_value=5, max_value=20))
    component = draw(component_names)
    
    sequence = []
    for i in range(sequence_length):
        is_success = draw(st.booleans())
        sequence.append((component, is_success, i))
    
    return sequence


@pytest.mark.property
class TestSystemFaultTolerance:
    """
    Feature: gramsathi-ai, Property 10: System Fault Tolerance
    **Validates: Requirements 10.3**
    
    For any individual component failure, the system should continue operating 
    with available components and gracefully degrade functionality rather than 
    completely failing.
    """
    
    @given(component_names)
    @settings(max_examples=5, deadline=5000)
    def test_single_component_failure_does_not_crash_system(self, component_name):
        """
        Property: A single component failure should not cause complete system failure.
        **Validates: Requirements 10.3**
        """
        # Create fresh degradation manager for this test
        manager = GracefulDegradationManager()
        manager.register_component(component_name)
        
        # Record a failure
        manager.record_component_failure(component_name)
        
        # System should still be operational (degraded but not failed)
        degradation_level = manager.get_degradation_level()
        
        # With only one component and one failure, system should be in minor or moderate degradation
        assert degradation_level in [
            DegradationLevel.FULL_FUNCTIONALITY,
            DegradationLevel.MINOR_DEGRADATION,
            DegradationLevel.MODERATE_DEGRADATION
        ], f"Single component failure should not cause severe degradation, got {degradation_level}"
        
        # System should still have some available features
        available_features = manager.get_available_features()
        assert len(available_features) > 0, \
            "System should have some available features even with one component failure"
    
    @given(component_failure_sequence_strategy())
    @settings(max_examples=3, deadline=5000)
    def test_component_marked_as_failed_after_consecutive_failures(self, failure_sequence):
        """
        Property: A component should be marked as failed after consecutive failures.
        **Validates: Requirements 10.3**
        """
        component_name = failure_sequence[0][0]
        
        # Create fresh degradation manager
        manager = GracefulDegradationManager()
        manager.register_component(component_name)
        
        # Record failures
        for component, _ in failure_sequence:
            manager.record_component_failure(component)
        
        # Get component state
        component_state = manager.get_component(component_name)
        
        # After enough consecutive failures, component should be marked as failed or degraded
        if len(failure_sequence) >= 5:
            assert component_state.status == ComponentStatus.FAILED, \
                f"Component should be marked as FAILED after {len(failure_sequence)} consecutive failures"
        elif len(failure_sequence) >= 2:
            assert component_state.status in [ComponentStatus.DEGRADED, ComponentStatus.FAILED], \
                f"Component should be marked as DEGRADED or FAILED after {len(failure_sequence)} consecutive failures"
    
    @given(mixed_success_failure_sequence_strategy())
    @settings(max_examples=3, deadline=5000)
    def test_component_recovers_after_consecutive_successes(self, sequence):
        """
        Property: A degraded component should recover after consecutive successes.
        **Validates: Requirements 10.3**
        """
        component_name = sequence[0][0]
        
        # Create fresh degradation manager
        manager = GracefulDegradationManager()
        manager.register_component(component_name)
        
        # Process the sequence
        for component, is_success, _ in sequence:
            if is_success:
                manager.record_component_success(component)
            else:
                manager.record_component_failure(component)
        
        # Get component state
        component_state = manager.get_component(component_name)
        
        # Count consecutive successes at the end
        consecutive_successes_at_end = 0
        for component, is_success, _ in reversed(sequence):
            if is_success:
                consecutive_successes_at_end += 1
            else:
                break
        
        # If the last few operations were successes, component should recover
        if consecutive_successes_at_end >= 3:
            # Component should be operational or at least not failed
            assert component_state.status in [ComponentStatus.OPERATIONAL, ComponentStatus.DEGRADED], \
                f"Component should recover after {consecutive_successes_at_end} consecutive successes, but status is {component_state.status}"
    
    @given(st.lists(component_names, min_size=2, max_size=5, unique=True))
    @settings(max_examples=3, deadline=5000)
    def test_multiple_component_failures_cause_progressive_degradation(self, components):
        """
        Property: Multiple component failures should cause progressive degradation, not immediate failure.
        **Validates: Requirements 10.3**
        """
        assume(len(components) >= 2)
        
        # Create fresh degradation manager
        manager = GracefulDegradationManager()
        for component in components:
            manager.register_component(component)
        
        degradation_levels = [manager.get_degradation_level()]
        
        # Fail components one by one
        for component in components:
            # Fail the component multiple times to mark it as failed
            for _ in range(5):
                manager.record_component_failure(component)
            
            degradation_levels.append(manager.get_degradation_level())
        
        # Verify progressive degradation
        # The degradation level should generally increase (or stay the same) as more components fail
        # We allow some flexibility as the exact progression depends on the number of components
        
        final_level = degradation_levels[-1]
        initial_level = degradation_levels[0]
        
        # With multiple component failures, system should be degraded
        assert final_level != DegradationLevel.FULL_FUNCTIONALITY, \
            "System should be degraded after multiple component failures"
        
        # System should still have some functionality (not completely failed)
        available_features = manager.get_available_features()
        assert len(available_features) > 0, \
            "System should maintain some functionality even with multiple component failures"
    
    @given(component_names, st.integers(min_value=1, max_value=10))
    @settings(max_examples=3, deadline=10000)
    @pytest.mark.asyncio
    async def test_circuit_breaker_prevents_cascading_failures(self, component_name, failure_count):
        """
        Property: Circuit breaker should open after threshold failures, preventing cascading failures.
        **Validates: Requirements 10.3**
        """
        # Create circuit breaker with low threshold for testing
        circuit_breaker = CircuitBreaker(
            failure_threshold=3,
            recovery_timeout=1.0,
            expected_exception=ServiceUnavailableError
        )
        
        # Mock function that always fails
        async def failing_function():
            raise ServiceUnavailableError(f"Service {component_name} unavailable")
        
        # Try to call the function multiple times
        call_count = 0
        circuit_opened = False
        
        for i in range(failure_count):
            try:
                await circuit_breaker.call(failing_function)
                call_count += 1
            except ServiceUnavailableError:
                call_count += 1
            except CircuitBreakerError:
                circuit_opened = True
                # Once circuit opens, all subsequent calls should also raise CircuitBreakerError
                break
        
        # If we had enough failures, circuit breaker should have opened
        if failure_count >= 3:
            assert circuit_opened or circuit_breaker.state == 'open', \
                f"Circuit breaker should open after {failure_count} failures (state: {circuit_breaker.state})"
            
            # Verify circuit breaker state
            assert circuit_breaker.state == 'open', \
                "Circuit breaker should be in open state"
            
            # Verify failure count
            assert circuit_breaker.failure_count >= 3, \
                "Circuit breaker should track failure count"
    
    @given(st.lists(component_names, min_size=1, max_size=3, unique=True))
    @settings(max_examples=3, deadline=10000)
    @pytest.mark.asyncio
    async def test_fallback_chain_provides_alternative_when_primary_fails(self, components):
        """
        Property: Fallback chain should provide alternative when primary service fails.
        **Validates: Requirements 10.3**
        """
        # Create a fallback chain
        chain = FallbackChain(ServiceType.SPEECH_TO_TEXT)
        
        # Add fallbacks
        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value="cached_result")
        chain.add_fallback(CachedResponseFallback(mock_cache))
        chain.add_fallback(TextModeFallback())
        
        # Mock primary function that fails
        async def failing_primary():
            raise ServiceUnavailableError("Primary service unavailable")
        
        # Execute with fallback chain
        result = await chain.execute(failing_primary, cache_key="test_key")
        
        # Verify fallback was used
        assert result.success, \
            "Fallback chain should succeed even when primary fails"
        
        assert result.fallback_used is not None, \
            "Fallback chain should indicate which fallback was used"
        
        assert result.data is not None, \
            "Fallback chain should provide data from fallback"
    
    @given(component_names)
    @settings(max_examples=3, deadline=5000)
    def test_degradation_manager_provides_user_message(self, component_name):
        """
        Property: Degradation manager should provide user-facing messages about degradation.
        **Validates: Requirements 10.3**
        """
        # Create fresh degradation manager
        manager = GracefulDegradationManager()
        manager.register_component(component_name)
        
        # Cause degradation by failing the component
        for _ in range(5):
            manager.record_component_failure(component_name)
        
        # Get user message for each language
        for language in [LanguageCode.HINDI, LanguageCode.TELUGU, LanguageCode.ENGLISH]:
            message = manager.get_user_message(language)
            
            # If system is degraded, should have a message
            if manager.get_degradation_level() != DegradationLevel.FULL_FUNCTIONALITY:
                assert message is not None, \
                    f"Should provide user message for degraded system in {language}"
                
                assert len(message) > 0, \
                    f"User message should not be empty for {language}"
    
    @given(st.lists(component_names, min_size=3, max_size=8, unique=True))
    @settings(max_examples=3, deadline=5000)
    def test_system_maintains_core_functionality_during_partial_failures(self, components):
        """
        Property: System should maintain core functionality even when some components fail.
        **Validates: Requirements 10.3**
        """
        assume(len(components) >= 3)
        
        # Create fresh degradation manager
        manager = GracefulDegradationManager()
        for component in components:
            manager.register_component(component)
        
        # Fail half of the components
        num_to_fail = len(components) // 2
        for i in range(num_to_fail):
            component = components[i]
            for _ in range(5):  # Fail multiple times to mark as failed
                manager.record_component_failure(component)
        
        # Verify system status
        system_status = manager.get_system_status()
        
        # System should still have some available features
        available_features = manager.get_available_features()
        assert len(available_features) > 0, \
            "System should maintain some functionality with partial failures"
        
        # Calculate actual failure ratio
        failed_ratio = num_to_fail / len(components)
        
        # System should not be in minimal functionality state unless most components failed
        # Adjust threshold based on actual failure ratio
        if failed_ratio < 0.5:  # Less than 50% failed
            assert manager.get_degradation_level() != DegradationLevel.MINIMAL_FUNCTIONALITY, \
                f"System should not be in minimal functionality with {failed_ratio:.0%} component failures"
    
    @given(component_names, st.integers(min_value=1, max_value=5))
    @settings(max_examples=3, deadline=10000)
    @pytest.mark.asyncio
    async def test_retry_handler_attempts_recovery(self, component_name, max_attempts):
        """
        Property: Retry handler should attempt recovery multiple times before giving up.
        **Validates: Requirements 10.3**
        """
        # Create retry handler with custom config
        config = RetryConfig(
            max_attempts=max_attempts,
            base_delay=0.01,  # Short delay for testing
            backoff_multiplier=1.5
        )
        
        handler = RetryHandler()
        
        # Track attempts
        attempt_count = 0
        
        async def sometimes_failing_function():
            nonlocal attempt_count
            attempt_count += 1
            
            # Fail for first few attempts, then succeed
            if attempt_count < max_attempts:
                raise ServiceUnavailableError(f"Attempt {attempt_count} failed")
            return f"success_after_{attempt_count}_attempts"
        
        # Execute with retry
        try:
            result = await handler.execute_with_retry(
                sometimes_failing_function,
                config=config,
                service_name=component_name
            )
            
            # Verify retry attempts were made
            assert attempt_count == max_attempts, \
                f"Should have made {max_attempts} attempts, made {attempt_count}"
            
            # Verify eventual success
            assert result == f"success_after_{max_attempts}_attempts", \
                "Should succeed after retries"
            
        except Exception as e:
            # If all retries failed, verify we tried the right number of times
            assert attempt_count == max_attempts, \
                f"Should have attempted {max_attempts} times before giving up"
    
    @given(st.lists(component_names, min_size=2, max_size=4, unique=True))
    @settings(max_examples=3, deadline=5000)
    def test_feature_flags_disable_appropriately_on_component_failure(self, components):
        """
        Property: Feature flags should be disabled appropriately when components fail.
        **Validates: Requirements 10.3**
        """
        # Create fresh degradation manager
        manager = GracefulDegradationManager()
        for component in components:
            manager.register_component(component)
        
        # Record initial available features
        initial_features = set(manager.get_available_features())
        
        # Fail each component
        for component in components:
            for _ in range(5):  # Fail multiple times to mark as failed
                manager.record_component_failure(component)
        
        # Get final available features
        final_features = set(manager.get_available_features())
        
        # Some features should be disabled after component failures
        assert len(final_features) <= len(initial_features), \
            "Available features should not increase after component failures"
        
        # Verify disabled features
        disabled_features = manager.disabled_features
        
        # If critical components failed, corresponding features should be disabled
        if "speech_to_text" in components:
            assert FeatureFlag.VOICE_INPUT in disabled_features, \
                "VOICE_INPUT should be disabled when speech_to_text fails"
        
        if "text_to_speech" in components:
            assert FeatureFlag.VOICE_OUTPUT in disabled_features, \
                "VOICE_OUTPUT should be disabled when text_to_speech fails"
        
        if "ai_service" in components:
            assert FeatureFlag.AI_REASONING in disabled_features, \
                "AI_REASONING should be disabled when ai_service fails"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
