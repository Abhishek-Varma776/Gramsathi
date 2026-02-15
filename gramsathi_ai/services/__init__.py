"""Service layer components for external integrations."""

from .speech_to_text import (
    SpeechToTextServiceWithFallback,
    GoogleSpeechToTextService,
    AzureSpeechToTextService,
    create_speech_to_text_service
)
from .language_detection import (
    StatisticalLanguageDetector,
    LanguageDetectionServiceWithCache,
    create_language_detection_service
)
from .cache import (
    InMemoryCacheService,
    RedisCacheService,
    create_cache_service
)
from .database import (
    DatabaseService,
    get_database_service
)

__all__ = [
    'SpeechToTextServiceWithFallback',
    'GoogleSpeechToTextService', 
    'AzureSpeechToTextService',
    'create_speech_to_text_service',
    'StatisticalLanguageDetector',
    'LanguageDetectionServiceWithCache',
    'create_language_detection_service',
    'InMemoryCacheService',
    'RedisCacheService',
    'create_cache_service',
    'DatabaseService',
    'get_database_service'
]