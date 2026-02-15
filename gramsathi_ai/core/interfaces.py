"""Core interfaces and abstract base classes for GramSathi AI."""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, AsyncGenerator
from datetime import datetime

from ..models.base import LanguageCode, IntentType
from ..models.query import UserQuery, ProcessedQuery, AIResponse, ConversationContext
from ..models.knowledge import GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram


class SpeechToTextService(ABC):
    """Abstract interface for speech-to-text services."""
    
    @abstractmethod
    async def transcribe_audio(self, audio_data: bytes, language: Optional[LanguageCode] = None) -> str:
        """
        Transcribe audio data to text.
        
        Args:
            audio_data: Raw audio bytes
            language: Optional language hint
            
        Returns:
            Transcribed text
            
        Raises:
            SpeechProcessingError: If transcription fails
        """
        pass
    
    @abstractmethod
    async def transcribe_streaming(self, audio_stream: AsyncGenerator[bytes, None], 
                                 language: Optional[LanguageCode] = None) -> AsyncGenerator[str, None]:
        """
        Transcribe streaming audio data.
        
        Args:
            audio_stream: Async generator of audio chunks
            language: Optional language hint
            
        Yields:
            Partial transcription results
        """
        pass
    
    @abstractmethod
    def get_supported_languages(self) -> List[LanguageCode]:
        """Get list of supported languages."""
        pass


class TextToSpeechService(ABC):
    """Abstract interface for text-to-speech services."""
    
    @abstractmethod
    async def synthesize_speech(self, text: str, language: LanguageCode, 
                              voice: Optional[str] = None) -> bytes:
        """
        Synthesize speech from text.
        
        Args:
            text: Text to synthesize
            language: Target language
            voice: Optional voice selection
            
        Returns:
            Audio data as bytes
            
        Raises:
            SpeechProcessingError: If synthesis fails
        """
        pass
    
    @abstractmethod
    def get_available_voices(self, language: LanguageCode) -> List[str]:
        """Get available voices for a language."""
        pass
    
    @abstractmethod
    def estimate_duration(self, text: str) -> float:
        """Estimate audio duration in seconds."""
        pass


class LanguageDetectionService(ABC):
    """Abstract interface for language detection."""
    
    @abstractmethod
    async def detect_language(self, text: str) -> tuple[LanguageCode, float]:
        """
        Detect language of input text.
        
        Args:
            text: Input text
            
        Returns:
            Tuple of (detected_language, confidence_score)
        """
        pass
    
    @abstractmethod
    def get_supported_languages(self) -> List[LanguageCode]:
        """Get list of supported languages."""
        pass


class IntentClassificationService(ABC):
    """Abstract interface for intent classification."""
    
    @abstractmethod
    async def classify_intent(self, text: str, language: LanguageCode, 
                            context: Optional[ConversationContext] = None) -> tuple[IntentType, float]:
        """
        Classify user intent from text.
        
        Args:
            text: User query text
            language: Query language
            context: Optional conversation context
            
        Returns:
            Tuple of (intent_type, confidence_score)
        """
        pass
    
    @abstractmethod
    def get_supported_intents(self) -> List[IntentType]:
        """Get list of supported intent types."""
        pass


class KnowledgeBaseService(ABC):
    """Abstract interface for knowledge base operations."""
    
    @abstractmethod
    async def search_schemes(self, query: str, language: LanguageCode, 
                           limit: int = 10) -> List[GovernmentScheme]:
        """Search government schemes."""
        pass
    
    @abstractmethod
    async def search_jobs(self, query: str, language: LanguageCode, 
                        limit: int = 10) -> List[JobOpportunity]:
        """Search job opportunities."""
        pass
    
    @abstractmethod
    async def search_education(self, query: str, language: LanguageCode, 
                             limit: int = 10) -> List[EducationProgram]:
        """Search education programs."""
        pass
    
    @abstractmethod
    async def search_skills(self, query: str, language: LanguageCode, 
                          limit: int = 10) -> List[SkillProgram]:
        """Search skill programs."""
        pass
    
    @abstractmethod
    async def get_by_id(self, entity_id: str, entity_type: str) -> Optional[Any]:
        """Get entity by ID and type."""
        pass
    
    @abstractmethod
    async def get_recommendations(self, user_profile: Dict[str, Any], 
                                intent: IntentType, limit: int = 5) -> List[Any]:
        """Get personalized recommendations."""
        pass


