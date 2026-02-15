"""Property-based tests for error handling consistency."""

import pytest
import asyncio
import os
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from hypothesis.strategies import composite
from unittest.mock import Mock, patch, AsyncMock
from typing import Tuple, Dict, Any, List
import re

# Set up test environment variables
os.environ['SECURITY_SECRET_KEY'] = 'test_secret_key_32_characters_long_minimum'
os.environ['APP_ENVIRONMENT'] = 'development'

from gramsathi_ai.models.base import LanguageCode
from gramsathi_ai.core.exceptions import (
    GramSathiError,
    SpeechProcessingError,
    AudioValidationError,
    TranscriptionError,
    SynthesisError,
    LanguageDetectionError,
    IntentClassificationError,
    KnowledgeBaseError,
    SearchError,
    AIServiceError,
    ResponseGenerationError,
    ServiceUnavailableError,
    RateLimitError,
    TimeoutError,
    UnsupportedLanguageError,
    ExternalServiceError,
    CircuitBreakerError
)
from gramsathi_ai.core.error_handler import (
    ErrorHandler,
    ErrorContext,
    ErrorResponse,
    ErrorSeverity,
    FallbackStrategy,
    handle_error
)


# Hypothesis strategies for generating test data

supported_languages = st.sampled_from([LanguageCode.TELUGU, LanguageCode.HINDI, LanguageCode.ENGLISH])


@composite
def error_type_strategy(draw):
    """Generate different types of errors."""
    error_types = [
        AudioValidationError,
        TranscriptionError,
        SynthesisError,
        LanguageDetectionError,
        IntentClassificationError,
        SearchError,
        KnowledgeBaseError,
        ResponseGenerationError,
        AIServiceError,
        ServiceUnavailableError,
        RateLimitError,
        TimeoutError,
        UnsupportedLanguageError,
        ExternalServiceError,
        CircuitBreakerError
    ]
    
    error_class = draw(st.sampled_from(error_types))
    error_message = draw(st.text(min_size=10, max_size=100))
    
    # Create error instance with appropriate parameters
    if error_class == AudioValidationError:
        error = error_class(error_message, audio_info={"duration": 2.5, "sample_rate": 16000})
    elif error_class == TranscriptionError:
        error = error_class(error_message, service_name="google_stt")
    elif error_class == SynthesisError:
        error = error_class(error_message, service_name="google_tts")
    elif error_class == LanguageDetectionError:
        error = error_class(error_message, input_text="test text")
    elif error_class == IntentClassificationError:
        error = error_class(error_message, input_text="test query")
    elif error_class == SearchError:
        error = error_class(error_message, query="test search")
    elif error_class == KnowledgeBaseError:
        error = error_class(error_message, query="test query")
    elif error_class == ResponseGenerationError:
        error = error_class(error_message, service_name="openai")
    elif error_class == AIServiceError:
        error = error_class(error_message, service_name="openai")
    elif error_class == ServiceUnavailableError:
        retry_after = draw(st.integers(min_value=1, max_value=300))
        error = error_class(error_message, service_name="test_service", retry_after=retry_after)
    elif error_class == RateLimitError:
        retry_after = draw(st.integers(min_value=1, max_value=300))
        error = error_class(error_message, retry_after=retry_after)
    elif error_class == TimeoutError:
        timeout_duration = draw(st.floats(min_value=1.0, max_value=60.0))
        error = error_class(error_message, timeout_duration=timeout_duration)
    elif error_class == UnsupportedLanguageError:
        error = error_class(error_message, requested_language=LanguageCode.ENGLISH)
    elif error_class == ExternalServiceError:
        status_code = draw(st.integers(min_value=400, max_value=599))
        error = error_class(error_message, service_name="external_api", status_code=status_code)
    elif error_class == CircuitBreakerError:
        failure_count = draw(st.integers(min_value=1, max_value=10))
        error = error_class(error_message, service_name="test_service", failure_count=failure_count)
    else:
        error = error_class(error_message)
    
    return error


