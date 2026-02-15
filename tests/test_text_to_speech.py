"""Unit tests for text-to-speech service."""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from io import BytesIO

from gramsathi_ai.services.text_to_speech import (
    GoogleTextToSpeechService,
    AzureTextToSpeechService,
    TextToSpeechServiceWithFallback,
    create_text_to_speech_service
)
from gramsathi_ai.models.base import LanguageCode
from gramsathi_ai.core.exceptions import (
    SynthesisError,
    ConfigurationError,
    UnsupportedLanguageError,
    ServiceUnavailableError
)


@pytest.fixture(autouse=True)
def mock_config():
    """Mock configuration for all tests."""
    with patch('gramsathi_ai.services.text_to_speech.get_config') as mock_get_config, \
         patch('gramsathi_ai.services.text_to_speech.AudioProcessor') as mock_audio_processor, \
         patch('gramsathi_ai.services.text_to_speech.RetryHandler') as mock_retry_handler:
        
        mock_config = Mock()
        
        # Speech config
        mock_config.speech.max_text_length = 5000
        mock_config.speech.google_cloud_project_id = None
        mock_config.speech.google_cloud_credentials_path = None
        mock_config.speech.azure_speech_key = None
        mock_config.speech.azure_speech_region = None
        
        mock_get_config.return_value = mock_config
        
        # Mock audio processor
        mock_audio_processor_instance = Mock()
        mock_audio_processor.return_value = mock_audio_processor_instance
        
        # Mock retry handler
        mock_retry_handler_instance = Mock()
        mock_retry_handler_instance.execute_with_retry = AsyncMock()
        mock_retry_handler.return_value = mock_retry_handler_instance
        
        yield mock_config


class TestBaseTextToSpeechService:
    """Test base text-to-speech service functionality."""
    
    def test_supported_languages(self):
        """Test that supported languages are correctly defined."""
        service = GoogleTextToSpeechService()
        languages = service.get_supported_languages()
        
        assert LanguageCode.TELUGU in languages
        assert LanguageCode.HINDI in languages
        assert len(languages) == 2
    
    def test_language_code_mapping_google(self):
        """Test Google language code mapping."""
        service = GoogleTextToSpeechService()
        
        assert service._map_language_code(LanguageCode.TELUGU) == "te-IN"
        assert service._map_language_code(LanguageCode.HINDI) == "hi-IN"
    
    def test_language_code_mapping_azure(self):
        """Test Azure language code mapping."""
        service = AzureTextToSpeechService()
        
        assert service._map_language_code(LanguageCode.TELUGU) == "te-IN"
        assert service._map_language_code(LanguageCode.HINDI) == "hi-IN"
    
    def test_unsupported_language_error(self):
        """Test error handling for unsupported languages."""
        service = GoogleTextToSpeechService()
        
        with pytest.raises(UnsupportedLanguageError):
            service._get_language_code(LanguageCode.ENGLISH)
    
    def test_estimate_duration(self):
        """Test duration estimation."""
        service = GoogleTextToSpeechService()
        
        # Short text
        short_text = "Hello world"
        duration = service.estimate_duration(short_text)
        assert duration >= 1.0  # Minimum duration
        
        # Longer text
        long_text = "This is a much longer text with many words that should take more time to speak"
        long_duration = service.estimate_duration(long_text)
        assert long_duration > duration
    
    def test_text_validation_empty(self):
        """Test text validation with empty text."""
        service = GoogleTextToSpeechService()
        
        with pytest.raises(SynthesisError) as exc_info:
            service._validate_text("")
        
        assert "Text cannot be empty" in str(exc_info.value)
        
        with pytest.raises(SynthesisError) as exc_info:
            service._validate_text("   ")
        
        assert "Text cannot be empty" in str(exc_info.value)
    
    def test_text_validation_too_long(self, mock_config):
        """Test text validation with text too long."""
        mock_config.speech.max_text_length = 100
        service = GoogleTextToSpeechService()
        
        long_text = "a" * 101  # Exceeds limit
        
        with pytest.raises(SynthesisError) as exc_info:
            service._validate_text(long_text)
        
        assert "Text too long" in str(exc_info.value)
    
    def test_text_cleaning(self):
        """Test text cleaning for synthesis."""
        service = GoogleTextToSpeechService()
        
        # Test abbreviation replacement
        text = "The govt will provide Rs. 1000 to Dr. Smith"
        cleaned = service._clean_text_for_synthesis(text)
        
        assert "government" in cleaned
        assert "Rupees" in cleaned
        assert "Doctor" in cleaned
        
        # Test sentence ending
        text_no_period = "Hello world"
        cleaned = service._clean_text_for_synthesis(text_no_period)
        assert cleaned.endswith(".")
    
    def test_ssml_enhancement(self):
        """Test SSML enhancement for natural speech."""
        service = GoogleTextToSpeechService()
        
        text = "Hello, this is a test. How are you?"
        ssml = service._enhance_text_with_ssml(text, LanguageCode.HINDI)
        
        assert ssml.startswith('<speak')
        assert 'prosody' in ssml
        assert 'break time' in ssml  # Should have pauses
        assert text in ssml or "Hello" in ssml  # Original text should be present
    
    def test_available_voices_google(self):
        """Test available voices for Google service."""
        service = GoogleTextToSpeechService()
        
        hindi_voices = service.get_available_voices(LanguageCode.HINDI)
        assert len(hindi_voices) > 0
        assert any("hi-IN" in voice for voice in hindi_voices)
        
        telugu_voices = service.get_available_voices(LanguageCode.TELUGU)
        assert len(telugu_voices) > 0
        assert any("te-IN" in voice for voice in telugu_voices)
    
    def test_available_voices_azure(self):
        """Test available voices for Azure service."""
        service = AzureTextToSpeechService()
        
        hindi_voices = service.get_available_voices(LanguageCode.HINDI)
        assert len(hindi_voices) > 0
        assert any("hi-IN" in voice for voice in hindi_voices)
        
        telugu_voices = service.get_available_voices(LanguageCode.TELUGU)
        assert len(telugu_voices) > 0
        assert any("te-IN" in voice for voice in telugu_voices)


