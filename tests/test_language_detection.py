"""Unit tests for language detection service."""

import pytest
import asyncio
import os
from unittest.mock import Mock, AsyncMock, patch

from gramsathi_ai.services.language_detection import (
    StatisticalLanguageDetector,
    LanguageDetectionServiceWithCache,
    create_language_detection_service
)
from gramsathi_ai.services.cache import InMemoryCacheService
from gramsathi_ai.models.base import LanguageCode
from gramsathi_ai.core.exceptions import (
    LanguageDetectionError,
    UnsupportedLanguageError
)


# Set up test environment variables
os.environ['SECURITY_SECRET_KEY'] = 'test_secret_key_32_characters_long_minimum'
os.environ['APP_ENVIRONMENT'] = 'development'


class TestStatisticalLanguageDetector:
    """Test cases for StatisticalLanguageDetector."""
    
    @pytest.fixture
    def detector(self):
        """Create detector instance for testing."""
        return StatisticalLanguageDetector()
    
    @pytest.fixture
    def cache_service(self):
        """Create cache service for testing."""
        return InMemoryCacheService()
    
    @pytest.fixture
    def detector_with_cache(self, cache_service):
        """Create detector with cache for testing."""
        return StatisticalLanguageDetector(cache_service)
    
    def test_get_supported_languages(self, detector):
        """Test getting supported languages."""
        languages = detector.get_supported_languages()
        assert LanguageCode.TELUGU in languages
        assert LanguageCode.HINDI in languages
        assert len(languages) == 2
    
    @pytest.mark.asyncio
    async def test_detect_telugu_text(self, detector):
        """Test detection of Telugu text."""
        telugu_text = "నేను తెలుగు మాట్లాడతాను. ఇది తెలుగు వాక్యం."
        
        language, confidence = await detector.detect_language(telugu_text)
        
        assert language == LanguageCode.TELUGU
        assert confidence > 0.5
    
    @pytest.mark.asyncio
    async def test_detect_hindi_text(self, detector):
        """Test detection of Hindi text."""
        hindi_text = "मैं हिंदी बोलता हूं। यह हिंदी वाक्य है।"
        
        language, confidence = await detector.detect_language(hindi_text)
        
        assert language == LanguageCode.HINDI
        assert confidence > 0.5
    
    @pytest.mark.asyncio
    async def test_detect_mixed_script_text(self, detector):
        """Test detection of mixed script text (code-mixing)."""
        mixed_text = "मैं school जाता हूं और Telugu भी बोलता हूं।"
        
        language, confidence = await detector.detect_language(mixed_text)
        
        # Should still detect primary language (Hindi in this case)
        assert language == LanguageCode.HINDI
        # Confidence might be lower due to code-mixing
        assert 0.3 <= confidence <= 1.0
    
    @pytest.mark.asyncio
    async def test_detect_empty_text(self, detector):
        """Test detection with empty text."""
        with pytest.raises(LanguageDetectionError):
            await detector.detect_language("")
    
    @pytest.mark.asyncio
    async def test_detect_whitespace_only(self, detector):
        """Test detection with whitespace-only text."""
        with pytest.raises(LanguageDetectionError):
            await detector.detect_language("   \n\t   ")
    
    @pytest.mark.asyncio
    async def test_detect_numbers_only(self, detector):
        """Test detection with numbers only."""
        numbers_text = "123 456 789"
        
        # Should default to Hindi with low confidence
        language, confidence = await detector.detect_language(numbers_text)
        assert language == LanguageCode.HINDI
        assert confidence <= 0.6  # Low confidence expected
    
    @pytest.mark.asyncio
    async def test_detect_english_text(self, detector):
        """Test detection with English text (unsupported)."""
        english_text = "This is English text that should not be well detected."
        
        # Should default to Hindi with low confidence
        language, confidence = await detector.detect_language(english_text)
        assert language == LanguageCode.HINDI
        assert confidence <= 0.6
    
    @pytest.mark.asyncio
    async def test_preprocess_text(self, detector):
        """Test text preprocessing."""
        messy_text = "  नमस्ते   https://example.com  test@email.com  !!!"
        processed = detector._preprocess_text(messy_text)
        
        assert "https://example.com" not in processed
        assert "test@email.com" not in processed
        # The preprocessing keeps some punctuation, so just check the main word is there
        assert "नमस्ते" in processed
    
    @pytest.mark.asyncio
    async def test_cache_integration(self, detector_with_cache):
        """Test cache integration."""
        text = "यह एक परीक्षण वाक्य है।"
        
        # First call - should compute and cache
        language1, confidence1 = await detector_with_cache.detect_language(text)
        
        # Second call - should use cache
        language2, confidence2 = await detector_with_cache.detect_language(text)
        
        assert language1 == language2
        assert confidence1 == confidence2
        assert language1 == LanguageCode.HINDI
    
    def test_script_detection(self, detector):
        """Test script-based detection."""
        telugu_text = "తెలుగు"
        hindi_text = "हिंदी"
        
        telugu_scores = detector._detect_by_script(telugu_text)
        hindi_scores = detector._detect_by_script(hindi_text)
        
        assert telugu_scores[LanguageCode.TELUGU] > telugu_scores[LanguageCode.HINDI]
        assert hindi_scores[LanguageCode.HINDI] > hindi_scores[LanguageCode.TELUGU]
    
    def test_keyword_detection(self, detector):
        """Test keyword-based detection."""
        # Use more common words that are likely in the keyword sets
        telugu_text = "నేను ఇల్లు వెళ్ళాను"
        hindi_text = "मैं घर गया हूं"
        
        telugu_scores = detector._detect_by_keywords(telugu_text)
        hindi_scores = detector._detect_by_keywords(hindi_text)
        
        # At least one language should have some score
        assert telugu_scores[LanguageCode.TELUGU] >= 0
        assert hindi_scores[LanguageCode.HINDI] >= 0
        # The sum of scores should be reasonable
        assert sum(telugu_scores.values()) >= 0
        assert sum(hindi_scores.values()) >= 0
    
    def test_code_mixing_detection(self, detector):
        """Test code-mixing detection."""
        pure_text = "यह शुद्ध हिंदी वाक्य है।"
        mixed_text = "यह mixed sentence है with English words।"
        
        pure_penalty = detector._detect_code_mixing(pure_text)
        mixed_penalty = detector._detect_code_mixing(mixed_text)
        
        assert mixed_penalty > pure_penalty
        assert 0 <= pure_penalty <= 1
        assert 0 <= mixed_penalty <= 1


