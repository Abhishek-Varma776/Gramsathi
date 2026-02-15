"""Comprehensive error handling system for GramSathi AI."""

import logging
from typing import Optional, Dict, Any, Callable, List
from enum import Enum

from ..models.base import LanguageCode
from .exceptions import (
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
    CircuitBreakerError,
    get_user_friendly_message
)


logger = logging.getLogger(__name__)


class ErrorSeverity(str, Enum):
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class FallbackStrategy(str, Enum):
    """Fallback strategies for different error scenarios."""
    RETRY = "retry"
    ALTERNATIVE_SERVICE = "alternative_service"
    CACHED_RESPONSE = "cached_response"
    TEXT_MODE = "text_mode"
    SIMPLIFIED_RESPONSE = "simplified_response"
    USER_CLARIFICATION = "user_clarification"
    GRACEFUL_DEGRADATION = "graceful_degradation"
    FAIL = "fail"


class ErrorContext:
    """Context information for error handling."""
    
    def __init__(self,
                 error: Exception,
                 language: LanguageCode = LanguageCode.ENGLISH,
                 session_id: Optional[str] = None,
                 user_input: Optional[str] = None,
                 component: Optional[str] = None,
                 operation: Optional[str] = None):
        self.error = error
        self.language = language
        self.session_id = session_id
        self.user_input = user_input
        self.component = component
        self.operation = operation


class ErrorResponse:
    """Structured error response for users."""
    
    def __init__(self,
                 user_message: str,
                 language: LanguageCode,
                 severity: ErrorSeverity,
                 fallback_strategy: FallbackStrategy,
                 suggestions: Optional[List[str]] = None,
                 retry_allowed: bool = True,
                 technical_details: Optional[Dict[str, Any]] = None):
        self.user_message = user_message
        self.language = language
        self.severity = severity
        self.fallback_strategy = fallback_strategy
        self.suggestions = suggestions or []
        self.retry_allowed = retry_allowed
        self.technical_details = technical_details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "user_message": self.user_message,
            "language": self.language.value,
            "severity": self.severity.value,
            "fallback_strategy": self.fallback_strategy.value,
            "suggestions": self.suggestions,
            "retry_allowed": self.retry_allowed,
            "technical_details": self.technical_details
        }