@composite
def user_input_strategy(draw):
    """Generate realistic user input text."""
    telugu_samples = [
        "నమస్కారం, నేను మీకు ఎలా సహాయం చేయగలను?",
        "నాకు ప్రభుత్వ పథకాల గురించి సమాచారం కావాలి.",
        "ఏదైనా ఉద్యోగ అవకాశాలు ఉన్నాయా?"
    ]
    
    hindi_samples = [
        "नमस्ते, मैं आपकी कैसे मदद कर सकता हूं?",
        "मुझे सरकारी योजनाओं के बारे में जानकारी चाहिए।",
        "क्या कोई नौकरी के अवसर हैं?"
    ]
    
    english_samples = [
        "Hello, how can I help you?",
        "I need information about government schemes.",
        "Are there any job opportunities?"
    ]
    
    all_samples = telugu_samples + hindi_samples + english_samples
    return draw(st.sampled_from(all_samples))


@pytest.mark.property
class TestErrorHandlingConsistency:
    """
    Feature: gramsathi-ai, Property 8: Error Handling Consistency
    **Validates: Requirements 8.1, 8.2, 8.4**
    
    For any system error or ambiguous input, the system should provide user-friendly 
    error messages and suggest specific next steps or alternatives.
    """
    
    @given(error_type_strategy(), supported_languages)
    @settings(max_examples=10, deadline=5000)
    def test_all_errors_produce_user_friendly_messages(self, error, language):
        """
        Property: Every error should produce a user-friendly message in the user's language.
        **Validates: Requirements 8.1, 8.2**
        """
        # Create error context
        context = ErrorContext(
            error=error,
            language=language,
            session_id="test_session_123",
            user_input="test input",
            component="test_component",
            operation="test_operation"
        )
        
        # Handle the error
        error_handler = ErrorHandler()
        response = error_handler.handle_error(context)
        
        # Verify response structure
        assert isinstance(response, ErrorResponse), \
            "Error handler must return ErrorResponse object"
        
        # Verify user message exists and is not empty
        assert response.user_message, \
            f"User message must not be empty for error type {type(error).__name__}"
        
        assert len(response.user_message) > 0, \
            f"User message must have content for error type {type(error).__name__}"
        
        # Verify message is in the correct language
        assert response.language == language, \
            f"Response language {response.language} does not match requested language {language}"
        
        # Verify severity is set
        assert isinstance(response.severity, ErrorSeverity), \
            "Error severity must be set"
        
        # Verify fallback strategy is set
        assert isinstance(response.fallback_strategy, FallbackStrategy), \
            "Fallback strategy must be set"
    
    @given(error_type_strategy(), supported_languages)
    @settings(max_examples=10, deadline=5000)
    def test_error_messages_contain_actionable_information(self, error, language):
        """
        Property: Error messages should contain actionable information or suggestions.
        **Validates: Requirements 8.2, 8.4**
        """
        # Create error context
        context = ErrorContext(
            error=error,
            language=language,
            session_id="test_session_456",
            user_input="test query"
        )
        
        # Handle the error
        response = handle_error(
            error=error,
            language=language,
            session_id="test_session_456",
            user_input="test query"
        )
        
        # Verify response has either suggestions or a clear fallback strategy
        has_suggestions = len(response.suggestions) > 0
        has_fallback = response.fallback_strategy != FallbackStrategy.FAIL
        
        assert has_suggestions or has_fallback, \
            f"Error response must provide either suggestions or a fallback strategy for {type(error).__name__}"
        
        # If suggestions are provided, they should be non-empty strings
        if has_suggestions:
            for suggestion in response.suggestions:
                assert isinstance(suggestion, str), \
                    "Suggestions must be strings"
                assert len(suggestion) > 0, \
                    "Suggestions must not be empty"
    
    @given(error_type_strategy(), supported_languages, user_input_strategy())
    @settings(max_examples=5, deadline=5000)
    def test_error_handling_preserves_context(self, error, language, user_input):
        """
        Property: Error handling should preserve and utilize context information.
        **Validates: Requirements 8.1**
        """
        session_id = "test_session_789"
        component = "speech_processor"
        operation = "transcribe_audio"
        
        # Create error context with full information
        context = ErrorContext(
            error=error,
            language=language,
            session_id=session_id,
            user_input=user_input,
            component=component,
            operation=operation
        )
        
        # Handle the error
        error_handler = ErrorHandler()
        response = error_handler.handle_error(context)
        
        # Verify response is generated (context was used)
        assert response is not None, \
            "Error handler must return a response"
        
        # Verify language from context is preserved
        assert response.language == language, \
            "Response language must match context language"
        
        # For certain error types, verify technical details are captured
        if isinstance(error, ServiceUnavailableError) and hasattr(error, 'retry_after'):
            if error.retry_after:
                assert 'retry_after' in response.technical_details, \
                    "ServiceUnavailableError should include retry_after in technical details"
        
        if isinstance(error, RateLimitError) and hasattr(error, 'retry_after'):
            if error.retry_after:
                assert 'retry_after' in response.technical_details, \
                    "RateLimitError should include retry_after in technical details"
    
    @given(st.lists(error_type_strategy(), min_size=2, max_size=5), supported_languages)
    @settings(max_examples=3, deadline=10000)
    def test_consistent_error_handling_across_multiple_errors(self, errors, language):
        """
        Property: Error handling should be consistent across multiple errors in a session.
        **Validates: Requirements 8.1, 8.2**
        """
        session_id = "test_session_multi"
        error_handler = ErrorHandler()
        responses = []
        
        # Handle multiple errors in sequence
        for error in errors:
            context = ErrorContext(
                error=error,
                language=language,
                session_id=session_id,
                component="test_component"
            )
            
            response = error_handler.handle_error(context)
            responses.append(response)
        
        # Verify all responses are valid
        assert len(responses) == len(errors), \
            "Should have one response per error"
        
        # Verify all responses use the same language
        languages_used = set(r.language for r in responses)
        assert len(languages_used) == 1, \
            f"All error responses in a session should use the same language, found: {languages_used}"
        
        assert language in languages_used, \
            f"Error responses should use the requested language {language}"
        
        # Verify all responses have required fields
        for response in responses:
            assert response.user_message, \
                "All error responses must have user messages"
            assert isinstance(response.severity, ErrorSeverity), \
                "All error responses must have severity"
            assert isinstance(response.fallback_strategy, FallbackStrategy), \
                "All error responses must have fallback strategy"
    
    @given(error_type_strategy())
    @settings(max_examples=5, deadline=5000)
    def test_error_severity_is_appropriate(self, error):
        """
        Property: Error severity should be appropriate for the error type.
        **Validates: Requirements 8.1**
        """
        # Handle the error
        response = handle_error(
            error=error,
            language=LanguageCode.ENGLISH
        )
        
        # Verify severity is set
        assert response.severity in [
            ErrorSeverity.LOW,
            ErrorSeverity.MEDIUM,
            ErrorSeverity.HIGH,
            ErrorSeverity.CRITICAL
        ], "Error severity must be a valid ErrorSeverity value"
        
        # Verify severity matches error type expectations
        if isinstance(error, (AudioValidationError, SynthesisError)):
            # These are recoverable with fallbacks
            assert response.severity in [ErrorSeverity.LOW, ErrorSeverity.MEDIUM], \
                f"{type(error).__name__} should have LOW or MEDIUM severity"
        
        elif isinstance(error, CircuitBreakerError):
            # Circuit breaker errors are critical
            assert response.severity == ErrorSeverity.CRITICAL, \
                "CircuitBreakerError should have CRITICAL severity"
        
        elif isinstance(error, (ServiceUnavailableError, AIServiceError, ResponseGenerationError)):
            # Service errors are high severity
            assert response.severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL], \
                f"{type(error).__name__} should have HIGH or CRITICAL severity"
    
    @given(error_type_strategy(), supported_languages)
    @settings(max_examples=5, deadline=5000)
    def test_retry_allowed_flag_is_consistent(self, error, language):
        """
        Property: The retry_allowed flag should be consistent with the error type.
        **Validates: Requirements 8.2**
        """
        # Handle the error
        response = handle_error(
            error=error,
            language=language
        )
        
        # Verify retry_allowed is a boolean
        assert isinstance(response.retry_allowed, bool), \
            "retry_allowed must be a boolean"
        
        # Certain errors should not allow retry
        if isinstance(error, UnsupportedLanguageError):
            assert response.retry_allowed == False, \
                "UnsupportedLanguageError should not allow retry"
        
        # Most other errors should allow retry
        if isinstance(error, (TranscriptionError, ServiceUnavailableError, TimeoutError)):
            assert response.retry_allowed == True, \
                f"{type(error).__name__} should allow retry"
    
    @given(error_type_strategy(), supported_languages)
    @settings(max_examples=5, deadline=5000)
    def test_fallback_strategy_is_appropriate(self, error, language):
        """
        Property: Fallback strategy should be appropriate for the error type.
        **Validates: Requirements 8.2, 8.4**
        """
        # Handle the error
        response = handle_error(
            error=error,
            language=language
        )
        
        # Verify fallback strategy is set
        assert response.fallback_strategy in [
            FallbackStrategy.RETRY,
            FallbackStrategy.ALTERNATIVE_SERVICE,
            FallbackStrategy.CACHED_RESPONSE,
            FallbackStrategy.TEXT_MODE,
            FallbackStrategy.SIMPLIFIED_RESPONSE,
            FallbackStrategy.USER_CLARIFICATION,
            FallbackStrategy.GRACEFUL_DEGRADATION,
            FallbackStrategy.FAIL
        ], "Fallback strategy must be a valid FallbackStrategy value"
        
        # Verify fallback strategy matches error type
        if isinstance(error, (AudioValidationError, TranscriptionError, SynthesisError)):
            # Speech errors should fallback to text mode
            assert response.fallback_strategy == FallbackStrategy.TEXT_MODE, \
                f"{type(error).__name__} should use TEXT_MODE fallback"
        
        elif isinstance(error, (LanguageDetectionError, IntentClassificationError)):
            # Ambiguity errors should request user clarification
            assert response.fallback_strategy == FallbackStrategy.USER_CLARIFICATION, \
                f"{type(error).__name__} should use USER_CLARIFICATION fallback"
        
        elif isinstance(error, SearchError):
            # Search errors should request user clarification
            assert response.fallback_strategy == FallbackStrategy.USER_CLARIFICATION, \
                "SearchError should use USER_CLARIFICATION fallback"
        
        elif isinstance(error, (ServiceUnavailableError, TimeoutError, KnowledgeBaseError)):
            # Temporary failures should retry
            assert response.fallback_strategy == FallbackStrategy.RETRY, \
                f"{type(error).__name__} should use RETRY fallback"
        
        elif isinstance(error, CircuitBreakerError):
            # Circuit breaker should gracefully degrade
            assert response.fallback_strategy == FallbackStrategy.GRACEFUL_DEGRADATION, \
                "CircuitBreakerError should use GRACEFUL_DEGRADATION fallback"
    
    @given(error_type_strategy())
    @settings(max_examples=3, deadline=5000)
    def test_error_response_serialization(self, error):
        """
        Property: Error responses should be serializable to dict for API responses.
        **Validates: Requirements 8.1**
        """
        # Handle the error
        response = handle_error(
            error=error,
            language=LanguageCode.ENGLISH
        )
        
        # Serialize to dict
        response_dict = response.to_dict()
        
        # Verify dict structure
        assert isinstance(response_dict, dict), \
            "to_dict() must return a dictionary"
        
        # Verify required fields are present
        required_fields = [
            'user_message',
            'language',
            'severity',
            'fallback_strategy',
            'suggestions',
            'retry_allowed',
            'technical_details'
        ]
        
        for field in required_fields:
            assert field in response_dict, \
                f"Serialized response must contain '{field}' field"
        
        # Verify field types in serialized form
        assert isinstance(response_dict['user_message'], str)
        assert isinstance(response_dict['language'], str)
        assert isinstance(response_dict['severity'], str)
        assert isinstance(response_dict['fallback_strategy'], str)
        assert isinstance(response_dict['suggestions'], list)
        assert isinstance(response_dict['retry_allowed'], bool)
        assert isinstance(response_dict['technical_details'], dict)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
