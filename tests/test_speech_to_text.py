"""Unit tests for speech-to-text service."""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from io import BytesIO

from gramsathi_ai.services.speech_to_text import (
    GoogleSpeechToTextService,
    AzureSpeechToTextService,
    SpeechToTextServiceWithFallback,
    create_speech_to_text_service
)
from gramsathi_ai.models.base import LanguageCode
from gramsathi_ai.core.exceptions import (
    TranscriptionError,
    AudioValidationError,
    ConfigurationError,
    UnsupportedLanguageError,
    ServiceUnavailableError
)


@pytest.fixture(autouse=True)
def mock_config():
    """Mock configuration for all tests."""
    with patch('gramsathi_ai.services.speech_to_text.get_config') as mock_get_config, \
         patch('gramsathi_ai.services.speech_to_text.AudioProcessor') as mock_audio_processor, \
         patch('gramsathi_ai.services.speech_to_text.RetryHandler') as mock_retry_handler:
        
        mock_config = Mock()
        
        # Speech config
        mock_config.speech.max_audio_size = 10 * 1024 * 1024
        mock_config.speech.max_audio_duration = 60
        mock_config.speech.audio_sample_rate = 16000
        mock_config.speech.google_stt_model = "chirp_3"
        mock_config.speech.google_stt_language_codes = ["te-IN", "hi-IN"]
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


class TestBaseSpeechToTextService:
    """Test base speech-to-text service functionality."""
    
    @pytest.fixture
    def mock_audio_data(self):
        """Mock audio data for testing."""
        # Create a simple WAV file header + some data
        wav_header = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00'
        audio_samples = b'\x00\x00' * 1000  # 1000 samples of silence
        return wav_header + audio_samples
    
    def test_supported_languages(self):
        """Test that supported languages are correctly defined."""
        service = GoogleSpeechToTextService()
        languages = service.get_supported_languages()
        
        assert LanguageCode.TELUGU in languages
        assert LanguageCode.HINDI in languages
        assert len(languages) == 2
    
    def test_language_code_mapping_google(self):
        """Test Google language code mapping."""
        service = GoogleSpeechToTextService()
        
        assert service._map_language_code(LanguageCode.TELUGU) == "te-IN"
        assert service._map_language_code(LanguageCode.HINDI) == "hi-IN"
    
    def test_language_code_mapping_azure(self):
        """Test Azure language code mapping."""
        service = AzureSpeechToTextService()
        
        assert service._map_language_code(LanguageCode.TELUGU) == "te-IN"
        assert service._map_language_code(LanguageCode.HINDI) == "hi-IN"
    
    def test_unsupported_language_error(self):
        """Test error handling for unsupported languages."""
        service = GoogleSpeechToTextService()
        
        with pytest.raises(UnsupportedLanguageError):
            service._get_language_code(LanguageCode.ENGLISH)


