"""Main orchestration service for coordinating voice processing flow.

This service coordinates the entire voice processing pipeline:
1. Speech-to-text conversion
2. Language detection
3. Intent classification
4. Knowledge retrieval
5. AI reasoning and response generation
6. Text-to-speech conversion

Features:
- Request routing and response assembly
- Circuit breaker pattern for external service calls
- Graceful degradation when components fail
- Conversation context management
- Performance monitoring and logging
"""

import asyncio
import logging
import time
from typing import Optional, Dict, Any, Tuple
from datetime import datetime
from enum import Enum

from gramsathi_ai.models.query import (
    UserQuery,
    ProcessedQuery,
    AIResponse,
    ConversationContext,
    UserPreferences,
    ErrorResponse,
    QueryAnalytics,
    Entity
)
from gramsathi_ai.models.base import LanguageCode, IntentType, ConversationState
from gramsathi_ai.core.config import get_config
from gramsathi_ai.core.exceptions import (
    SpeechProcessingError,
    LanguageDetectionError,
    IntentClassificationError,
    ServiceUnavailableError,
    OrchestrationError
)
from gramsathi_ai.core.metrics import get_metrics
from gramsathi_ai.core.logging import get_logger

logger = get_logger(__name__)
metrics = get_metrics()


class ComponentStatus(Enum):
    """Status of individual components."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"


class CircuitBreakerState(Enum):
    """Circuit breaker states for external service calls."""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Service unavailable, fail fast
    HALF_OPEN = "half_open"  # Testing if service recovered


class CircuitBreaker:
    """Circuit breaker for external service calls."""
    
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None
        self.state = CircuitBreakerState.CLOSED
    
    def record_success(self):
        """Record successful call."""
        self.failure_count = 0
        self.state = CircuitBreakerState.CLOSED
    
    def record_failure(self):
        """Record failed call."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitBreakerState.OPEN
            logger.warning(f"Circuit breaker opened after {self.failure_count} failures")
    
    def can_attempt(self) -> bool:
        """Check if call can be attempted."""
        if self.state == CircuitBreakerState.CLOSED:
            return True
        
        if self.state == CircuitBreakerState.OPEN:
            # Check if timeout has passed
            if self.last_failure_time and (time.time() - self.last_failure_time) > self.timeout:
                self.state = CircuitBreakerState.HALF_OPEN
                logger.info("Circuit breaker entering half-open state")
                return True
            return False
        
        # HALF_OPEN state - allow one attempt
        return True


