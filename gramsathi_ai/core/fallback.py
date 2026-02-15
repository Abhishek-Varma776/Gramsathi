"""Fallback mechanisms for service failures in GramSathi AI."""

import logging
from typing import Optional, Any, Callable, Dict, List
from abc import ABC, abstractmethod
from enum import Enum

from ..models.base import LanguageCode


logger = logging.getLogger(__name__)


class ServiceType(str, Enum):
    """Types of services that can have fallbacks."""
    SPEECH_TO_TEXT = "speech_to_text"
    TEXT_TO_SPEECH = "text_to_speech"
    LANGUAGE_DETECTION = "language_detection"
    INTENT_CLASSIFICATION = "intent_classification"
    AI_REASONING = "ai_reasoning"
    KNOWLEDGE_BASE = "knowledge_base"
    CACHE = "cache"


class FallbackResult:
    """Result of a fallback operation."""
    
    def __init__(self,
                 success: bool,
                 data: Any = None,
                 fallback_used: Optional[str] = None,
                 error: Optional[Exception] = None):
        self.success = success
        self.data = data
        self.fallback_used = fallback_used
        self.error = error


class FallbackProvider(ABC):
    """Abstract base class for fallback providers."""
    
    @abstractmethod
    async def execute(self, *args, **kwargs) -> Any:
        """Execute the fallback operation."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if fallback is available."""
        pass


class CachedResponseFallback(FallbackProvider):
    """Fallback to cached responses."""
    
    def __init__(self, cache_service):
        self.cache_service = cache_service
    
    async def execute(self, cache_key: str, *args, **kwargs) -> Any:
        """Retrieve cached response."""
        if not cache_key:
            return None
        
        cached_data = await self.cache_service.get(cache_key)
        if cached_data:
            logger.info(f"Using cached response for key: {cache_key}")
        return cached_data
    
    def is_available(self) -> bool:
        """Check if cache service is available."""
        return self.cache_service is not None


class AlternativeServiceFallback(FallbackProvider):
    """Fallback to alternative service implementation."""
    
    def __init__(self, alternative_service):
        self.alternative_service = alternative_service
    
    async def execute(self, *args, **kwargs) -> Any:
        """Execute using alternative service."""
        logger.info(f"Using alternative service: {type(self.alternative_service).__name__}")
        return await self.alternative_service.process(*args, **kwargs)
    
    def is_available(self) -> bool:
        """Check if alternative service is available."""
        return self.alternative_service is not None


class SimplifiedResponseFallback(FallbackProvider):
    """Fallback to simplified response generation."""
    
    def __init__(self, language: LanguageCode = LanguageCode.ENGLISH):
        self.language = language
    
    async def execute(self, intent: str, *args, **kwargs) -> Any:
        """Generate simplified response based on intent."""
        logger.info(f"Generating simplified response for intent: {intent}")
        
        # Simplified responses by intent and language
        simplified_responses = {
            "scheme": {
                LanguageCode.HINDI: "सरकारी योजनाओं के बारे में जानकारी के लिए, कृपया अपने नजदीकी सरकारी कार्यालय से संपर्क करें या www.india.gov.in पर जाएं।",
                LanguageCode.TELUGU: "ప్రభుత్వ పథకాల గురించి సమాచారం కోసం, దయచేసి మీ సమీప ప్రభుత్వ కార్యాలయాన్ని సంప్రదించండి లేదా www.india.gov.in సందర్శించండి.",
                LanguageCode.ENGLISH: "For information about government schemes, please contact your nearest government office or visit www.india.gov.in."
            },
            "job": {
                LanguageCode.HINDI: "नौकरी के अवसरों के लिए, कृपया रोजगार कार्यालय से संपर्क करें या www.ncs.gov.in पर जाएं।",
                LanguageCode.TELUGU: "ఉద్యోగ అవకాశాల కోసం, దయచేసి ఉపాధి కార్యాలయాన్ని సంప్రదించండి లేదా www.ncs.gov.in సందర్శించండి.",
                LanguageCode.ENGLISH: "For job opportunities, please contact the employment office or visit www.ncs.gov.in."
            },
            "education": {
                LanguageCode.HINDI: "शिक्षा कार्यक्रमों के बारे में जानकारी के लिए, कृपया अपने स्थानीय शिक्षा विभाग से संपर्क करें।",
                LanguageCode.TELUGU: "విద్యా కార్యక్రమాల గురించి సమాచారం కోసం, దయచేసి మీ స్థానిక విద్యా విభాగాన్ని సంప్రదించండి.",
                LanguageCode.ENGLISH: "For information about education programs, please contact your local education department."
            },
            "skill": {
                LanguageCode.HINDI: "कौशल विकास कार्यक्रमों के लिए, कृपया www.nsdcindia.org पर जाएं या अपने नजदीकी कौशल केंद्र से संपर्क करें।",
                LanguageCode.TELUGU: "నైపుణ్య అభివృద్ధి కార్యక్రమాల కోసం, దయచేసి www.nsdcindia.org సందర్శించండి లేదా మీ సమీప నైపుణ్య కేంద్రాన్ని సంప్రదించండి.",
                LanguageCode.ENGLISH: "For skill development programs, please visit www.nsdcindia.org or contact your nearest skill center."
            },
            "general": {
                LanguageCode.HINDI: "अधिक जानकारी के लिए, कृपया अपने स्थानीय सरकारी कार्यालय से संपर्क करें।",
                LanguageCode.TELUGU: "మరింత సమాచారం కోసం, దయచేసి మీ స్థానిక ప్రభుత్వ కార్యాలయాన్ని సంప్రదించండి.",
                LanguageCode.ENGLISH: "For more information, please contact your local government office."
            }
        }
        
        intent_responses = simplified_responses.get(intent, simplified_responses["general"])
        return intent_responses.get(self.language, intent_responses[LanguageCode.ENGLISH])
    
    def is_available(self) -> bool:
        """Simplified responses are always available."""
        return True