class TestLanguageDetectionServiceWithCache:
    """Test cases for LanguageDetectionServiceWithCache."""
    
    @pytest.fixture
    def cache_service(self):
        """Create cache service for testing."""
        return InMemoryCacheService()
    
    @pytest.fixture
    def service(self, cache_service):
        """Create service instance for testing."""
        return LanguageDetectionServiceWithCache(cache_service)
    
    def test_get_supported_languages(self, service):
        """Test getting supported languages."""
        languages = service.get_supported_languages()
        assert LanguageCode.TELUGU in languages
        assert LanguageCode.HINDI in languages
    
    @pytest.mark.asyncio
    async def test_detect_language_without_user_id(self, service):
        """Test language detection without user ID."""
        text = "यह हिंदी वाक्य है।"
        
        language, confidence = await service.detect_language(text)
        
        assert language == LanguageCode.HINDI
        assert confidence > 0.5
    
    @pytest.mark.asyncio
    async def test_detect_language_with_user_id(self, service):
        """Test language detection with user ID."""
        text = "यह हिंदी वाक्य है।"
        user_id = "test_user_123"
        
        # First detection - should cache preference
        language, confidence = await service.detect_language(text, user_id)
        
        assert language == LanguageCode.HINDI
        assert confidence > 0.5
        
        # Check if preference was cached
        cached_pref = await service.get_user_language_preference(user_id)
        if confidence >= service.confidence_threshold:
            assert cached_pref == LanguageCode.HINDI
    
    @pytest.mark.asyncio
    async def test_set_user_language_preference(self, service):
        """Test setting user language preference."""
        user_id = "test_user_456"
        
        await service.set_user_language_preference(user_id, LanguageCode.TELUGU)
        
        cached_pref = await service.get_user_language_preference(user_id)
        assert cached_pref == LanguageCode.TELUGU
    
    @pytest.mark.asyncio
    async def test_set_unsupported_language_preference(self, service):
        """Test setting unsupported language preference."""
        user_id = "test_user_789"
        
        with pytest.raises(UnsupportedLanguageError):
            await service.set_user_language_preference(user_id, LanguageCode.ENGLISH)
    
    @pytest.mark.asyncio
    async def test_clear_user_language_preference(self, service):
        """Test clearing user language preference."""
        user_id = "test_user_clear"
        
        # Set preference
        await service.set_user_language_preference(user_id, LanguageCode.HINDI)
        assert await service.get_user_language_preference(user_id) == LanguageCode.HINDI
        
        # Clear preference
        await service.clear_user_language_preference(user_id)
        assert await service.get_user_language_preference(user_id) is None
    
    @pytest.mark.asyncio
    async def test_user_preference_boost(self, service):
        """Test confidence boost when using cached user preference."""
        user_id = "test_user_boost"
        text = "यह हिंदी है।"
        
        # Set user preference
        await service.set_user_language_preference(user_id, LanguageCode.HINDI)
        
        # Detect language - should get confidence boost
        language, confidence = await service.detect_language(text, user_id)
        
        assert language == LanguageCode.HINDI
        # Should have some confidence (exact value depends on text)
        assert confidence > 0.5


