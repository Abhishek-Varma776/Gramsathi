"""Pytest configuration and fixtures for GramSathi AI tests."""

import asyncio
import pytest
import pytest_asyncio
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock

from gramsathi_ai.core.config import Settings, get_settings
from gramsathi_ai.models.base import LanguageCode, IntentType
from gramsathi_ai.models.query import UserQuery, ProcessedQuery, ConversationContext, UserPreferences


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def test_settings() -> Settings:
    """Test configuration settings."""
    return Settings(
        app={"environment": "test", "debug": True},
        database={"mongodb_url": "mongodb://localhost:27017/test_gramsathi"},
        security={"secret_key": "test_secret_key_32_characters_long"},
        monitoring={"log_level": "DEBUG"}
    )


@pytest.fixture
def mock_speech_service():
    """Mock speech-to-text service."""
    service = AsyncMock()
    service.transcribe_audio.return_value = "मुझे सरकारी योजनाओं के बारे में जानकारी चाहिए"
    service.get_supported_languages.return_value = [LanguageCode.HINDI, LanguageCode.TELUGU]
    return service


@pytest.fixture
def mock_tts_service():
    """Mock text-to-speech service."""
    service = AsyncMock()
    service.synthesize_speech.return_value = b"fake_audio_data"
    service.get_available_voices.return_value = ["hi-IN-SwaraNeural"]
    service.estimate_duration.return_value = 5.0
    return service


@pytest.fixture
def mock_language_detector():
    """Mock language detection service."""
    service = AsyncMock()
    service.detect_language.return_value = (LanguageCode.HINDI, 0.95)
    service.get_supported_languages.return_value = [LanguageCode.HINDI, LanguageCode.TELUGU]
    return service


@pytest.fixture
def mock_intent_classifier():
    """Mock intent classification service."""
    service = AsyncMock()
    service.classify_intent.return_value = (IntentType.SCHEME, 0.85)
    service.get_supported_intents.return_value = list(IntentType)
    return service


@pytest.fixture
def mock_knowledge_base():
    """Mock knowledge base service."""
    service = AsyncMock()
    service.search_schemes.return_value = []
    service.search_jobs.return_value = []
    service.search_education.return_value = []
    service.search_skills.return_value = []
    service.get_by_id.return_value = None
    service.get_recommendations.return_value = []
    return service


@pytest.fixture
def mock_ai_service():
    """Mock AI reasoning service."""
    service = AsyncMock()
    service.generate_response.return_value = MagicMock(
        response_text="यहाँ सरकारी योजनाओं की जानकारी है।",
        language=LanguageCode.HINDI,
        confidence=0.9
    )
    service.generate_follow_up_questions.return_value = ["क्या आपको और जानकारी चाहिए?"]
    service.summarize_conversation.return_value = "उपयोगकर्ता ने सरकारी योजनाओं के बारे में पूछा।"
    return service


@pytest.fixture
def mock_cache_service():
    """Mock cache service."""
    service = AsyncMock()
    service.get.return_value = None
    service.set.return_value = True
    service.delete.return_value = True
    service.exists.return_value = False
    service.clear_pattern.return_value = 0
    return service


@pytest.fixture
def sample_user_query() -> UserQuery:
    """Sample user query for testing."""
    return UserQuery(
        text_input="मुझे सरकारी योजनाओं के बारे में जानकारी चाहिए",
        language=LanguageCode.HINDI,
        session_id="test_session_123"
    )


@pytest.fixture
def sample_processed_query() -> ProcessedQuery:
    """Sample processed query for testing."""
    return ProcessedQuery(
        original_query_id="query_123",
        transcribed_text="मुझे सरकारी योजनाओं के बारे में जानकारी चाहिए",
        detected_language=LanguageCode.HINDI,
        language_confidence=0.95,
        intent=IntentType.SCHEME,
        intent_confidence=0.85,
        entities=[],
        context=ConversationContext(
            session_id="test_session_123",
            user_preferences=UserPreferences(preferred_language=LanguageCode.HINDI)
        )
    )


@pytest.fixture
def sample_conversation_context() -> ConversationContext:
    """Sample conversation context for testing."""
    return ConversationContext(
        session_id="test_session_123",
        previous_queries=["नमस्ते", "मुझे मदद चाहिए"],
        current_topic="government_schemes",
        user_preferences=UserPreferences(
            preferred_language=LanguageCode.HINDI,
            location="Delhi",
            interests=["education", "employment"]
        )
    )


@pytest.fixture
def sample_audio_data() -> bytes:
    """Sample audio data for testing."""
    # This would be actual audio bytes in a real scenario
    return b"fake_audio_data_for_testing"


@pytest.fixture
def telugu_text_samples() -> list[str]:
    """Sample Telugu text for testing."""
    return [
        "నాకు ప్రభుత్వ పథకాల గురించి తెలుసుకోవాలి",
        "ఉద్యోగ అవకాశాల గురించి చెప్పండి",
        "విద్యా కార్యక్రమాలు ఏవైనా ఉన్నాయా?",
        "నైపుణ్య అభివృద్ధి కోర్సులు ఎక్కడ ఉన్నాయి?"
    ]


@pytest.fixture
def hindi_text_samples() -> list[str]:
    """Sample Hindi text for testing."""
    return [
        "मुझे सरकारी योजनाओं के बारे में जानना है",
        "नौकरी के अवसरों के बारे में बताएं",
        "क्या कोई शिक्षा कार्यक्रम उपलब्ध हैं?",
        "कौशल विकास कोर्स कहाँ मिलेंगे?"
    ]


@pytest.fixture
def mixed_language_samples() -> list[str]:
    """Sample mixed language text for testing."""
    return [
        "मुझे government schemes के बारे में जानना है",
        "నాకు job opportunities గురించి చెప్పండి",
        "Education programs के लिए apply कैसे करें?",
        "Skill development కోర్సులు ఎక్కడ ఉన్నాయి?"
    ]


# Property-based testing helpers
@pytest.fixture
def hypothesis_settings():
    """Hypothesis settings for property-based tests."""
    from hypothesis import settings, Verbosity
    return settings(
        max_examples=100,
        verbosity=Verbosity.verbose,
        deadline=None  # Disable deadline for async tests
    )


# FastAPI testing fixtures
@pytest_asyncio.fixture(scope="function")
async def async_client():
    """Create async HTTP client for FastAPI testing."""
    from httpx import AsyncClient
    from gramsathi_ai.api.main import create_app
    
    app = create_app()
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
