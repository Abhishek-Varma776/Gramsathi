"""Speech-to-text service implementations with Google Cloud and Azure fallback."""

import asyncio
import io
import logging
from typing import AsyncGenerator, Dict, List, Optional, Any, Tuple
from abc import ABC, abstractmethod

import aiohttp
from google.cloud import speech
from google.api_core import exceptions as google_exceptions
import azure.cognitiveservices.speech as azure_speech
from pydub import AudioSegment
import soundfile as sf

from ..core.interfaces import SpeechToTextService, AudioProcessingService
from ..core.config import get_config
from ..core.exceptions import (
    SpeechProcessingError, 
    TranscriptionError, 
    AudioValidationError,
    ServiceUnavailableError,
    ConfigurationError,
    UnsupportedLanguageError
)
from ..models.base import LanguageCode
from ..utils.audio import AudioProcessor
from ..utils.retry import RetryHandler


logger = logging.getLogger(__name__)


class BaseSpeechToTextService(SpeechToTextService):
    """Base class for speech-to-text services."""
    
    def __init__(self):
        self.config = get_config()
        self.audio_processor = AudioProcessor()
        self.retry_handler = RetryHandler()
        self._supported_languages = [LanguageCode.TELUGU, LanguageCode.HINDI]
    
    def get_supported_languages(self) -> List[LanguageCode]:
        """Get list of supported languages."""
        return self._supported_languages.copy()
    
    async def _validate_audio(self, audio_data: bytes) -> Dict[str, Any]:
        """Validate audio data and return metadata."""
        try:
            audio_info = self.audio_processor.get_audio_info(audio_data)
            
            # Check file size
            if len(audio_data) > self.config.speech.max_audio_size:
                raise AudioValidationError(
                    f"Audio file too large: {len(audio_data)} bytes > {self.config.speech.max_audio_size} bytes",
                    audio_info=audio_info
                )
            
            # Check duration
            duration = audio_info.get('duration', 0)
            if duration > self.config.speech.max_audio_duration:
                raise AudioValidationError(
                    f"Audio too long: {duration}s > {self.config.speech.max_audio_duration}s",
                    audio_info=audio_info
                )
            
            # Check if audio has content
            if duration < 0.1:  # Less than 100ms
                raise AudioValidationError(
                    "Audio too short or empty",
                    audio_info=audio_info
                )
            
            return audio_info
            
        except Exception as e:
            if isinstance(e, AudioValidationError):
                raise
            raise AudioValidationError(f"Audio validation failed: {str(e)}")
    
    async def _prepare_audio(self, audio_data: bytes) -> bytes:
        """Prepare audio for transcription (format conversion, enhancement)."""
        try:
            # Convert to required format
            processed_audio = await self.audio_processor.convert_audio_format(
                audio_data, 
                target_format="wav",
                sample_rate=self.config.speech.audio_sample_rate,
                channels=1
            )
            
            # Enhance audio quality
            enhanced_audio = await self.audio_processor.enhance_audio_quality(processed_audio)
            
            return enhanced_audio
            
        except Exception as e:
            logger.warning(f"Audio preprocessing failed: {e}, using original audio")
            return audio_data
    
    def _get_language_code(self, language: Optional[LanguageCode]) -> str:
        """Get service-specific language code."""
        if language is None:
            language = LanguageCode.HINDI  # Default
        
        if language not in self._supported_languages:
            raise UnsupportedLanguageError(
                f"Language {language} not supported",
                requested_language=language,
                supported_languages=self._supported_languages
            )
        
        return self._map_language_code(language)
    
    @abstractmethod
    def _map_language_code(self, language: LanguageCode) -> str:
        """Map internal language code to service-specific code."""
        pass