class ErrorHandler:
    """Comprehensive error handling system."""
    
    def __init__(self):
        self._error_handlers: Dict[type, Callable] = {}
        self._register_default_handlers()
    
    def _register_default_handlers(self):
        """Register default error handlers for known exception types."""
        self._error_handlers[AudioValidationError] = self._handle_audio_validation_error
        self._error_handlers[TranscriptionError] = self._handle_transcription_error
        self._error_handlers[SynthesisError] = self._handle_synthesis_error
        self._error_handlers[LanguageDetectionError] = self._handle_language_detection_error
        self._error_handlers[IntentClassificationError] = self._handle_intent_classification_error
        self._error_handlers[SearchError] = self._handle_search_error
        self._error_handlers[KnowledgeBaseError] = self._handle_knowledge_base_error
        self._error_handlers[ResponseGenerationError] = self._handle_response_generation_error
        self._error_handlers[AIServiceError] = self._handle_ai_service_error
        self._error_handlers[ServiceUnavailableError] = self._handle_service_unavailable_error
        self._error_handlers[RateLimitError] = self._handle_rate_limit_error
        self._error_handlers[TimeoutError] = self._handle_timeout_error
        self._error_handlers[UnsupportedLanguageError] = self._handle_unsupported_language_error
        self._error_handlers[ExternalServiceError] = self._handle_external_service_error
        self._error_handlers[CircuitBreakerError] = self._handle_circuit_breaker_error
    
    def handle_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle error and generate appropriate response."""
        error = context.error
        
        # Log the error with context
        self._log_error(context)
        
        # Find appropriate handler
        handler = self._find_handler(type(error))
        
        if handler:
            return handler(context)
        else:
            return self._handle_generic_error(context)
    
    def _find_handler(self, error_type: type) -> Optional[Callable]:
        """Find handler for error type, checking inheritance chain."""
        # Check exact match first
        if error_type in self._error_handlers:
            return self._error_handlers[error_type]
        
        # Check parent classes
        for registered_type, handler in self._error_handlers.items():
            if issubclass(error_type, registered_type):
                return handler
        
        return None
    
    def _log_error(self, context: ErrorContext):
        """Log error with context information."""
        log_data = {
            "error_type": type(context.error).__name__,
            "error_message": str(context.error),
            "component": context.component,
            "operation": context.operation,
            "session_id": context.session_id,
            "language": context.language.value if context.language else None
        }
        
        if isinstance(context.error, GramSathiError):
            log_data["error_code"] = context.error.error_code
            log_data["details"] = context.error.details
        
        logger.error(f"Error occurred: {log_data}")
    
    # Specific error handlers
    
    def _handle_audio_validation_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle audio validation errors."""
        message = get_user_friendly_message("audio_validation_failed", context.language)
        
        suggestions = self._get_localized_suggestions(context.language, [
            ("hi", "कृपया शांत जगह पर रिकॉर्ड करें"),
            ("te", "దయచేసి నిశ్శబ్ద ప్రదేశంలో రికార్డ్ చేయండి"),
            ("en", "Please record in a quiet place")
        ], [
            ("hi", "माइक्रोफ़ोन को अपने मुंह के पास रखें"),
            ("te", "మైక్రోఫోన్‌ను మీ నోటికి దగ్గరగా ఉంచండి"),
            ("en", "Keep the microphone close to your mouth")
        ], [
            ("hi", "टेक्स्ट इनपुट का उपयोग करने का प्रयास करें"),
            ("te", "టెక్స్ట్ ఇన్‌పుట్ ఉపయోగించడానికి ప్రయత్నించండి"),
            ("en", "Try using text input")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.MEDIUM,
            fallback_strategy=FallbackStrategy.TEXT_MODE,
            suggestions=suggestions,
            retry_allowed=True
        )
    
    def _handle_transcription_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle speech-to-text transcription errors."""
        message = get_user_friendly_message("transcription_failed", context.language)
        
        suggestions = self._get_localized_suggestions(context.language, [
            ("hi", "कृपया धीरे और स्पष्ट रूप से बोलें"),
            ("te", "దయచేసి నెమ్మదిగా మరియు స్పష్టంగా మాట్లాడండి"),
            ("en", "Please speak slowly and clearly")
        ], [
            ("hi", "पृष्ठभूमि शोर कम करें"),
            ("te", "నేపథ్య శబ్దాన్ని తగ్గించండి"),
            ("en", "Reduce background noise")
        ], [
            ("hi", "टेक्स्ट में अपना प्रश्न टाइप करें"),
            ("te", "మీ ప్రశ్నను టెక్స్ట్‌లో టైప్ చేయండి"),
            ("en", "Type your question in text")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.MEDIUM,
            fallback_strategy=FallbackStrategy.TEXT_MODE,
            suggestions=suggestions,
            retry_allowed=True
        )
    
    def _handle_synthesis_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle text-to-speech synthesis errors."""
        message = self._get_localized_message(context.language, [
            ("hi", "आवाज़ बनाने में समस्या हुई। टेक्स्ट में जवाब दिखा रहे हैं।"),
            ("te", "వాయిస్ సృష్టించడంలో సమస్య వచ్చింది. టెక్స్ట్‌లో సమాధానం చూపిస్తున్నాము."),
            ("en", "Had trouble creating voice. Showing answer in text.")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.LOW,
            fallback_strategy=FallbackStrategy.TEXT_MODE,
            suggestions=[],
            retry_allowed=True
        )
    
    def _handle_language_detection_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle language detection errors."""
        message = self._get_localized_message(context.language, [
            ("hi", "भाषा पहचानने में समस्या हुई। कृपया अपनी भाषा चुनें।"),
            ("te", "భాషను గుర్తించడంలో సమస్య వచ్చింది. దయచేసి మీ భాషను ఎంచుకోండి."),
            ("en", "Had trouble detecting language. Please select your language.")
        ])
        
        suggestions = self._get_localized_suggestions(context.language, [
            ("hi", "हिंदी चुनें"),
            ("te", "తెలుగు ఎంచుకోండి"),
            ("en", "Select Hindi or Telugu")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.MEDIUM,
            fallback_strategy=FallbackStrategy.USER_CLARIFICATION,
            suggestions=suggestions,
            retry_allowed=True
        )
    
    def _handle_intent_classification_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle intent classification errors."""
        message = self._get_localized_message(context.language, [
            ("hi", "आपका प्रश्न समझने में समस्या हुई। कृपया अलग तरीके से पूछें।"),
            ("te", "మీ ప్రశ్నను అర్థం చేసుకోవడంలో సమస్య వచ్చింది. దయచేసి వేరే విధంగా అడగండి."),
            ("en", "Had trouble understanding your question. Please ask differently.")
        ])
        
        suggestions = self._get_localized_suggestions(context.language, [
            ("hi", "सरकारी योजनाओं के बारे में पूछें"),
            ("te", "ప్రభుత్వ పథకాల గురించి అడగండి"),
            ("en", "Ask about government schemes")
        ], [
            ("hi", "नौकरी के अवसरों के बारे में पूछें"),
            ("te", "ఉద్యోగ అవకాశాల గురించి అడగండి"),
            ("en", "Ask about job opportunities")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.MEDIUM,
            fallback_strategy=FallbackStrategy.USER_CLARIFICATION,
            suggestions=suggestions,
            retry_allowed=True
        )
    
    def _handle_search_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle search errors."""
        message = get_user_friendly_message("no_results_found", context.language)
        
        suggestions = self._get_localized_suggestions(context.language, [
            ("hi", "अलग शब्दों का उपयोग करके पूछें"),
            ("te", "వేరే పదాలను ఉపయోగించి అడగండి"),
            ("en", "Try asking with different words")
        ], [
            ("hi", "अधिक सामान्य प्रश्न पूछें"),
            ("te", "మరింత సాధారణ ప్రశ్న అడగండి"),
            ("en", "Ask a more general question")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.MEDIUM,
            fallback_strategy=FallbackStrategy.USER_CLARIFICATION,
            suggestions=suggestions,
            retry_allowed=True
        )
    
    def _handle_knowledge_base_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle knowledge base errors."""
        message = self._get_localized_message(context.language, [
            ("hi", "जानकारी प्राप्त करने में समस्या हुई। कृपया बाद में कोशिश करें।"),
            ("te", "సమాచారం పొందడంలో సమస్య వచ్చింది. దయచేసి తర్వాత ప్రయత్నించండి."),
            ("en", "Had trouble getting information. Please try again later.")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.HIGH,
            fallback_strategy=FallbackStrategy.RETRY,
            suggestions=[],
            retry_allowed=True
        )
    
    def _handle_response_generation_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle AI response generation errors."""
        message = self._get_localized_message(context.language, [
            ("hi", "जवाब बनाने में समस्या हुई। कृपया दोबारा कोशिश करें।"),
            ("te", "సమాధానం రూపొందించడంలో సమస్య వచ్చింది. దయచేసి మళ్లీ ప్రయత్నించండి."),
            ("en", "Had trouble generating response. Please try again.")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.HIGH,
            fallback_strategy=FallbackStrategy.SIMPLIFIED_RESPONSE,
            suggestions=[],
            retry_allowed=True
        )
    
    def _handle_ai_service_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle AI service errors."""
        message = self._get_localized_message(context.language, [
            ("hi", "AI सेवा में समस्या है। कृपया कुछ समय बाद कोशिश करें।"),
            ("te", "AI సేవలో సమస్య ఉంది. దయచేసి కొంత సమయం తర్వాత ప్రయత్నించండి."),
            ("en", "AI service is having issues. Please try again in a moment.")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.HIGH,
            fallback_strategy=FallbackStrategy.ALTERNATIVE_SERVICE,
            suggestions=[],
            retry_allowed=True
        )
    
    def _handle_service_unavailable_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle service unavailability errors."""
        message = get_user_friendly_message("service_unavailable", context.language)
        
        error = context.error
        retry_after = getattr(error, 'retry_after', None)
        
        suggestions = []
        if retry_after:
            suggestions.append(
                self._get_localized_message(context.language, [
                    ("hi", f"{retry_after} सेकंड बाद कोशिश करें"),
                    ("te", f"{retry_after} సెకన్ల తర్వాత ప్రయత్నించండి"),
                    ("en", f"Try again after {retry_after} seconds")
                ])
            )
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.HIGH,
            fallback_strategy=FallbackStrategy.RETRY,
            suggestions=suggestions,
            retry_allowed=True,
            technical_details={"retry_after": retry_after} if retry_after else {}
        )
    
    def _handle_rate_limit_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle rate limiting errors."""
        message = self._get_localized_message(context.language, [
            ("hi", "बहुत सारे अनुरोध हो गए हैं। कृपया थोड़ी देर बाद कोशिश करें।"),
            ("te", "చాలా అభ్యర్థనలు వచ్చాయి. దయచేసి కొంత సమయం తర్వాత ప్రయత్నించండి."),
            ("en", "Too many requests. Please try again in a moment.")
        ])
        
        error = context.error
        retry_after = getattr(error, 'retry_after', 60)
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.MEDIUM,
            fallback_strategy=FallbackStrategy.RETRY,
            suggestions=[],
            retry_allowed=True,
            technical_details={"retry_after": retry_after}
        )
    
    def _handle_timeout_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle timeout errors."""
        message = self._get_localized_message(context.language, [
            ("hi", "प्रतिक्रिया में बहुत समय लग रहा है। कृपया दोबारा कोशिश करें।"),
            ("te", "ప్రతిస్పందన చాలా సమయం తీసుకుంటోంది. దయచేసి మళ్లీ ప్రయత్నించండి."),
            ("en", "Response is taking too long. Please try again.")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.MEDIUM,
            fallback_strategy=FallbackStrategy.RETRY,
            suggestions=[],
            retry_allowed=True
        )
    
    def _handle_unsupported_language_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle unsupported language errors."""
        message = get_user_friendly_message("language_not_supported", context.language)
        
        suggestions = self._get_localized_suggestions(context.language, [
            ("hi", "हिंदी में बोलें"),
            ("te", "తెలుగులో మాట్లాడండి"),
            ("en", "Speak in Hindi or Telugu")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.MEDIUM,
            fallback_strategy=FallbackStrategy.USER_CLARIFICATION,
            suggestions=suggestions,
            retry_allowed=False
        )
    
    def _handle_external_service_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle external service errors."""
        message = self._get_localized_message(context.language, [
            ("hi", "बाहरी सेवा में समस्या है। कृपया बाद में कोशिश करें।"),
            ("te", "బాహ్య సేవలో సమస్య ఉంది. దయచేసి తర్వాత ప్రయత్నించండి."),
            ("en", "External service is having issues. Please try again later.")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.HIGH,
            fallback_strategy=FallbackStrategy.ALTERNATIVE_SERVICE,
            suggestions=[],
            retry_allowed=True
        )
    
    def _handle_circuit_breaker_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle circuit breaker errors."""
        message = self._get_localized_message(context.language, [
            ("hi", "सेवा अस्थायी रूप से बंद है। कृपया कुछ मिनट बाद कोशिश करें।"),
            ("te", "సేవ తాత్కాలికంగా మూసివేయబడింది. దయచేసి కొన్ని నిమిషాల తర్వాత ప్రయత్నించండి."),
            ("en", "Service is temporarily closed. Please try again in a few minutes.")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.CRITICAL,
            fallback_strategy=FallbackStrategy.GRACEFUL_DEGRADATION,
            suggestions=[],
            retry_allowed=True
        )
    
    def _handle_generic_error(self, context: ErrorContext) -> ErrorResponse:
        """Handle generic/unknown errors."""
        message = get_user_friendly_message("general_error", context.language)
        
        suggestions = self._get_localized_suggestions(context.language, [
            ("hi", "कृपया दोबारा कोशिश करें"),
            ("te", "దయచేసి మళ్లీ ప్రయత్నించండి"),
            ("en", "Please try again")
        ], [
            ("hi", "यदि समस्या बनी रहती है तो सहायता से संपर्क करें"),
            ("te", "సమస్య కొనసాగితే సహాయాన్ని సంప్రదించండి"),
            ("en", "Contact support if problem persists")
        ])
        
        return ErrorResponse(
            user_message=message,
            language=context.language,
            severity=ErrorSeverity.HIGH,
            fallback_strategy=FallbackStrategy.FAIL,
            suggestions=suggestions,
            retry_allowed=True
        )
    
    # Helper methods
    
    def _get_localized_message(self, language: LanguageCode, 
                               translations: List[tuple]) -> str:
        """Get localized message from translations list."""
        for lang_code, message in translations:
            if lang_code == language.value:
                return message
        # Default to English
        for lang_code, message in translations:
            if lang_code == "en":
                return message
        return translations[0][1] if translations else ""
    
    def _get_localized_suggestions(self, language: LanguageCode,
                                   *suggestion_sets: List[tuple]) -> List[str]:
        """Get localized suggestions from multiple suggestion sets."""
        suggestions = []
        for suggestion_set in suggestion_sets:
            message = self._get_localized_message(language, suggestion_set)
            if message:
                suggestions.append(message)
        return suggestions


# Global error handler instance
_error_handler = ErrorHandler()


def handle_error(error: Exception,
                language: LanguageCode = LanguageCode.ENGLISH,
                session_id: Optional[str] = None,
                user_input: Optional[str] = None,
                component: Optional[str] = None,
                operation: Optional[str] = None) -> ErrorResponse:
    """Handle error and generate user-friendly response."""
    context = ErrorContext(
        error=error,
        language=language,
        session_id=session_id,
        user_input=user_input,
        component=component,
        operation=operation
    )
    return _error_handler.handle_error(context)