class TestGoogleSpeechToTextService:
    """Test Google Speech-to-Text service."""
    
    @pytest.fixture
    def service(self):
        """Create Google STT service for testing."""
        return GoogleSpeechToTextService()
    
    @pytest.fixture
    def mock_audio_data(self):
        """Mock audio data for testing."""
        wav_header = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00'
        audio_samples = b'\x00\x00' * 1000
        return wav_header + audio_samples
    
    @patch('gramsathi_ai.services.speech_to_text.speech.SpeechClient')
    @pytest.mark.asyncio
    async def test_transcribe_audio_success(self, mock_client_class, service, mock_audio_data):
        """Test successful audio transcription."""
        # Mock the client and response
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        # Mock response
        mock_alternative = Mock()
        mock_alternative.transcript = "नमस्ते, मैं आपकी कैसे मदद कर सकता हूं?"
        mock_alternative.confidence = 0.95
        
        mock_result = Mock()
        mock_result.alternatives = [mock_alternative]
        
        mock_response = Mock()
        mock_response.results = [mock_result]
        
        mock_client.recognize.return_value = mock_response
        
        # Mock the retry handler to return the response
        service.retry_handler.execute_with_retry.return_value = mock_response
        
        # Mock audio processing
        with patch.object(service, '_validate_audio') as mock_validate, \
             patch.object(service, '_prepare_audio') as mock_prepare:
            
            mock_validate.return_value = {'duration': 2.0, 'sample_rate': 16000}
            mock_prepare.return_value = mock_audio_data
            
            # Test transcription
            result = await service.transcribe_audio(mock_audio_data, LanguageCode.HINDI)
            
            assert result == "नमस्ते, मैं आपकी कैसे मदद कर सकता हूं?"
            mock_validate.assert_called_once_with(mock_audio_data)
            mock_prepare.assert_called_once_with(mock_audio_data)
    
    @patch('gramsathi_ai.services.speech_to_text.speech.SpeechClient')
    @pytest.mark.asyncio
    async def test_transcribe_audio_no_results(self, mock_client_class, service, mock_audio_data):
        """Test transcription with no results."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.results = []
        mock_client.recognize.return_value = mock_response
        
        # Mock the retry handler to return the response
        service.retry_handler.execute_with_retry.return_value = mock_response
        
        with patch.object(service, '_validate_audio') as mock_validate, \
             patch.object(service, '_prepare_audio') as mock_prepare:
            
            mock_validate.return_value = {'duration': 2.0}
            mock_prepare.return_value = mock_audio_data
            
            with pytest.raises(TranscriptionError) as exc_info:
                await service.transcribe_audio(mock_audio_data, LanguageCode.HINDI)
            
            assert "No transcription results returned" in str(exc_info.value)
    
    @patch('gramsathi_ai.services.speech_to_text.speech.SpeechClient')
    @pytest.mark.asyncio
    async def test_transcribe_audio_empty_transcript(self, mock_client_class, service, mock_audio_data):
        """Test transcription with empty transcript."""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        mock_alternative = Mock()
        mock_alternative.transcript = "   "  # Empty/whitespace transcript
        mock_alternative.confidence = 0.95
        
        mock_result = Mock()
        mock_result.alternatives = [mock_alternative]
        
        mock_response = Mock()
        mock_response.results = [mock_result]
        mock_client.recognize.return_value = mock_response
        
        # Mock the retry handler to return the response
        service.retry_handler.execute_with_retry.return_value = mock_response
        
        with patch.object(service, '_validate_audio') as mock_validate, \
             patch.object(service, '_prepare_audio') as mock_prepare:
            
            mock_validate.return_value = {'duration': 2.0}
            mock_prepare.return_value = mock_audio_data
            
            with pytest.raises(TranscriptionError) as exc_info:
                await service.transcribe_audio(mock_audio_data, LanguageCode.HINDI)
            
            assert "Empty transcription result" in str(exc_info.value)


class TestAzureSpeechToTextService:
    """Test Azure Speech-to-Text service."""
    
    @pytest.fixture
    def service(self):
        """Create Azure STT service for testing."""
        return AzureSpeechToTextService()
    
    @pytest.fixture
    def mock_audio_data(self):
        """Mock audio data for testing."""
        wav_header = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00'
        audio_samples = b'\x00\x00' * 1000
        return wav_header + audio_samples
    
    @patch('gramsathi_ai.services.speech_to_text.azure_speech.SpeechConfig')
    @patch('gramsathi_ai.services.speech_to_text.azure_speech.SpeechRecognizer')
    @pytest.mark.asyncio
    async def test_transcribe_audio_success(self, mock_recognizer_class, mock_config_class, service, mock_audio_data):
        """Test successful Azure transcription."""
        # Mock the service config to avoid configuration error
        service.config.speech.azure_speech_key = "test-key"
        service.config.speech.azure_speech_region = "test-region"
        
        # Mock configuration
        mock_config = Mock()
        mock_config_class.return_value = mock_config
        
        # Mock recognizer and result
        mock_recognizer = Mock()
        mock_recognizer_class.return_value = mock_recognizer
        
        mock_result = Mock()
        mock_result.reason = Mock()
        mock_result.reason.__eq__ = lambda self, other: other == "RecognizedSpeech"  # Mock enum comparison
        mock_result.text = "नमस्ते, मैं आपकी कैसे मदद कर सकता हूं?"
        
        # Mock the recognize_once method
        mock_recognizer.recognize_once.return_value = mock_result
        
        # Mock the retry handler to return the result
        service.retry_handler.execute_with_retry.return_value = mock_result
        
        with patch.object(service, '_validate_audio') as mock_validate, \
             patch.object(service, '_prepare_audio') as mock_prepare, \
             patch('gramsathi_ai.services.speech_to_text.azure_speech.ResultReason') as mock_reason:
            
            mock_validate.return_value = {'duration': 2.0, 'sample_rate': 16000}
            mock_prepare.return_value = mock_audio_data
            mock_reason.RecognizedSpeech = "RecognizedSpeech"
            
            # Test transcription
            result = await service.transcribe_audio(mock_audio_data, LanguageCode.HINDI)
            
            assert result == "नमस्ते, मैं आपकी कैसे मदद कर सकता हूं?"


class TestSpeechToTextServiceWithFallback:
    """Test speech-to-text service with fallback."""
    
    @pytest.fixture
    def service(self):
        """Create fallback STT service for testing."""
        return SpeechToTextServiceWithFallback()
    
    @pytest.fixture
    def mock_audio_data(self):
        """Mock audio data for testing."""
        wav_header = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00'
        audio_samples = b'\x00\x00' * 1000
        return wav_header + audio_samples
    
    @pytest.mark.asyncio
    async def test_transcribe_primary_success(self, service, mock_audio_data):
        """Test successful transcription with primary service."""
        expected_result = "Test transcription"
        
        with patch.object(service.primary_service, 'transcribe_audio') as mock_primary:
            mock_primary.return_value = expected_result
            
            result = await service.transcribe_audio(mock_audio_data, LanguageCode.HINDI)
            
            assert result == expected_result
            mock_primary.assert_called_once_with(mock_audio_data, LanguageCode.HINDI)
    
    @pytest.mark.asyncio
    async def test_transcribe_fallback_success(self, service, mock_audio_data):
        """Test successful transcription with fallback service."""
        expected_result = "Fallback transcription"
        
        with patch.object(service.primary_service, 'transcribe_audio') as mock_primary, \
             patch.object(service.fallback_service, 'transcribe_audio') as mock_fallback:
            
            # Primary fails, fallback succeeds
            mock_primary.side_effect = TranscriptionError("Primary failed")
            mock_fallback.return_value = expected_result
            
            result = await service.transcribe_audio(mock_audio_data, LanguageCode.HINDI)
            
            assert result == expected_result
            mock_primary.assert_called_once_with(mock_audio_data, LanguageCode.HINDI)
            mock_fallback.assert_called_once_with(mock_audio_data, LanguageCode.HINDI)
    
    @pytest.mark.asyncio
    async def test_transcribe_both_fail(self, service, mock_audio_data):
        """Test transcription when both services fail."""
        with patch.object(service.primary_service, 'transcribe_audio') as mock_primary, \
             patch.object(service.fallback_service, 'transcribe_audio') as mock_fallback:
            
            # Both services fail
            mock_primary.side_effect = TranscriptionError("Primary failed")
            mock_fallback.side_effect = TranscriptionError("Fallback failed")
            
            with pytest.raises(ServiceUnavailableError) as exc_info:
                await service.transcribe_audio(mock_audio_data, LanguageCode.HINDI)
            
            assert "All speech-to-text services failed" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_configuration_error_no_fallback(self, service, mock_audio_data):
        """Test that configuration errors don't trigger fallback."""
        with patch.object(service.primary_service, 'transcribe_audio') as mock_primary:
            
            # Configuration error should not trigger fallback
            mock_primary.side_effect = ConfigurationError("Missing API key")
            
            with pytest.raises(ConfigurationError):
                await service.transcribe_audio(mock_audio_data, LanguageCode.HINDI)