class TestGoogleTextToSpeechService:
    """Test Google Text-to-Speech service."""
    
    @pytest.fixture
    def service(self):
        """Create Google TTS service for testing."""
        return GoogleTextToSpeechService()
    
    @patch('gramsathi_ai.services.text_to_speech.texttospeech.TextToSpeechClient')
    @pytest.mark.asyncio
    async def test_synthesize_speech_success(self, mock_client_class, service):
        """Test successful speech synthesis."""
        # Mock the client and response
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock audio content (simple WAV header + data)
        mock_audio_content = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00' + b'\x00\x00' * 1000
        
        mock_response = Mock()
        mock_response.audio_content = mock_audio_content
        
        # Mock the retry handler to return the response
        service.retry_handler.execute_with_retry.return_value = mock_response
        
        # Mock audio processing
        with patch.object(service, '_process_audio_output') as mock_process:
            mock_process.return_value = mock_audio_content
            
            # Test synthesis
            result = await service.synthesize_speech(
                "नमस्ते, मैं आपकी कैसे मदद कर सकता हूं?", 
                LanguageCode.HINDI
            )
            
            assert result == mock_audio_content
            mock_process.assert_called_once_with(mock_audio_content)
    
    @patch('gramsathi_ai.services.text_to_speech.texttospeech.TextToSpeechClient')
    @pytest.mark.asyncio
    async def test_synthesize_speech_no_audio_content(self, mock_client_class, service):
        """Test synthesis with no audio content returned."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.audio_content = None
        
        # Mock the retry handler to return the response
        service.retry_handler.execute_with_retry.return_value = mock_response
        
        with pytest.raises(SynthesisError) as exc_info:
            await service.synthesize_speech("Test text", LanguageCode.HINDI)
        
        assert "No audio content returned" in str(exc_info.value)
    
    @patch('gramsathi_ai.services.text_to_speech.texttospeech.TextToSpeechClient')
    @pytest.mark.asyncio
    async def test_synthesize_speech_with_custom_voice(self, mock_client_class, service):
        """Test synthesis with custom voice selection."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_audio_content = b'fake_audio_data'
        mock_response = Mock()
        mock_response.audio_content = mock_audio_content
        
        # Mock the retry handler to return the response
        service.retry_handler.execute_with_retry.return_value = mock_response
        
        with patch.object(service, '_process_audio_output') as mock_process:
            mock_process.return_value = mock_audio_content
            
            await service.synthesize_speech(
                "Test text", 
                LanguageCode.HINDI, 
                voice="hi-IN-Neural2-B"
            )
            
            # Verify the synthesis was called
            service.retry_handler.execute_with_retry.assert_called_once()