class AIReasoningService(ABC):
    """Abstract interface for AI reasoning and response generation."""
    
    @abstractmethod
    async def generate_response(self, query: ProcessedQuery, 
                              knowledge_results: List[Any],
                              context: Optional[ConversationContext] = None) -> AIResponse:
        """
        Generate AI response based on query and knowledge.
        
        Args:
            query: Processed user query
            knowledge_results: Relevant knowledge base results
            context: Optional conversation context
            
        Returns:
            AI-generated response
        """
        pass
    
    @abstractmethod
    async def generate_follow_up_questions(self, response: AIResponse, 
                                         context: ConversationContext) -> List[str]:
        """Generate relevant follow-up questions."""
        pass
    
    @abstractmethod
    async def summarize_conversation(self, context: ConversationContext) -> str:
        """Summarize conversation history."""
        pass


class CacheService(ABC):
    """Abstract interface for caching operations."""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        pass
    
    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with optional TTL."""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        pass
    
    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        pass
    
    @abstractmethod
    async def clear_pattern(self, pattern: str) -> int:
        """Clear keys matching pattern."""
        pass


class AudioProcessingService(ABC):
    """Abstract interface for audio processing operations."""
    
    @abstractmethod
    async def validate_audio(self, audio_data: bytes) -> bool:
        """Validate audio format and quality."""
        pass
    
    @abstractmethod
    async def convert_audio_format(self, audio_data: bytes, 
                                 target_format: str = "wav") -> bytes:
        """Convert audio to target format."""
        pass
    
    @abstractmethod
    async def enhance_audio_quality(self, audio_data: bytes) -> bytes:
        """Enhance audio quality (noise reduction, normalization)."""
        pass
    
    @abstractmethod
    def get_audio_info(self, audio_data: bytes) -> Dict[str, Any]:
        """Get audio metadata (duration, sample rate, etc.)."""
        pass


class ConversationManager(ABC):
    """Abstract interface for conversation management."""
    
    @abstractmethod
    async def create_session(self, user_id: Optional[str] = None) -> str:
        """Create new conversation session."""
        pass
    
    @abstractmethod
    async def get_context(self, session_id: str) -> Optional[ConversationContext]:
        """Get conversation context."""
        pass
    
    @abstractmethod
    async def update_context(self, session_id: str, 
                           context: ConversationContext) -> bool:
        """Update conversation context."""
        pass
    
    @abstractmethod
    async def add_interaction(self, session_id: str, query: str, 
                            response: str) -> bool:
        """Add interaction to conversation history."""
        pass
    
    @abstractmethod
    async def end_session(self, session_id: str) -> bool:
        """End conversation session."""
        pass


class ErrorHandler(ABC):
    """Abstract interface for error handling."""
    
    @abstractmethod
    async def handle_speech_error(self, error: Exception, 
                                context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle speech processing errors."""
        pass
    
    @abstractmethod
    async def handle_ai_error(self, error: Exception, 
                            context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle AI service errors."""
        pass
    
    @abstractmethod
    async def handle_knowledge_error(self, error: Exception, 
                                   context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle knowledge base errors."""
        pass
    
    @abstractmethod
    def get_user_friendly_message(self, error: Exception, 
                                language: LanguageCode) -> str:
        """Get user-friendly error message."""
        pass


class MetricsCollector(ABC):
    """Abstract interface for metrics collection."""
    
    @abstractmethod
    async def record_request(self, request_type: str, duration: float, 
                           success: bool, **metadata):
        """Record API request metrics."""
        pass
    
    @abstractmethod
    async def record_speech_processing(self, operation: str, duration: float, 
                                     audio_duration: float, success: bool):
        """Record speech processing metrics."""
        pass
    
    @abstractmethod
    async def record_ai_interaction(self, model: str, tokens_used: int, 
                                  duration: float, success: bool):
        """Record AI service interaction metrics."""
        pass
    
    @abstractmethod
    async def get_metrics_summary(self, time_range: str) -> Dict[str, Any]:
        """Get metrics summary for time range."""
        pass


class ServiceRegistry(ABC):
    """Abstract interface for service discovery and registration."""
    
    @abstractmethod
    def register_service(self, name: str, instance: Any, 
                        metadata: Optional[Dict[str, Any]] = None):
        """Register a service instance."""
        pass
    
    @abstractmethod
    def get_service(self, name: str) -> Optional[Any]:
        """Get service instance by name."""
        pass
    
    @abstractmethod
    def list_services(self) -> Dict[str, Any]:
        """List all registered services."""
        pass
    
    @abstractmethod
    def health_check(self, service_name: str) -> bool:
        """Check if service is healthy."""
        pass