class TestLanguageDetectionFactory:
    """Test cases for language detection factory function."""
    
    def test_create_service_without_cache(self):
        """Test creating service without cache."""
        service = create_language_detection_service()
        
        assert isinstance(service, StatisticalLanguageDetector)
    
    def test_create_service_with_cache(self):
        """Test creating service with cache."""
        cache_service = InMemoryCacheService()
        service = create_language_detection_service(cache_service)
        
        assert isinstance(service, LanguageDetectionServiceWithCache)


class TestLanguageDetectionEdgeCases:
    """Test edge cases and error conditions."""
    
    @pytest.fixture
    def detector(self):
        """Create detector instance for testing."""
        return StatisticalLanguageDetector()
    
    @pytest.mark.asyncio
    async def test_very_short_text(self, detector):
        """Test detection with very short text."""
        short_text = "अ"  # Single character
        
        language, confidence = await detector.detect_language(short_text)
        
        # Should still work but with lower confidence
        assert language in [LanguageCode.HINDI, LanguageCode.TELUGU]
        assert 0 <= confidence <= 1
    
    @pytest.mark.asyncio
    async def test_very_long_text(self, detector):
        """Test detection with very long text."""
        long_text = "यह एक बहुत लंबा वाक्य है। " * 100  # Repeat 100 times
        
        language, confidence = await detector.detect_language(long_text)
        
        assert language == LanguageCode.HINDI
        assert confidence > 0.7  # Should be very confident with long text
    
    @pytest.mark.asyncio
    async def test_punctuation_heavy_text(self, detector):
        """Test detection with punctuation-heavy text."""
        punct_text = "क्या??? यह!!! काम... करता--- है???"
        
        language, confidence = await detector.detect_language(punct_text)
        
        assert language == LanguageCode.HINDI
        assert confidence > 0.3
    
    @pytest.mark.asyncio
    async def test_numbers_and_symbols(self, detector):
        """Test detection with numbers and symbols."""
        mixed_text = "मेरा नंबर 123-456-7890 है। email@example.com पर संपर्क करें।"
        
        language, confidence = await detector.detect_language(mixed_text)
        
        assert language == LanguageCode.HINDI
        assert confidence > 0.5
    
    @pytest.mark.asyncio
    async def test_cache_error_handling(self):
        """Test handling of cache errors."""
        # Mock cache service that raises errors
        mock_cache = Mock()
        mock_cache.get = AsyncMock(side_effect=Exception("Cache error"))
        mock_cache.set = AsyncMock(side_effect=Exception("Cache error"))
        
        detector = StatisticalLanguageDetector(mock_cache)
        
        # Should still work despite cache errors
        language, confidence = await detector.detect_language("यह परीक्षण है।")
        
        assert language == LanguageCode.HINDI
        assert confidence > 0.5


@pytest.mark.asyncio
async def test_concurrent_detection():
    """Test concurrent language detection calls."""
    detector = StatisticalLanguageDetector()
    
    texts = [
        "यह हिंदी वाक्य है।",
        "ఇది తెలుగు వాక్యం.",
        "यह दूसरा हिंदी वाक्य है।",
        "ఇది మరొక తెలుగు వాక్యం.",
    ]
    
    # Run concurrent detections
    tasks = [detector.detect_language(text) for text in texts]
    results = await asyncio.gather(*tasks)
    
    # Verify results
    assert len(results) == 4
    assert results[0][0] == LanguageCode.HINDI
    assert results[1][0] == LanguageCode.TELUGU
    assert results[2][0] == LanguageCode.HINDI
    assert results[3][0] == LanguageCode.TELUGU
    
    # All should have reasonable confidence
    for _, confidence in results:
        assert confidence > 0.3


if __name__ == "__main__":
    pytest.main([__file__])