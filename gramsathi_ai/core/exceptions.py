"""Custom exceptions for GramSathi AI."""

from typing import Dict, Optional, Any
from ..models.base import LanguageCode


class GramSathiError(Exception):
    """Base exception for GramSathi AI."""
    
    def __init__(self, message: str, error_code: Optional[str] = None, 
                 details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}


class ConfigurationError(GramSathiError):
    """Configuration-related errors."""
    pass


class SpeechProcessingError(GramSathiError):
    """Speech processing errors."""
    
    def __init__(self, message: str, audio_info: Optional[Dict[str, Any]] = None, 
                 service_name: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.audio_info = audio_info
        self.service_name = service_name


class AudioValidationError(SpeechProcessingError):
    """Audio validation errors."""
    pass


class TranscriptionError(SpeechProcessingError):
    """Speech-to-text transcription errors."""
    pass


class SynthesisError(SpeechProcessingError):
    """Text-to-speech synthesis errors."""
    pass


class LanguageDetectionError(GramSathiError):
    """Language detection errors."""
    
    def __init__(self, message: str, input_text: Optional[str] = None, 
                 detected_languages: Optional[Dict[str, float]] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.input_text = input_text
        self.detected_languages = detected_languages


class IntentClassificationError(GramSathiError):
    """Intent classification errors."""
    
    def __init__(self, message: str, input_text: Optional[str] = None, 
                 confidence_scores: Optional[Dict[str, float]] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.input_text = input_text
        self.confidence_scores = confidence_scores


class KnowledgeBaseError(GramSathiError):
    """Knowledge base operation errors."""
    
    def __init__(self, message: str, query: Optional[str] = None, 
                 entity_type: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.query = query
        self.entity_type = entity_type


class SearchError(KnowledgeBaseError):
    """Search operation errors."""
    pass


class DataValidationError(KnowledgeBaseError):
    """Data validation errors."""
    
    def __init__(self, message: str, validation_errors: Optional[Dict[str, Any]] = None, 
                 **kwargs):
        super().__init__(message, **kwargs)
        self.validation_errors = validation_errors


class AIServiceError(GramSathiError):
    """AI service errors."""
    
    def __init__(self, message: str, service_name: Optional[str] = None, 
                 model_name: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.service_name = service_name
        self.model_name = model_name


class ResponseGenerationError(AIServiceError):
    """Response generation errors."""
    pass


class ConversationError(GramSathiError):
    """Conversation management errors."""
    
    def __init__(self, message: str, session_id: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.session_id = session_id


class CacheError(GramSathiError):
    """Cache operation errors."""
    
    def __init__(self, message: str, cache_key: Optional[str] = None, 
                 operation: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.cache_key = cache_key
        self.operation = operation


class AuthenticationError(GramSathiError):
    """Authentication errors."""
    pass


class AuthorizationError(GramSathiError):
    """Authorization errors."""
    pass


class RateLimitError(GramSathiError):
    """Rate limiting errors."""
    
    def __init__(self, message: str, retry_after: Optional[int] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class ServiceUnavailableError(GramSathiError):
    """Service unavailability errors."""
    
    def __init__(self, message: str, service_name: Optional[str] = None, 
                 retry_after: Optional[int] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.service_name = service_name
        self.retry_after = retry_after


class TimeoutError(GramSathiError):
    """Operation timeout errors."""
    
    def __init__(self, message: str, timeout_duration: Optional[float] = None, 
                 operation: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.timeout_duration = timeout_duration
        self.operation = operation


class ValidationError(GramSathiError):
    """Input validation errors."""
    
    def __init__(self, message: str, field_errors: Optional[Dict[str, str]] = None, 
                 **kwargs):
        super().__init__(message, **kwargs)
        self.field_errors = field_errors or {}


class UnsupportedLanguageError(GramSathiError):
    """Unsupported language errors."""
    
    def __init__(self, message: str, requested_language: Optional[LanguageCode] = None, 
                 supported_languages: Optional[list] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.requested_language = requested_language
        self.supported_languages = supported_languages or []


class ExternalServiceError(GramSathiError):
    """External service integration errors."""
    
    def __init__(self, message: str, service_name: Optional[str] = None, 
                 status_code: Optional[int] = None, response_body: Optional[str] = None, 
                 **kwargs):
        super().__init__(message, **kwargs)
        self.service_name = service_name
        self.status_code = status_code
        self.response_body = response_body


class CircuitBreakerError(GramSathiError):
    """Circuit breaker errors."""
    
    def __init__(self, message: str, service_name: Optional[str] = None, 
                 failure_count: Optional[int] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.service_name = service_name
        self.failure_count = failure_count


class OrchestrationError(GramSathiError):
    """Orchestration service errors."""
    
    def __init__(self, message: str, component: Optional[str] = None, 
                 stage: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.component = component
        self.stage = stage


# Error message templates for different languages
ERROR_MESSAGES = {
    "audio_validation_failed": {
        LanguageCode.HINDI: "ऑडियो फ़ाइल में समस्या है। कृपया दोबारा रिकॉर्ड करें।",
        LanguageCode.TELUGU: "ఆడియో ఫైల్‌లో సమస్య ఉంది. దయచేసి మళ్లీ రికార్డ్ చేయండి.",
        LanguageCode.ENGLISH: "There's an issue with the audio file. Please record again."
    },
    "transcription_failed": {
        LanguageCode.HINDI: "आपकी आवाज़ समझने में समस्या हुई। कृपया स्पष्ट रूप से बोलें।",
        LanguageCode.TELUGU: "మీ వాయిస్ అర్థం చేసుకోవడంలో సమస్య వచ్చింది. దయచేసి స్పష్టంగా మాట్లాడండి.",
        LanguageCode.ENGLISH: "Had trouble understanding your voice. Please speak clearly."
    },
    "language_not_supported": {
        LanguageCode.HINDI: "यह भाषा अभी समर्थित नहीं है। कृपया हिंदी या तेलुगु में बोलें।",
        LanguageCode.TELUGU: "ఈ భాష ఇప్పుడు మద్దతు లేదు. దయచేసి హిందీ లేదా తెలుగులో మాట్లాడండి.",
        LanguageCode.ENGLISH: "This language is not supported yet. Please speak in Hindi or Telugu."
    },
    "service_unavailable": {
        LanguageCode.HINDI: "सेवा अस्थायी रूप से उपलब्ध नहीं है। कृपया बाद में कोशिश करें।",
        LanguageCode.TELUGU: "సేవ తాత్కాలికంగా అందుబాటులో లేదు. దయచేసి తర్వాత ప్రయత్నించండి.",
        LanguageCode.ENGLISH: "Service is temporarily unavailable. Please try again later."
    },
    "no_results_found": {
        LanguageCode.HINDI: "आपके प्रश्न के लिए कोई जानकारी नहीं मिली। कृपया अलग तरीके से पूछें।",
        LanguageCode.TELUGU: "మీ ప్రశ్నకు సమాచారం దొరకలేదు. దయచేసి వేరే విధంగా అడగండి.",
        LanguageCode.ENGLISH: "No information found for your question. Please try asking differently."
    },
    "general_error": {
        LanguageCode.HINDI: "कुछ गलत हुआ है। कृपया बाद में कोशिश करें या सहायता से संपर्क करें।",
        LanguageCode.TELUGU: "ఏదో తప్పు జరిగింది. దయచేసి తర్వాత ప్రయత్నించండి లేదా సహాయాన్ని సంప్రదించండి.",
        LanguageCode.ENGLISH: "Something went wrong. Please try again later or contact support."
    }
}


def get_user_friendly_message(error_type: str, language: LanguageCode) -> str:
    """Get user-friendly error message in specified language."""
    messages = ERROR_MESSAGES.get(error_type, ERROR_MESSAGES["general_error"])
    return messages.get(language, messages[LanguageCode.ENGLISH])