class TestAzureTextToSpeechService:
    """Test Azure Text-to-Speech service."""
    
    @pytest.fixture
    def service(self):
        """Create Azure TTS service for testing."""
        return AzureTextToSpeechService()
    
    @patch('gramsathi_ai.services.text_to_speech.azure_speech.SpeechConfig')
    @patch('gramsathi_ai.services.text_to_speech.azure_speech.SpeechSynthesizer')
    @pytest.mark.asyncio
    async def test_synthesize_speech_success(self, mock_synthesizer_class, mock_config_class, service):
        """Test successful Azure synthesis."""
        # Mock configuration
        mock_config = Mock()
        mock_config_class.return_value = mock_config
        
        # Mock the service config to avoid configuration error
        service.config.speech.azure_speech_key = "test-key"
        service.config.speech.azure_speech_region = "test-region"
        
        # Mock synthesizer and result
        mock_synthesizer = Mock()
        mock_synthesizer_class.return_value = mock_synthesizer
        
        mock_audio_data = b'fake_audio_data'
        mock_result = Mock()
        mock_result.reason = Mock()
        mock_result.reason.__eq__ = lambda self, other: str(other) == "SynthesizingAudioCompleted"
        mock_result.audio_data = mock_audio_data
        
        # Mock the retry handler to return the result
        service.retry_handler.execute_with_retry.return_value = mock_result
        
        with patch.object(service, '_process_audio_output') as mock_process, \
             patch('gramsathi_ai.services.text_to_speech.azure_speech.ResultReason') as mock_reason:
            
            mock_process.return_value = mock_audio_data
            mock_reason.SynthesizingAudioCompleted = "SynthesizingAudioCompleted"
            
            # Test synthesis
            result = await service.synthesize_speech(
                "नमस्ते, मैं आपकी कैसे मदद कर सकता हूं?", 
                LanguageCode.HINDI
            )
            
            assert result == mock_audio_data
            mock_process.assert_called_once_with(mock_audio_data)
    
    @patch('gramsathi_ai.services.text_to_speech.azure_speech.SpeechConfig')
    @patch('gramsathi_ai.services.text_to_speech.azure_speech.SpeechSynthesizer')
    @pytest.mark.asyncio
    async def test_synthesize_speech_no_audio_data(self, mock_synthesizer_class, mock_config_class, service):
        """Test synthesis with no audio data returned."""
        # Mock the service config to avoid configuration error
        service.config.speech.azure_speech_key = "test-key"
        service.config.speech.azure_speech_region = "test-region"
        
        mock_config = Mock()
        mock_config_class.return_value = mock_config
        
        mock_synthesizer = Mock()
        mock_synthesizer_class.return_value = mock_synthesizer
        
        mock_result = Mock()
        mock_result.reason = Mock()
        mock_result.reason.__eq__ = lambda self, other: str(other) == "SynthesizingAudioCompleted"
        mock_result.audio_data = None
        
        # Mock the retry handler to return the result
        service.retry_handler.execute_with_retry.return_value = mock_result
        
        with patch('gramsathi_ai.services.text_to_speech.azure_speech.ResultReason') as mock_reason:
            mock_reason.SynthesizingAudioCompleted = "SynthesizingAudioCompleted"
            
            with pytest.raises(SynthesisError) as exc_info:
                await service.synthesize_speech("Test text", LanguageCode.HINDI)
            
            assert "No audio data returned" in str(exc_info.value)