class TextModeFallback(FallbackProvider):
    """Fallback to text-based interaction."""
    
    def __init__(self):
        self.enabled = True
    
    async def execute(self, text_response: str, *args, **kwargs) -> Any:
        """Return text response instead of audio."""
        logger.info("Using text mode fallback")
        return {
            "mode": "text",
            "response": text_response,
            "audio_url": None
        }
    
    def is_available(self) -> bool:
        """Text mode is always available."""
        return self.enabled


class FallbackChain:
    """Chain of fallback providers to try in sequence."""
    
    def __init__(self, service_type: ServiceType):
        self.service_type = service_type
        self.fallbacks: List[FallbackProvider] = []
    
    def add_fallback(self, fallback: FallbackProvider) -> 'FallbackChain':
        """Add a fallback provider to the chain."""
        self.fallbacks.append(fallback)
        return self
    
    async def execute(self, primary_func: Callable, *args, **kwargs) -> FallbackResult:
        """Execute primary function with fallback chain."""
        # Try primary function first
        try:
            logger.debug(f"Executing primary function for {self.service_type}")
            result = await primary_func(*args, **kwargs)
            return FallbackResult(success=True, data=result)
        except Exception as primary_error:
            logger.warning(
                f"Primary function failed for {self.service_type}: {primary_error}"
            )
            
            # Try fallbacks in sequence
            for i, fallback in enumerate(self.fallbacks):
                if not fallback.is_available():
                    logger.debug(f"Fallback {i+1} not available, skipping")
                    continue
                
                try:
                    logger.info(
                        f"Trying fallback {i+1}/{len(self.fallbacks)} "
                        f"for {self.service_type}"
                    )
                    result = await fallback.execute(*args, **kwargs)
                    
                    if result is not None:
                        return FallbackResult(
                            success=True,
                            data=result,
                            fallback_used=type(fallback).__name__
                        )
                except Exception as fallback_error:
                    logger.warning(
                        f"Fallback {i+1} failed for {self.service_type}: "
                        f"{fallback_error}"
                    )
                    continue
            
            # All fallbacks failed
            logger.error(f"All fallbacks exhausted for {self.service_type}")
            return FallbackResult(
                success=False,
                error=primary_error
            )


class FallbackManager:
    """Manages fallback chains for different service types."""
    
    def __init__(self):
        self.chains: Dict[ServiceType, FallbackChain] = {}
    
    def register_chain(self, service_type: ServiceType, 
                      chain: FallbackChain) -> None:
        """Register a fallback chain for a service type."""
        self.chains[service_type] = chain
        logger.info(f"Registered fallback chain for {service_type}")
    
    def get_chain(self, service_type: ServiceType) -> Optional[FallbackChain]:
        """Get fallback chain for a service type."""
        return self.chains.get(service_type)
    
    async def execute_with_fallback(self,
                                    service_type: ServiceType,
                                    primary_func: Callable,
                                    *args,
                                    **kwargs) -> FallbackResult:
        """Execute function with registered fallback chain."""
        chain = self.get_chain(service_type)
        
        if chain:
            return await chain.execute(primary_func, *args, **kwargs)
        else:
            # No fallback chain registered, just execute primary
            try:
                result = await primary_func(*args, **kwargs)
                return FallbackResult(success=True, data=result)
            except Exception as e:
                return FallbackResult(success=False, error=e)


# Global fallback manager instance
_fallback_manager = FallbackManager()


def get_fallback_manager() -> FallbackManager:
    """Get the global fallback manager instance."""
    return _fallback_manager


def create_speech_to_text_fallback_chain(
    cache_service=None,
    alternative_service=None
) -> FallbackChain:
    """Create fallback chain for speech-to-text service."""
    chain = FallbackChain(ServiceType.SPEECH_TO_TEXT)
    
    if alternative_service:
        chain.add_fallback(AlternativeServiceFallback(alternative_service))
    
    if cache_service:
        chain.add_fallback(CachedResponseFallback(cache_service))
    
    chain.add_fallback(TextModeFallback())
    
    return chain


def create_text_to_speech_fallback_chain(
    cache_service=None,
    alternative_service=None
) -> FallbackChain:
    """Create fallback chain for text-to-speech service."""
    chain = FallbackChain(ServiceType.TEXT_TO_SPEECH)
    
    if alternative_service:
        chain.add_fallback(AlternativeServiceFallback(alternative_service))
    
    if cache_service:
        chain.add_fallback(CachedResponseFallback(cache_service))
    
    chain.add_fallback(TextModeFallback())
    
    return chain


def create_ai_reasoning_fallback_chain(
    cache_service=None,
    language: LanguageCode = LanguageCode.ENGLISH
) -> FallbackChain:
    """Create fallback chain for AI reasoning service."""
    chain = FallbackChain(ServiceType.AI_REASONING)
    
    if cache_service:
        chain.add_fallback(CachedResponseFallback(cache_service))
    
    chain.add_fallback(SimplifiedResponseFallback(language))
    
    return chain


def create_knowledge_base_fallback_chain(
    cache_service=None
) -> FallbackChain:
    """Create fallback chain for knowledge base service."""
    chain = FallbackChain(ServiceType.KNOWLEDGE_BASE)
    
    if cache_service:
        chain.add_fallback(CachedResponseFallback(cache_service))
    
    return chain
