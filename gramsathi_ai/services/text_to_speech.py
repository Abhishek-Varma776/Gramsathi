"""Text-to-speech service implementations with Google Cloud and Azure fallback."""

import asyncio
import io
import logging
from typing import Dict, List, Optional, Any, Union
from abc import ABC, abstractmethod
import re

import aiohttp
from google.cloud import texttospeech
from google.api_core import exceptions as google_exceptions
import azure.cognitiveservices.speech as azure_speech
from pydub import AudioSegment

from ..core.interfaces import TextToSpeechService
from ..core.config import get_config
from ..core.exceptions import (
    SpeechProcessingError, 
    SynthesisError, 
    AudioValidationError,
    ServiceUnavailableError,
    ConfigurationError,
    UnsupportedLanguageError
)
from ..models.base import LanguageCode
from ..utils.audio import AudioProcessor
from ..utils.retry import RetryHandler


logger = logging.getLogger(__name__)


class BaseTextToSpeechService(TextToSpeechService):
    """Base class for text-to-speech services."""
    
    def __init__(self):
        self.config = get_config()
        self.audio_processor = AudioProcessor()
        self.retry_handler = RetryHandler()
        self._supported_languages = [LanguageCode.TELUGU, LanguageCode.HINDI]
        
        # SSML patterns for natural speech
        self.ssml_patterns = {
            'pause_short': '<break time="0.3s"/>',
            'pause_medium': '<break time="0.6s"/>',
            'pause_long': '<break time="1s"/>',
            'emphasis_strong': '<emphasis level="strong">{}</emphasis>',
            'emphasis_moderate': '<emphasis level="moderate">{}</emphasis>',
            'prosody_slow': '<prosody rate="slow">{}</prosody>',
            'prosody_fast': '<prosody rate="fast">{}</prosody>',
        }
    
    def get_supported_languages(self) -> List[LanguageCode]:
        """Get list of supported languages."""
        return self._supported_languages.copy()
    
    def estimate_duration(self, text: str) -> float:
        """Estimate audio duration in seconds based on text length."""
        # Average speaking rate: ~150 words per minute for Indian languages
        # Account for punctuation and pauses
        words = len(text.split())
        base_duration = (words / 150) * 60  # Convert to seconds
        
        # Add time for punctuation-based pauses
        punctuation_count = len(re.findall(r'[.!?;,]', text))
        pause_duration = punctuation_count * 0.3  # 300ms per punctuation
        
        # Add buffer for natural speech variations
        total_duration = base_duration + pause_duration + 1.0
        
        return max(total_duration, 1.0)  # Minimum 1 second
    
    def _validate_text(self, text: str) -> str:
        """Validate and clean text for synthesis."""
        if not text or not text.strip():
            raise SynthesisError("Text cannot be empty")
        
        cleaned_text = text.strip()
        
        # Check text length limits
        if len(cleaned_text) > self.config.speech.max_text_length:
            raise SynthesisError(
                f"Text too long: {len(cleaned_text)} characters > {self.config.speech.max_text_length} characters"
            )
        
        # Remove or replace problematic characters
        cleaned_text = self._clean_text_for_synthesis(cleaned_text)
        
        return cleaned_text
    
    def _clean_text_for_synthesis(self, text: str) -> str:
        """Clean text for better synthesis quality."""
        # Replace common abbreviations with full forms for Indian context
        replacements = {
            'govt': 'government',
            'Govt': 'Government', 
            'Rs.': 'Rupees',
            'Rs': 'Rupees',
            'Dr.': 'Doctor',
            'Mr.': 'Mister',
            'Mrs.': 'Misses',
            'Ms.': 'Miss',
            'Ltd.': 'Limited',
            'Pvt.': 'Private',
            'Co.': 'Company',
            'Inc.': 'Incorporated',
            'etc.': 'etcetera',
            'vs.': 'versus',
            'e.g.': 'for example',
            'i.e.': 'that is',
        }
        
        for abbrev, full_form in replacements.items():
            text = text.replace(abbrev, full_form)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Ensure proper sentence endings
        text = re.sub(r'([.!?])\s*$', r'\1', text)
        if not text.endswith(('.', '!', '?')):
            text += '.'
        
        return text
    
    def _enhance_text_with_ssml(self, text: str, language: LanguageCode) -> str:
        """Enhance text with SSML for more natural speech."""
        # Start with basic SSML structure
        ssml_text = f'<speak version="1.0" xml:lang="{self._get_language_code(language)}">'
        
        # Add prosody for natural speech
        ssml_text += '<prosody rate="medium" pitch="medium">'
        
        # Process text for natural pauses and emphasis
        enhanced_text = self._add_natural_pauses(text)
        enhanced_text = self._add_emphasis_markers(enhanced_text)
        
        ssml_text += enhanced_text
        ssml_text += '</prosody>'
        ssml_text += '</speak>'
        
        return ssml_text
    
    def _add_natural_pauses(self, text: str) -> str:
        """Add natural pauses to text."""
        # Add pauses after punctuation
        text = re.sub(r'([.!?])\s+', r'\1' + self.ssml_patterns['pause_medium'], text)
        text = re.sub(r'([;:])\s+', r'\1' + self.ssml_patterns['pause_short'], text)
        text = re.sub(r'(,)\s+', r'\1' + self.ssml_patterns['pause_short'], text)
        
        # Add pauses around conjunctions for clarity
        conjunctions = ['और', 'या', 'लेकिन', 'परंतु', 'किंतु', 'మరియు', 'లేదా', 'కానీ', 'అయితే']
        for conj in conjunctions:
            text = re.sub(f'\\s+({conj})\\s+', 
                         f' {self.ssml_patterns["pause_short"]}\\1{self.ssml_patterns["pause_short"]} ', 
                         text)
        
        return text
    
    def _add_emphasis_markers(self, text: str) -> str:
        """Add emphasis to important words."""
        # Emphasize numbers and amounts
        text = re.sub(r'(\d+(?:,\d+)*(?:\.\d+)?)', 
                     self.ssml_patterns['emphasis_moderate'].format(r'\1'), text)
        
        # Emphasize government scheme names (words in quotes or caps)
        text = re.sub(r'"([^"]+)"', 
                     self.ssml_patterns['emphasis_strong'].format(r'\1'), text)
        
        return text
    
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
    
    @abstractmethod
    def _get_default_voice(self, language: LanguageCode) -> str:
        """Get default voice for language."""
        pass