class TestTextToSpeechServiceWithFallback:
    """Test text-to-speech service with fallback."""
    
    @pytest.fixture
    def service(self):
        """Create fallback TTS service for testing."""
        return TextToSpeechServiceWithFallback()
    
    @pytest.mark.asyncio
    async def test_synthesize_primary_success(self, service):
        """Test successful synthesis with primary service."""
        expected_result = b"fake_audio_data"
        
        with patch.object(service.primary_service, 'synthesize_speech') as mock_primary:
            mock_primary.return_value = expected_result
            
            result = await service.synthesize_speech("Test text", LanguageCode.HINDI)
            
            assert result == expected_result
            mock_primary.assert_called_once_with("Test text", LanguageCode.HINDI, None)
    
    @pytest.mark.asyncio
    async def test_synthesize_fallback_success(self, service):
        """Test successful synthesis with fallback service."""
        expected_result = b"fallback_audio_data"
        
        with patch.object(service.primary_service, 'synthesize_speech') as mock_primary, \
             patch.object(service.fallback_service, 'synthesize_speech') as mock_fallback:
            
            # Primary fails, fallback succeeds
            mock_primary.side_effect = SynthesisError("Primary failed")
            mock_fallback.return_value = expected_result
            
            result = await service.synthesize_speech("Test text", LanguageCode.HINDI)
            
            assert result == expected_result
            mock_primary.assert_called_once_with("Test text", LanguageCode.HINDI, None)
            mock_fallback.assert_called_once_with("Test text", LanguageCode.HINDI, None)
    
    @pytest.mark.asyncio
    async def test_synthesize_both_fail(self, service):
        """Test synthesis when both services fail."""
        with patch.object(service.primary_service, 'synthesize_speech') as mock_primary, \
             patch.object(service.fallback_service, 'synthesize_speech') as mock_fallback:
            
            # Both services fail
            mock_primary.side_effect = SynthesisError("Primary failed")
            mock_fallback.side_effect = SynthesisError("Fallback failed")
            
            with pytest.raises(ServiceUnavailableError) as exc_info:
                await service.synthesize_speech("Test text", LanguageCode.HINDI)
            
            assert "All text-to-speech services failed" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_configuration_error_no_fallback(self, service):
        """Test that configuration errors don't trigger fallback."""
        with patch.object(service.primary_service, 'synthesize_speech') as mock_primary:
            
            # Configuration error should not trigger fallback
            mock_primary.side_effect = ConfigurationError("Missing API key")
            
            with pytest.raises(ConfigurationError):
                await service.synthesize_speech("Test text", LanguageCode.HINDI)
    
    @pytest.mark.asyncio
    async def test_synthesize_with_custom_voice(self, service):
        """Test synthesis with custom voice parameter."""
        expected_result = b"custom_voice_audio"
        custom_voice = "hi-IN-Neural2-B"
        
        with patch.object(service.primary_service, 'synthesize_speech') as mock_primary:
            mock_primary.return_value = expected_result
            
            result = await service.synthesize_speech(
                "Test text", 
                LanguageCode.HINDI, 
                voice=custom_voice
            )
            
            assert result == expected_result
            mock_primary.assert_called_once_with("Test text", LanguageCode.HINDI, custom_voice)
    
    def test_get_available_voices(self, service):
        """Test getting available voices from primary service."""
        expected_voices = ["hi-IN-Neural2-A", "hi-IN-Neural2-B"]
        
        with patch.object(service.primary_service, 'get_available_voices') as mock_voices:
            mock_voices.return_value = expected_voices
            
            result = service.get_available_voices(LanguageCode.HINDI)
            
            assert result == expected_voices
            mock_voices.assert_called_once_with(LanguageCode.HINDI)
    
    def test_estimate_duration(self, service):
        """Test duration estimation from primary service."""
        expected_duration = 5.5
        test_text = "This is a test text"
        
        with patch.object(service.primary_service, 'estimate_duration') as mock_duration:
            mock_duration.return_value = expected_duration
            
            result = service.estimate_duration(test_text)
            
            assert result == expected_duration
            mock_duration.assert_called_once_with(test_text)