class OrchestrationService:
    """Main orchestration service coordinating the voice processing flow."""
    
    def __init__(self):
        """Initialize orchestration service."""
        self.config = get_config()
        
        # Component instances (lazy loaded)
        self._stt_service = None
        self._tts_service = None
        self._language_detector = None
        self._intent_classifier = None
        self._ai_reasoner = None
        self._conversation_service = None
        
        # Circuit breakers for each component
        self.circuit_breakers = {
            'stt': CircuitBreaker(),
            'tts': CircuitBreaker(),
            'language': CircuitBreaker(),
            'intent': CircuitBreaker(),
            'ai': CircuitBreaker()
        }
        
        # Component status tracking
        self.component_status: Dict[str, ComponentStatus] = {
            'stt': ComponentStatus.HEALTHY,
            'tts': ComponentStatus.HEALTHY,
            'language': ComponentStatus.HEALTHY,
            'intent': ComponentStatus.HEALTHY,
            'ai': ComponentStatus.HEALTHY
        }
        
        # Session contexts
        self.session_contexts: Dict[str, ConversationContext] = {}
        
        logger.info("Orchestration service initialized")
    
    @property
    def stt_service(self):
        """Lazy load speech-to-text service."""
        if self._stt_service is None:
            from gramsathi_ai.services.speech_to_text import get_speech_to_text_service
            self._stt_service = get_speech_to_text_service()
        return self._stt_service
    
    @property
    def tts_service(self):
        """Lazy load text-to-speech service."""
        if self._tts_service is None:
            from gramsathi_ai.services.text_to_speech import get_text_to_speech_service
            self._tts_service = get_text_to_speech_service()
        return self._tts_service
    
    @property
    def language_detector(self):
        """Lazy load language detection service."""
        if self._language_detector is None:
            from gramsathi_ai.services.language_detection import get_language_detection_service
            self._language_detector = get_language_detection_service()
        return self._language_detector
    
    @property
    def intent_classifier(self):
        """Lazy load intent classification service."""
        if self._intent_classifier is None:
            from gramsathi_ai.services.intent_classification import get_intent_classification_service
            self._intent_classifier = get_intent_classification_service()
        return self._intent_classifier
    
    @property
    def ai_reasoner(self):
        """Lazy load AI reasoning service."""
        if self._ai_reasoner is None:
            from gramsathi_ai.services.ai_reasoning import get_ai_reasoning_service
            self._ai_reasoner = get_ai_reasoning_service()
        return self._ai_reasoner
    
    @property
    def conversation_service(self):
        """Lazy load conversation service."""
        if self._conversation_service is None:
            from gramsathi_ai.services.conversation import get_conversation_manager
            self._conversation_service = get_conversation_manager()
        return self._conversation_service
    
    def get_or_create_context(self, session_id: str) -> ConversationContext:
        """Get or create conversation context for session."""
        if session_id not in self.session_contexts:
            self.session_contexts[session_id] = ConversationContext(
                session_id=session_id,
                user_preferences=UserPreferences()
            )
        return self.session_contexts[session_id]
    
    async def process_voice_query(self, user_query: UserQuery) -> AIResponse:
        """
        Process voice query through complete pipeline.
        
        Args:
            user_query: User query with audio data
            
        Returns:
            AIResponse with transcription, response text, and audio
            
        Raises:
            OrchestrationError: If processing fails
        """
        start_time = time.time()
        analytics = QueryAnalytics(
            query_id=user_query.id,
            processing_stages={},
            total_processing_time=0.0,
            success=False
        )
        
        try:
            logger.info(f"Processing voice query: {user_query.id}")
            
            # Step 1: Speech-to-text conversion
            transcribed_text, stt_time = await self._execute_with_circuit_breaker(
                'stt',
                self._transcribe_audio,
                user_query.audio_data,
                user_query.language
            )
            analytics.processing_stages['stt'] = stt_time
            logger.info(f"Transcribed text: {transcribed_text[:100]}...")
            
            # Step 2: Process text query
            response = await self._process_text_query_internal(
                user_query,
                transcribed_text,
                analytics
            )
            
            analytics.total_processing_time = time.time() - start_time
            analytics.success = True
            logger.info(f"Voice query processed successfully in {analytics.total_processing_time:.2f}s")
            
            return response
            
        except Exception as e:
            analytics.total_processing_time = time.time() - start_time
            analytics.error_details = str(e)
            logger.error(f"Voice query processing failed: {e}", exc_info=True)
            
            # Return error response
            return await self._create_error_response(
                user_query,
                e,
                analytics
            )
    
    async def process_text_query(self, user_query: UserQuery) -> AIResponse:
        """
        Process text query through pipeline.
        
        Args:
            user_query: User query with text input
            
        Returns:
            AIResponse with response text and audio
            
        Raises:
            OrchestrationError: If processing fails
        """
        start_time = time.time()
        analytics = QueryAnalytics(
            query_id=user_query.id,
            processing_stages={},
            total_processing_time=0.0,
            success=False
        )
        
        try:
            logger.info(f"Processing text query: {user_query.id}")
            
            response = await self._process_text_query_internal(
                user_query,
                user_query.text_input,
                analytics
            )
            
            analytics.total_processing_time = time.time() - start_time
            analytics.success = True
            logger.info(f"Text query processed successfully in {analytics.total_processing_time:.2f}s")
            
            return response
            
        except Exception as e:
            analytics.total_processing_time = time.time() - start_time
            analytics.error_details = str(e)
            logger.error(f"Text query processing failed: {e}", exc_info=True)
            
            return await self._create_error_response(
                user_query,
                e,
                analytics
            )
    
    async def process_text_query_without_audio(self, user_query: UserQuery) -> AIResponse:
        """
        Process text query through pipeline without audio output.
        
        This method is designed for pure text-based interaction when audio
        components are unavailable or not desired. It skips TTS conversion
        to ensure the system remains functional even when audio services fail.
        
        Args:
            user_query: User query with text input
            
        Returns:
            AIResponse with response text (no audio)
            
        Raises:
            OrchestrationError: If processing fails
        """
        start_time = time.time()
        analytics = QueryAnalytics(
            query_id=user_query.id,
            processing_stages={},
            total_processing_time=0.0,
            success=False
        )
        
        try:
            logger.info(f"Processing text-only query: {user_query.id}")
            
            text = user_query.text_input
            
            # Step 1: Language detection
            lang_result, lang_time = await self._execute_with_circuit_breaker(
                'language',
                self._detect_language,
                text,
                user_query.language
            )
            detected_language, lang_confidence = lang_result
            analytics.processing_stages['language_detection'] = lang_time
            logger.info(f"Detected language: {detected_language} (confidence: {lang_confidence:.2f})")
            
            # Step 2: Intent classification
            intent_result, intent_time = await self._execute_with_circuit_breaker(
                'intent',
                self._classify_intent,
                text,
                detected_language
            )
            intent, intent_confidence, entities = intent_result
            analytics.processing_stages['intent_classification'] = intent_time
            logger.info(f"Classified intent: {intent} (confidence: {intent_confidence:.2f})")
            
            # Step 3: Get or create conversation context
            context = self.get_or_create_context(user_query.session_id)
            context.add_query(text)
            
            # Update context with detected language
            if not context.user_preferences.preferred_language:
                context.user_preferences.preferred_language = detected_language
            
            # Step 4: Create processed query
            processed_query = ProcessedQuery(
                original_query_id=user_query.id,
                transcribed_text=text,
                detected_language=detected_language,
                language_confidence=lang_confidence,
                intent=intent,
                intent_confidence=intent_confidence,
                entities=entities,
                context=context
            )
            
            # Step 5: AI reasoning and response generation
            response, ai_time = await self._execute_with_circuit_breaker(
                'ai',
                self._generate_response,
                processed_query
            )
            analytics.processing_stages['ai_reasoning'] = ai_time
            logger.info(f"Generated response: {response.response_text[:100]}...")
            
            # Skip TTS conversion for text-only mode
            response.audio_url = None
            response.audio_duration = None
            logger.info("Skipping TTS conversion for text-only mode")
            
            # Update response with processing time
            analytics.total_processing_time = time.time() - start_time
            analytics.success = True
            response.processing_time = sum(analytics.processing_stages.values())
            
            logger.info(f"Text-only query processed successfully in {analytics.total_processing_time:.2f}s")
            
            return response
            
        except Exception as e:
            analytics.total_processing_time = time.time() - start_time
            analytics.error_details = str(e)
            logger.error(f"Text-only query processing failed: {e}", exc_info=True)
            
            return await self._create_error_response(
                user_query,
                e,
                analytics
            )
    
    async def _process_text_query_internal(
        self,
        user_query: UserQuery,
        text: str,
        analytics: QueryAnalytics
    ) -> AIResponse:
        """Internal method to process text through the pipeline."""
        
        # Step 1: Language detection
        lang_result, lang_time = await self._execute_with_circuit_breaker(
            'language',
            self._detect_language,
            text,
            user_query.language
        )
        detected_language, lang_confidence = lang_result
        analytics.processing_stages['language_detection'] = lang_time
        logger.info(f"Detected language: {detected_language} (confidence: {lang_confidence:.2f})")
        
        # Step 2: Intent classification
        intent_result, intent_time = await self._execute_with_circuit_breaker(
            'intent',
            self._classify_intent,
            text,
            detected_language
        )
        intent, intent_confidence, entities = intent_result
        analytics.processing_stages['intent_classification'] = intent_time
        logger.info(f"Classified intent: {intent} (confidence: {intent_confidence:.2f})")
        
        # Step 3: Get or create conversation context
        context = self.get_or_create_context(user_query.session_id)
        context.add_query(text)
        
        # Update context with detected language
        if not context.user_preferences.preferred_language:
            context.user_preferences.preferred_language = detected_language
        
        # Step 4: Create processed query
        processed_query = ProcessedQuery(
            original_query_id=user_query.id,
            transcribed_text=text,
            detected_language=detected_language,
            language_confidence=lang_confidence,
            intent=intent,
            intent_confidence=intent_confidence,
            entities=entities,
            context=context
        )
        
        # Step 5: AI reasoning and response generation
        response, ai_time = await self._execute_with_circuit_breaker(
            'ai',
            self._generate_response,
            processed_query
        )
        analytics.processing_stages['ai_reasoning'] = ai_time
        logger.info(f"Generated response: {response.response_text[:100]}...")
        
        # Step 6: Text-to-speech conversion (with graceful degradation)
        try:
            audio_result, tts_time = await self._execute_with_circuit_breaker(
                'tts',
                self._synthesize_speech,
                response.response_text,
                detected_language
            )
            audio_url, audio_duration = audio_result
            analytics.processing_stages['tts'] = tts_time
            response.audio_url = audio_url
            response.audio_duration = audio_duration
            logger.info(f"Synthesized speech: {audio_url}")
        except Exception as e:
            logger.warning(f"TTS failed, continuing without audio: {e}")
            # Graceful degradation - continue without audio
        
        # Update response with processing time
        response.processing_time = sum(analytics.processing_stages.values())
        
        return response
    
    async def _execute_with_circuit_breaker(
        self,
        component: str,
        func,
        *args,
        **kwargs
    ) -> Tuple[Any, float]:
        """
        Execute function with circuit breaker pattern.
        
        Args:
            component: Component name for circuit breaker
            func: Async function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Tuple of (result, execution_time)
            
        Raises:
            ServiceUnavailableError: If circuit breaker is open
        """
        breaker = self.circuit_breakers[component]
        
        if not breaker.can_attempt():
            self.component_status[component] = ComponentStatus.FAILED
            raise ServiceUnavailableError(
                f"{component} service unavailable (circuit breaker open)"
            )
        
        start_time = time.time()
        
        try:
            result = await func(*args, **kwargs)
            execution_time = time.time() - start_time
            
            breaker.record_success()
            self.component_status[component] = ComponentStatus.HEALTHY
            
            return result, execution_time
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            breaker.record_failure()
            self.component_status[component] = ComponentStatus.DEGRADED
            
            logger.error(f"{component} service error: {e}")
            raise
    
    async def _transcribe_audio(
        self,
        audio_data: bytes,
        language_hint: Optional[LanguageCode]
    ) -> str:
        """Transcribe audio to text."""
        try:
            text = await self.stt_service.transcribe_audio(
                audio_data,
                language=language_hint
            )
            return text
        except Exception as e:
            logger.error(f"Speech-to-text failed: {e}")
            raise SpeechProcessingError(f"Failed to transcribe audio: {e}")
    
    async def _detect_language(
        self,
        text: str,
        language_hint: Optional[LanguageCode]
    ) -> Tuple[LanguageCode, float]:
        """Detect language from text."""
        try:
            if language_hint:
                # Use hint if provided
                return (language_hint, 1.0)
            
            language, confidence = await self.language_detector.detect_language(text)
            return (language, confidence)
        except Exception as e:
            logger.error(f"Language detection failed: {e}")
            # Fallback to Hindi
            return (LanguageCode.HINDI, 0.5)
    
    async def _classify_intent(
        self,
        text: str,
        language: LanguageCode
    ) -> Tuple[IntentType, float, list]:
        """Classify intent from text."""
        try:
            intent, confidence, scores = await self.intent_classifier.classify_intent(
                text,
                language=language
            )
            return (intent, confidence, [])
        except Exception as e:
            logger.error(f"Intent classification failed: {e}")
            # Fallback to general intent
            return (IntentType.GENERAL, 0.5, [])
    
    async def _generate_response(
        self,
        processed_query: ProcessedQuery
    ) -> AIResponse:
        """Generate AI response."""
        try:
            response = await self.ai_reasoner.generate_response(processed_query)
            return response
        except Exception as e:
            logger.error(f"AI reasoning failed: {e}")
            raise OrchestrationError(f"Failed to generate response: {e}")
    
    async def _synthesize_speech(
        self,
        text: str,
        language: LanguageCode
    ) -> Tuple[str, float]:
        """Synthesize speech from text."""
        try:
            audio_data = await self.tts_service.synthesize_speech(
                text,
                language=language
            )
            duration = self.tts_service.estimate_duration(text)
            
            # In a real implementation, save audio_data to storage and return URL
            # For now, return a placeholder URL
            # Handle both LanguageCode enum and string
            lang_value = language.value if hasattr(language, 'value') else language
            audio_url = f"/audio/{lang_value}/{hash(text)}.mp3"
            
            return (audio_url, duration)
        except Exception as e:
            logger.error(f"Text-to-speech failed: {e}")
            raise SpeechProcessingError(f"Failed to synthesize speech: {e}")
    
    async def _create_error_response(
        self,
        user_query: UserQuery,
        error: Exception,
        analytics: QueryAnalytics
    ) -> AIResponse:
        """Create error response for failed processing."""
        
        # Determine language for error message
        language = user_query.language or LanguageCode.HINDI
        
        # Create user-friendly error messages
        error_messages = {
            LanguageCode.TELUGU: "క్షమించండి, మీ ప్రశ్నను ప్రాసెస్ చేయడంలో సమస్య ఎదురైంది. దయచేసి మళ్లీ ప్రయత్నించండి.",
            LanguageCode.HINDI: "क्षमा करें, आपके प्रश्न को संसाधित करने में समस्या हुई। कृपया पुनः प्रयास करें।"
        }
        
        response_text = error_messages.get(language, error_messages[LanguageCode.HINDI])
        
        # Add specific error guidance
        if isinstance(error, SpeechProcessingError):
            if language == LanguageCode.TELUGU:
                response_text += " ఆడియో నాణ్యత సమస్య ఉండవచ్చు. దయచేసి స్పష్టంగా మాట్లాడండి."
            else:
                response_text += " ऑडियो गुणवत्ता में समस्या हो सकती है। कृपया स्पष्ट रूप से बोलें।"
        elif isinstance(error, ServiceUnavailableError):
            if language == LanguageCode.TELUGU:
                response_text += " సేవ తాత్కాలికంగా అందుబాటులో లేదు. కొన్ని నిమిషాల తర్వాత ప్రయత్నించండి."
            else:
                response_text += " सेवा अस्थायी रूप से अनुपलब्ध है। कुछ मिनटों में पुनः प्रयास करें।"
        
        return AIResponse(
            query_id=user_query.id,
            response_text=response_text,
            language=language,
            follow_up_questions=[],
            sources=[],
            confidence=0.0,
            processing_time=analytics.total_processing_time
        )
    
    async def get_health_status(self) -> Dict[str, Any]:
        """Get health status of all components."""
        return {
            "status": "healthy" if all(
                status == ComponentStatus.HEALTHY 
                for status in self.component_status.values()
            ) else "degraded",
            "components": {
                name: status.value 
                for name, status in self.component_status.items()
            },
            "circuit_breakers": {
                name: breaker.state.value 
                for name, breaker in self.circuit_breakers.items()
            },
            "active_sessions": len(self.session_contexts)
        }


# Singleton instance
_orchestration_service: Optional[OrchestrationService] = None


def get_orchestration_service() -> OrchestrationService:
    """Get singleton orchestration service instance."""
    global _orchestration_service
    if _orchestration_service is None:
        _orchestration_service = OrchestrationService()
    return _orchestration_service