class GoogleTextToSpeechService(BaseTextToSpeechService):
    """Google Cloud Text-to-Speech service implementation."""
    
    def __init__(self):
        super().__init__()
        self._client = None
        self._language_mapping = {
            LanguageCode.TELUGU: "te-IN",
            LanguageCode.HINDI: "hi-IN"
        }
        self._voice_mapping = {
            LanguageCode.TELUGU: "te-IN-Standard-A",
            LanguageCode.HINDI: "hi-IN-Neural2-A"
        }
    
    @property
    def client(self) -> texttospeech.TextToSpeechClient:
        """Get or create Google TTS client."""
        if self._client is None:
            try:
                # Initialize client with credentials if provided
                if self.config.speech.google_cloud_credentials_path:
                    import os
                    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = self.config.speech.google_cloud_credentials_path
                
                self._client = texttospeech.TextToSpeechClient()
                logger.info("Google Text-to-Speech client initialized")
                
            except Exception as e:
                raise ConfigurationError(f"Failed to initialize Google TTS client: {e}")
        
        return self._client
    
    def _map_language_code(self, language: LanguageCode) -> str:
        """Map internal language code to Google-specific code."""
        return self._language_mapping[language]
    
    def _get_default_voice(self, language: LanguageCode) -> str:
        """Get default voice for language."""
        return self._voice_mapping[language]
    
    def get_available_voices(self, language: LanguageCode) -> List[str]:
        """Get available voices for a language."""
        language_code = self._get_language_code(language)
        
        # Return known voices for the language
        if language == LanguageCode.TELUGU:
            return ["te-IN-Standard-A", "te-IN-Standard-B"]
        elif language == LanguageCode.HINDI:
            return ["hi-IN-Neural2-A", "hi-IN-Neural2-B", "hi-IN-Neural2-C", "hi-IN-Neural2-D"]
        
        return [self._get_default_voice(language)]
    
    async def synthesize_speech(self, text: str, language: LanguageCode, 
                              voice: Optional[str] = None) -> bytes:
        """Synthesize speech using Google Cloud Text-to-Speech."""
        try:
            # Validate and prepare text
            cleaned_text = self._validate_text(text)
            language_code = self._get_language_code(language)
            voice_name = voice or self._get_default_voice(language)
            
            # Enhance text with SSML for natural speech
            ssml_text = self._enhance_text_with_ssml(cleaned_text, language)
            
            # Configure synthesis request
            synthesis_input = texttospeech.SynthesisInput(ssml=ssml_text)
            
            voice_selection = texttospeech.VoiceSelectionParams(
                language_code=language_code,
                name=voice_name
            )
            
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3,
                speaking_rate=1.0,  # Normal speed
                pitch=0.0,  # Normal pitch
                volume_gain_db=0.0,  # Normal volume
                sample_rate_hertz=24000  # High quality
            )
            
            # Perform synthesis with retry
            response = await self.retry_handler.execute_with_retry(
                self._synthesize_with_client,
                input=synthesis_input,
                voice=voice_selection,
                audio_config=audio_config,
                service_name="google_tts"
            )
            
            if not response.audio_content:
                raise SynthesisError(
                    "No audio content returned from Google TTS",
                    service_name="google"
                )
            
            # Convert to standard format if needed
            audio_data = await self._process_audio_output(response.audio_content)
            
            logger.info(f"Google TTS synthesis completed: {len(audio_data)} bytes")
            return audio_data
            
        except google_exceptions.GoogleAPIError as e:
            logger.error(f"Google TTS API error: {e}")
            raise SynthesisError(
                f"Google TTS API error: {e}",
                service_name="google"
            )
        except Exception as e:
            if isinstance(e, (SpeechProcessingError, UnsupportedLanguageError)):
                raise
            logger.error(f"Unexpected error in Google TTS: {e}")
            raise SynthesisError(
                f"Speech synthesis failed: {e}",
                service_name="google"
            )
    
    async def _synthesize_with_client(self, input: texttospeech.SynthesisInput,
                                    voice: texttospeech.VoiceSelectionParams,
                                    audio_config: texttospeech.AudioConfig) -> texttospeech.SynthesizeSpeechResponse:
        """Execute synthesis with Google client."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self.client.synthesize_speech,
            request={"input": input, "voice": voice, "audio_config": audio_config}
        )
    
    async def _process_audio_output(self, audio_content: bytes) -> bytes:
        """Process audio output for consistency."""
        try:
            # Convert MP3 to WAV for consistency with other services
            audio_segment = AudioSegment.from_mp3(io.BytesIO(audio_content))
            
            # Ensure consistent format
            audio_segment = audio_segment.set_frame_rate(16000).set_channels(1)
            
            # Export as WAV
            output_buffer = io.BytesIO()
            audio_segment.export(output_buffer, format="wav")
            output_buffer.seek(0)
            
            return output_buffer.read()
            
        except Exception as e:
            logger.warning(f"Audio processing failed: {e}, returning original")
            return audio_content


class AzureTextToSpeechService(BaseTextToSpeechService):
    """Azure Cognitive Services Text-to-Speech implementation."""
    
    def __init__(self):
        super().__init__()
        self._speech_config = None
        self._language_mapping = {
            LanguageCode.TELUGU: "te-IN",
            LanguageCode.HINDI: "hi-IN"
        }
        self._voice_mapping = {
            LanguageCode.TELUGU: "te-IN-ShrutiNeural",
            LanguageCode.HINDI: "hi-IN-SwaraNeural"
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
            
            # Configure speech synthesis settings
            self._speech_config.set_speech_synthesis_output_format(
                azure_speech.SpeechSynthesisOutputFormat.Audio16Khz32KBitRateMonoMp3
            )
            
            logger.info("Azure Speech config initialized")
        
        return self._speech_config
    
    def _map_language_code(self, language: LanguageCode) -> str:
        """Map internal language code to Azure-specific code."""
        return self._language_mapping[language]
    
    def _get_default_voice(self, language: LanguageCode) -> str:
        """Get default voice for language."""
        return self._voice_mapping[language]
    
    def get_available_voices(self, language: LanguageCode) -> List[str]:
        """Get available voices for a language."""
        if language == LanguageCode.TELUGU:
            return ["te-IN-ShrutiNeural"]
        elif language == LanguageCode.HINDI:
            return ["hi-IN-SwaraNeural", "hi-IN-MadhurNeural"]
        
        return [self._get_default_voice(language)]
    
    async def synthesize_speech(self, text: str, language: LanguageCode, 
                              voice: Optional[str] = None) -> bytes:
        """Synthesize speech using Azure Cognitive Services."""
        try:
            # Validate and prepare text
            cleaned_text = self._validate_text(text)
            voice_name = voice or self._get_default_voice(language)
            
            # Enhance text with SSML
            ssml_text = self._enhance_text_with_ssml(cleaned_text, language)
            
            # Configure synthesis
            speech_config = self.speech_config
            speech_config.speech_synthesis_voice_name = voice_name
            
            # Create synthesizer
            synthesizer = azure_speech.SpeechSynthesizer(speech_config=speech_config)
            
            # Perform synthesis with retry
            result = await self.retry_handler.execute_with_retry(
                self._synthesize_with_synthesizer,
                synthesizer=synthesizer,
                ssml_text=ssml_text,
                service_name="azure_tts"
            )
            
            # Process result
            if result.reason == azure_speech.ResultReason.SynthesizingAudioCompleted:
                audio_data = result.audio_data
                
                if not audio_data:
                    raise SynthesisError(
                        "No audio data returned from Azure TTS",
                        service_name="azure"
                    )
                
                # Process audio output
                processed_audio = await self._process_audio_output(audio_data)
                
                logger.info(f"Azure TTS synthesis completed: {len(processed_audio)} bytes")
                return processed_audio
                
            else:
                error_details = result.cancellation_details if hasattr(result, 'cancellation_details') else "Unknown error"
                raise SynthesisError(
                    f"Azure TTS synthesis failed: {error_details}",
                    service_name="azure"
                )
                
        except Exception as e:
            if isinstance(e, (SpeechProcessingError, UnsupportedLanguageError)):
                raise
            logger.error(f"Unexpected error in Azure TTS: {e}")
            raise SynthesisError(
                f"Speech synthesis failed: {e}",
                service_name="azure"
            )
    
    async def _synthesize_with_synthesizer(self, synthesizer: azure_speech.SpeechSynthesizer,
                                         ssml_text: str) -> azure_speech.SpeechSynthesisResult:
        """Execute synthesis with Azure synthesizer."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, synthesizer.speak_ssml, ssml_text)
    
    async def _process_audio_output(self, audio_content: bytes) -> bytes:
        """Process audio output for consistency."""
        try:
            # Convert MP3 to WAV for consistency
            audio_segment = AudioSegment.from_mp3(io.BytesIO(audio_content))
            
            # Ensure consistent format
            audio_segment = audio_segment.set_frame_rate(16000).set_channels(1)
            
            # Export as WAV
            output_buffer = io.BytesIO()
            audio_segment.export(output_buffer, format="wav")
            output_buffer.seek(0)
            
            return output_buffer.read()
            
        except Exception as e:
            logger.warning(f"Audio processing failed: {e}, returning original")
            return audio_content