class TestServiceFactory:
    """Test service factory function."""
    
    def test_create_service_with_both_configs(self, mock_config):
        """Test service creation with both Google and Azure configured."""
        mock_config.speech.google_cloud_project_id = "test-project"
        mock_config.speech.azure_speech_key = "test-key"
        mock_config.speech.azure_speech_region = "test-region"
        
        service = create_text_to_speech_service()
        
        assert isinstance(service, TextToSpeechServiceWithFallback)
    
    def test_create_service_google_only(self, mock_config):
        """Test service creation with only Google configured."""
        mock_config.speech.google_cloud_project_id = "test-project"
        mock_config.speech.azure_speech_key = None
        mock_config.speech.azure_speech_region = None
        
        service = create_text_to_speech_service()
        
        assert isinstance(service, GoogleTextToSpeechService)
    
    def test_create_service_azure_only(self, mock_config):
        """Test service creation with only Azure configured."""
        mock_config.speech.google_cloud_project_id = None
        mock_config.speech.google_cloud_credentials_path = None
        mock_config.speech.azure_speech_key = "test-key"
        mock_config.speech.azure_speech_region = "test-region"
        
        service = create_text_to_speech_service()
        
        assert isinstance(service, AzureTextToSpeechService)
    
    def test_create_service_no_config(self, mock_config):
        """Test service creation with no configuration."""
        mock_config.speech.google_cloud_project_id = None
        mock_config.speech.google_cloud_credentials_path = None
        mock_config.speech.azure_speech_key = None
        mock_config.speech.azure_speech_region = None
        
        with pytest.raises(ConfigurationError) as exc_info:
            create_text_to_speech_service()
        
        assert "No text-to-speech service configured" in str(exc_info.value)


# Integration test examples (would require actual API keys in real testing)
class TestTextToSpeechIntegration:
    """Integration tests for text-to-speech services."""
    
    @pytest.mark.skip(reason="Requires actual API credentials")
    async def test_real_google_synthesis(self):
        """Test with real Google Text-to-Speech API."""
        # This would test with actual text and API credentials
        pass
    
    @pytest.mark.skip(reason="Requires actual API credentials")
    async def test_real_azure_synthesis(self):
        """Test with real Azure Speech Services API."""
        # This would test with actual text and API credentials
        pass
    
    @pytest.mark.skip(reason="Requires actual API credentials")
    async def test_real_ssml_enhancement(self):
        """Test SSML enhancement with real services."""
        # This would test SSML features with actual services
        pass


# Edge case tests
class TestTextToSpeechEdgeCases:
    """Test edge cases and error conditions."""
    
    def test_very_long_text_handling(self):
        """Test handling of very long text."""
        service = GoogleTextToSpeechService()
        
        # Test text at the limit (accounting for period being added)
        max_length = service.config.speech.max_text_length
        long_text = "a" * (max_length - 1)  # Leave room for the period
        
        # Should not raise error
        cleaned = service._validate_text(long_text)
        assert len(cleaned) == max_length  # Should be max_length with added period
    
    def test_special_characters_in_text(self):
        """Test handling of special characters."""
        service = GoogleTextToSpeechService()
        
        text_with_special = "Hello! @#$%^&*() How are you? 123-456-7890"
        cleaned = service._clean_text_for_synthesis(text_with_special)
        
        # Should handle special characters gracefully
        assert len(cleaned) > 0
        assert cleaned.endswith(".")
    
    def test_multilingual_text_handling(self):
        """Test handling of mixed language text."""
        service = GoogleTextToSpeechService()
        
        mixed_text = "Hello नमस्ते మీరు ఎలా ఉన్నారు?"
        cleaned = service._clean_text_for_synthesis(mixed_text)
        
        # Should preserve multilingual content
        assert "Hello" in cleaned
        assert "नमस्ते" in cleaned
        assert "మీరు" in cleaned
    
    def test_empty_ssml_handling(self):
        """Test SSML enhancement with edge cases."""
        service = GoogleTextToSpeechService()
        
        # Very short text
        short_text = "Hi"
        ssml = service._enhance_text_with_ssml(short_text, LanguageCode.HINDI)
        assert '<speak' in ssml
        assert 'Hi' in ssml
        
        # Text with only punctuation
        punct_text = "!!!"
        ssml = service._enhance_text_with_ssml(punct_text, LanguageCode.HINDI)
        assert '<speak' in ssml