class GoogleSpeechToTextService(BaseSpeechToTextService):
    """Google Cloud Speech-to-Text service implementation."""
    
    def __init__(self):
        super().__init__()
        self._client = None
        self._language_mapping = {
            LanguageCode.TELUGU: "te-IN",
            LanguageCode.HINDI: "hi-IN"
        }
    
    @property
    def client(self) -> speech.SpeechClient:
        """Get or create Google Speech client."""
        if self._client is None:
            try:
                # Initialize client with credentials if provided
                if self.config.speech.google_cloud_credentials_path:
                    import os
                    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = self.config.speech.google_cloud_credentials_path
                
                self._client = speech.SpeechClient()
                logger.info("Google Speech-to-Text client initialized")
                
            except Exception as e:
                raise ConfigurationError(f"Failed to initialize Google Speech client: {e}")
        
        return self._client
    
    def _map_language_code(self, language: LanguageCode) -> str:
        """Map internal language code to Google-specific code."""
        return self._language_mapping[language]
    
    async def transcribe_audio(self, audio_data: bytes, language: Optional[LanguageCode] = None) -> str:
        """Transcribe audio using Google Cloud Speech-to-Text."""
        try:
            # Validate and prepare audio
            audio_info = await self._validate_audio(audio_data)
            processed_audio = await self._prepare_audio(audio_data)
            
            # Configure recognition
            language_code = self._get_language_code(language)
            
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=self.config.speech.audio_sample_rate,
                language_code=language_code,
                model=self.config.speech.google_stt_model,
                enable_automatic_punctuation=True,
                enable_word_confidence=True,
                use_enhanced=True,
                # Enable alternative language detection
                alternative_language_codes=[
                    code for code in self.config.speech.google_stt_language_codes 
                    if code != language_code
                ][:2]  # Max 2 alternatives
            )
            
            audio = speech.RecognitionAudio(content=processed_audio)
            
            # Perform transcription with retry
            response = await self.retry_handler.execute_with_retry(
                self._transcribe_with_client,
                config=config,
                audio=audio,
                service_name="google_stt"
            )
            
            # Extract best result
            if not response.results:
                raise TranscriptionError(
                    "No transcription results returned",
                    service_name="google",
                    audio_info=audio_info
                )
            
            # Get the most confident result
            best_result = response.results[0]
            if not best_result.alternatives:
                raise TranscriptionError(
                    "No transcription alternatives returned",
                    service_name="google",
                    audio_info=audio_info
                )
            
            transcript = best_result.alternatives[0].transcript.strip()
            confidence = best_result.alternatives[0].confidence
            
            logger.info(f"Google STT transcription completed: confidence={confidence:.2f}")
            
            if not transcript:
                raise TranscriptionError(
                    "Empty transcription result",
                    service_name="google",
                    audio_info=audio_info
                )
            
            return transcript
            
        except google_exceptions.GoogleAPIError as e:
            logger.error(f"Google Speech API error: {e}")
            raise TranscriptionError(
                f"Google Speech API error: {e}",
                service_name="google",
                audio_info=audio_info if 'audio_info' in locals() else None
            )
        except Exception as e:
            if isinstance(e, (SpeechProcessingError, UnsupportedLanguageError)):
                raise
            logger.error(f"Unexpected error in Google STT: {e}")
            raise TranscriptionError(
                f"Transcription failed: {e}",
                service_name="google",
                audio_info=audio_info if 'audio_info' in locals() else None
            )
    
    async def _transcribe_with_client(self, config: speech.RecognitionConfig, 
                                    audio: speech.RecognitionAudio) -> speech.RecognizeResponse:
        """Execute transcription with Google client."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, 
            self.client.recognize,
            request={"config": config, "audio": audio}
        )
    
    async def transcribe_streaming(self, audio_stream: AsyncGenerator[bytes, None], 
                                 language: Optional[LanguageCode] = None) -> AsyncGenerator[str, None]:
        """Transcribe streaming audio using Google Cloud Speech-to-Text."""
        try:
            language_code = self._get_language_code(language)
            
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=self.config.speech.audio_sample_rate,
                language_code=language_code,
                model=self.config.speech.google_stt_model,
                enable_automatic_punctuation=True,
                use_enhanced=True
            )
            
            streaming_config = speech.StreamingRecognitionConfig(
                config=config,
                interim_results=True,
                single_utterance=False
            )
            
            # Create audio generator
            async def audio_generator():
                yield speech.StreamingRecognizeRequest(streaming_config=streaming_config)
                async for chunk in audio_stream:
                    yield speech.StreamingRecognizeRequest(audio_content=chunk)
            
            # Process streaming responses
            loop = asyncio.get_event_loop()
            responses = await loop.run_in_executor(
                None,
                self.client.streaming_recognize,
                audio_generator()
            )
            
            for response in responses:
                for result in response.results:
                    if result.alternatives:
                        transcript = result.alternatives[0].transcript
                        if transcript.strip():
                            yield transcript
                            
        except Exception as e:
            logger.error(f"Google streaming STT error: {e}")
            raise TranscriptionError(f"Streaming transcription failed: {e}", service_name="google")


class AzureSpeechToTextService(BaseSpeechToTextService):
    """Azure Cognitive Services Speech-to-Text implementation."""
    
    def __init__(self):
        super().__init__()
        self._speech_config = None
        self._language_mapping = {
            LanguageCode.TELUGU: "te-IN",
            LanguageCode.HINDI: "hi-IN"
        }
    
    @property
    def speech_config(self) -> azure_speech.SpeechConfig:
        """Get or create Azure Speech config."""
        if self._speech_config is None:
            if not self.config.speech.azure_speech_key or not self.config.speech.azure_speech_region:
                raise ConfigurationError("Azure Speech key and region must be configured")
            
            self._speech_config = azure_speech.SpeechConfig(
                subscription=self.config.speech.azure_speech_key,
                region=self.config.speech.azure_speech_region
            )
            
            # Configure speech recognition settings
            self._speech_config.enable_audio_logging = False  # Privacy
            self._speech_config.request_word_level_timestamps = True
            
            logger.info("Azure Speech config initialized")
        
        return self._speech_config
    
    def _map_language_code(self, language: LanguageCode) -> str:
        """Map internal language code to Azure-specific code."""
        return self._language_mapping[language]
    
    async def transcribe_audio(self, audio_data: bytes, language: Optional[LanguageCode] = None) -> str:
        """Transcribe audio using Azure Cognitive Services Speech."""
        try:
            # Validate and prepare audio
            audio_info = await self._validate_audio(audio_data)
            processed_audio = await self._prepare_audio(audio_data)
            
            # Configure recognition
            language_code = self._get_language_code(language)
            speech_config = self.speech_config
            speech_config.speech_recognition_language = language_code
            
            # Create audio config from bytes
            audio_stream = azure_speech.audio.PushAudioInputStream()
            audio_config = azure_speech.audio.AudioConfig(stream=audio_stream)
            
            # Create recognizer
            speech_recognizer = azure_speech.SpeechRecognizer(
                speech_config=speech_config,
                audio_config=audio_config
            )
            
            # Perform transcription with retry
            result = await self.retry_handler.execute_with_retry(
                self._transcribe_with_recognizer,
                recognizer=speech_recognizer,
                audio_stream=audio_stream,
                audio_data=processed_audio,
                service_name="azure_stt"
            )
            
            # Process result
            if result.reason == azure_speech.ResultReason.RecognizedSpeech:
                transcript = result.text.strip()
                logger.info(f"Azure STT transcription completed: confidence=N/A")
                
                if not transcript:
                    raise TranscriptionError(
                        "Empty transcription result",
                        service_name="azure",
                        audio_info=audio_info
                    )
                
                return transcript
                
            elif result.reason == azure_speech.ResultReason.NoMatch:
                raise TranscriptionError(
                    "No speech recognized in audio",
                    service_name="azure",
                    audio_info=audio_info
                )
            else:
                error_details = result.cancellation_details
                raise TranscriptionError(
                    f"Azure STT failed: {error_details.reason} - {error_details.error_details}",
                    service_name="azure",
                    audio_info=audio_info
                )
                
        except Exception as e:
            if isinstance(e, (SpeechProcessingError, UnsupportedLanguageError)):
                raise
            logger.error(f"Unexpected error in Azure STT: {e}")
            raise TranscriptionError(
                f"Transcription failed: {e}",
                service_name="azure",
                audio_info=audio_info if 'audio_info' in locals() else None
            )
    
    async def _transcribe_with_recognizer(self, recognizer: azure_speech.SpeechRecognizer,
                                        audio_stream: azure_speech.audio.PushAudioInputStream,
                                        audio_data: bytes) -> azure_speech.SpeechRecognitionResult:
        """Execute transcription with Azure recognizer."""
        loop = asyncio.get_event_loop()
        
        # Write audio data to stream
        audio_stream.write(audio_data)
        audio_stream.close()
        
        # Perform recognition
        return await loop.run_in_executor(None, recognizer.recognize_once)
    
    async def transcribe_streaming(self, audio_stream: AsyncGenerator[bytes, None], 
                                 language: Optional[LanguageCode] = None) -> AsyncGenerator[str, None]:
        """Transcribe streaming audio using Azure Cognitive Services Speech."""
        try:
            language_code = self._get_language_code(language)
            speech_config = self.speech_config
            speech_config.speech_recognition_language = language_code
            
            # Create push audio stream
            push_stream = azure_speech.audio.PushAudioInputStream()
            audio_config = azure_speech.audio.AudioConfig(stream=push_stream)
            
            # Create recognizer
            speech_recognizer = azure_speech.SpeechRecognizer(
                speech_config=speech_config,
                audio_config=audio_config
            )
            
            # Set up event handlers
            results = []
            
            def recognized_handler(evt):
                if evt.result.text.strip():
                    results.append(evt.result.text)
            
            speech_recognizer.recognized.connect(recognized_handler)
            
            # Start continuous recognition
            speech_recognizer.start_continuous_recognition()
            
            try:
                # Feed audio data
                async for chunk in audio_stream:
                    push_stream.write(chunk)
                    # Yield any new results
                    while results:
                        yield results.pop(0)
                
                # Close stream and wait for final results
                push_stream.close()
                await asyncio.sleep(1)  # Allow final processing
                
                # Yield remaining results
                while results:
                    yield results.pop(0)
                    
            finally:
                speech_recognizer.stop_continuous_recognition()
                
        except Exception as e:
            logger.error(f"Azure streaming STT error: {e}")
            raise TranscriptionError(f"Streaming transcription failed: {e}", service_name="azure")


class SpeechToTextServiceWithFallback(SpeechToTextService):
    """Speech-to-text service with Google primary and Azure fallback."""
    
    def __init__(self):
        self.config = get_config()
        self.primary_service = GoogleSpeechToTextService()
        self.fallback_service = AzureSpeechToTextService()
        self.retry_handler = RetryHandler()
        
        logger.info("Speech-to-text service with fallback initialized")
    
    def get_supported_languages(self) -> List[LanguageCode]:
        """Get list of supported languages."""
        return [LanguageCode.TELUGU, LanguageCode.HINDI]
    
    async def transcribe_audio(self, audio_data: bytes, language: Optional[LanguageCode] = None) -> str:
        """Transcribe audio with primary service and fallback."""
        errors = []
        
        # Try primary service (Google)
        try:
            logger.info("Attempting transcription with Google Speech-to-Text")
            result = await self.primary_service.transcribe_audio(audio_data, language)
            logger.info("Google STT transcription successful")
            return result
            
        except Exception as e:
            logger.warning(f"Google STT failed: {e}")
            errors.append(f"Google: {str(e)}")
            
            # Check if it's a configuration error - don't fallback
            if isinstance(e, ConfigurationError):
                logger.error("Google STT configuration error, not attempting fallback")
                raise e
        
        # Try fallback service (Azure)
        try:
            logger.info("Attempting transcription with Azure Speech Services (fallback)")
            result = await self.fallback_service.transcribe_audio(audio_data, language)
            logger.info("Azure STT transcription successful")
            return result
            
        except Exception as e:
            logger.error(f"Azure STT fallback failed: {e}")
            errors.append(f"Azure: {str(e)}")
            
            # Both services failed
            raise ServiceUnavailableError(
                f"All speech-to-text services failed. Errors: {'; '.join(errors)}",
                service_name="speech_to_text",
                retry_after=60
            )
    
    async def transcribe_streaming(self, audio_stream: AsyncGenerator[bytes, None], 
                                 language: Optional[LanguageCode] = None) -> AsyncGenerator[str, None]:
        """Transcribe streaming audio with primary service and fallback."""
        try:
            logger.info("Attempting streaming transcription with Google Speech-to-Text")
            async for result in self.primary_service.transcribe_streaming(audio_stream, language):
                yield result
                
        except Exception as e:
            logger.warning(f"Google streaming STT failed: {e}")
            
            # For streaming, we don't implement fallback as it's complex to restart the stream
            # In a production system, you might want to buffer the stream and retry
            raise TranscriptionError(
                f"Streaming transcription failed: {e}",
                service_name="google_streaming"
            )


# Factory function for service creation
def create_speech_to_text_service() -> SpeechToTextService:
    """Create speech-to-text service instance."""
    config = get_config()
    
    # Check if both services are configured
    has_google = bool(config.speech.google_cloud_project_id or config.speech.google_cloud_credentials_path)
    has_azure = bool(config.speech.azure_speech_key and config.speech.azure_speech_region)
    
    if has_google and has_azure:
        logger.info("Creating speech-to-text service with Google primary and Azure fallback")
        return SpeechToTextServiceWithFallback()
    elif has_google:
        logger.info("Creating Google-only speech-to-text service")
        return GoogleSpeechToTextService()
    elif has_azure:
        logger.info("Creating Azure-only speech-to-text service")
        return AzureSpeechToTextService()
    else:
        raise ConfigurationError(
            "No speech-to-text service configured. Please configure Google Cloud Speech or Azure Speech Services."
        )


# Singleton instance
_stt_service: Optional[SpeechToTextService] = None


def get_speech_to_text_service() -> SpeechToTextService:
    """Get singleton speech-to-text service instance."""
    global _stt_service
    if _stt_service is None:
        _stt_service = create_speech_to_text_service()
    return _stt_service