class TextToSpeechServiceWithFallback(TextToSpeechService):
    """Text-to-speech service with Google primary and Azure fallback."""
    
    def __init__(self):
        self.config = get_config()
        self.primary_service = GoogleTextToSpeechService()
        self.fallback_service = AzureTextToSpeechService()
        self.retry_handler = RetryHandler()
        
        logger.info("Text-to-speech service with fallback initialized")
    
    def get_available_voices(self, language: LanguageCode) -> List[str]:
        """Get available voices from primary service."""
        return self.primary_service.get_available_voices(language)
    
    def estimate_duration(self, text: str) -> float:
        """Estimate audio duration."""
        return self.primary_service.estimate_duration(text)
    
    async def synthesize_speech(self, text: str, language: LanguageCode, 
                              voice: Optional[str] = None) -> bytes:
        """Synthesize speech with primary service and fallback."""
        errors = []
        
        # Try primary service (Google)
        try:
            logger.info("Attempting synthesis with Google Text-to-Speech")
            result = await self.primary_service.synthesize_speech(text, language, voice)
            logger.info("Google TTS synthesis successful")
            return result
            
        except Exception as e:
            logger.warning(f"Google TTS failed: {e}")
            errors.append(f"Google: {str(e)}")
            
            # Check if it's a configuration error - don't fallback
            if isinstance(e, ConfigurationError):
                logger.error("Google TTS configuration error, not attempting fallback")
                raise e
        
        # Try fallback service (Azure)
        try:
            logger.info("Attempting synthesis with Azure Speech Services (fallback)")
            result = await self.fallback_service.synthesize_speech(text, language, voice)
            logger.info("Azure TTS synthesis successful")
            return result
            
        except Exception as e:
            logger.error(f"Azure TTS fallback failed: {e}")
            errors.append(f"Azure: {str(e)}")
            
            # Both services failed
            raise ServiceUnavailableError(
                f"All text-to-speech services failed. Errors: {'; '.join(errors)}",
                service_name="text_to_speech",
                retry_after=60
            )


# Factory function for service creation
def create_text_to_speech_service() -> TextToSpeechService:
    """Create text-to-speech service instance."""
    config = get_config()
    
    # Check if both services are configured
    has_google = bool(config.speech.google_cloud_project_id or config.speech.google_cloud_credentials_path)
    has_azure = bool(config.speech.azure_speech_key and config.speech.azure_speech_region)
    
    if has_google and has_azure:
        logger.info("Creating text-to-speech service with Google primary and Azure fallback")
        return TextToSpeechServiceWithFallback()
    elif has_google:
        logger.info("Creating Google-only text-to-speech service")
        return GoogleTextToSpeechService()
    elif has_azure:
        logger.info("Creating Azure-only text-to-speech service")
        return AzureTextToSpeechService()
    else:
        raise ConfigurationError(
            "No text-to-speech service configured. Please configure Google Cloud TTS or Azure Speech Services."
        )


# Singleton instance
_tts_service: Optional[TextToSpeechService] = None


def get_text_to_speech_service() -> TextToSpeechService:
    """Get singleton text-to-speech service instance."""
    global _tts_service
    if _tts_service is None:
        _tts_service = create_text_to_speech_service()
    return _tts_service