class TestServiceFactory:
    """Test service factory function."""
    
    def test_create_service_with_both_configs(self, mock_config):
        """Test service creation with both Google and Azure configured."""
        mock_config.speech.google_cloud_project_id = "test-project"
        mock_config.speech.azure_speech_key = "test-key"
        mock_config.speech.azure_speech_region = "test-region"
        
        service = create_speech_to_text_service()
        
        assert isinstance(service, SpeechToTextServiceWithFallback)
    
    def test_create_service_google_only(self, mock_config):
        """Test service creation with only Google configured."""
        mock_config.speech.google_cloud_project_id = "test-project"
        mock_config.speech.azure_speech_key = None
        mock_config.speech.azure_speech_region = None
        
        service = create_speech_to_text_service()
        
        assert isinstance(service, GoogleSpeechToTextService)
    
    def test_create_service_azure_only(self, mock_config):
        """Test service creation with only Azure configured."""
        mock_config.speech.google_cloud_project_id = None
        mock_config.speech.google_cloud_credentials_path = None
        mock_config.speech.azure_speech_key = "test-key"
        mock_config.speech.azure_speech_region = "test-region"
        
        service = create_speech_to_text_service()
        
        assert isinstance(service, AzureSpeechToTextService)
    
    def test_create_service_no_config(self, mock_config):
        """Test service creation with no configuration."""
        mock_config.speech.google_cloud_project_id = None
        mock_config.speech.google_cloud_credentials_path = None
        mock_config.speech.azure_speech_key = None
        mock_config.speech.azure_speech_region = None
        
        with pytest.raises(ConfigurationError) as exc_info:
            create_speech_to_text_service()
        
        assert "No speech-to-text service configured" in str(exc_info.value)


# Integration test examples (would require actual API keys in real testing)
class TestSpeechToTextIntegration:
    """Integration tests for speech-to-text services."""
    
    @pytest.mark.skip(reason="Requires actual API credentials")
    async def test_real_google_transcription(self):
        """Test with real Google Speech-to-Text API."""
        # This would test with actual audio files and API credentials
        pass
    
    @pytest.mark.skip(reason="Requires actual API credentials")
    async def test_real_azure_transcription(self):
        """Test with real Azure Speech Services API."""
        # This would test with actual audio files and API credentials
        pass