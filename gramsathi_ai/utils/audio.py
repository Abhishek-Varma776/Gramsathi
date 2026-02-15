"""Audio processing utilities for GramSathi AI."""

import io
import logging
from typing import Dict, Any, Optional
import asyncio

from pydub import AudioSegment
import soundfile as sf
import librosa
import numpy as np

from ..core.exceptions import AudioValidationError, SpeechProcessingError
from ..core.interfaces import AudioProcessingService


logger = logging.getLogger(__name__)


class AudioProcessor(AudioProcessingService):
    """Audio processing implementation using pydub and librosa."""
    
    def __init__(self):
        self.supported_formats = ['wav', 'mp3', 'ogg', 'flac', 'm4a', 'webm']
        self.target_sample_rate = 16000
        self.target_channels = 1
    
    async def validate_audio(self, audio_data: bytes) -> bool:
        """Validate audio format and quality."""
        try:
            audio_info = self.get_audio_info(audio_data)
            
            # Check if we can read the audio
            if audio_info['duration'] <= 0:
                return False
            
            # Check reasonable sample rate
            sample_rate = audio_info.get('sample_rate', 0)
            if sample_rate < 8000 or sample_rate > 48000:
                logger.warning(f"Unusual sample rate: {sample_rate} Hz")
            
            # Check reasonable duration
            duration = audio_info['duration']
            if duration > 300:  # 5 minutes
                logger.warning(f"Very long audio: {duration} seconds")
            
            return True
            
        except Exception as e:
            logger.error(f"Audio validation failed: {e}")
            return False
    
    async def convert_audio_format(self, audio_data: bytes, target_format: str = "wav",
                                 sample_rate: Optional[int] = None, 
                                 channels: Optional[int] = None) -> bytes:
        """Convert audio to target format."""
        try:
            # Load audio with pydub
            audio = AudioSegment.from_file(io.BytesIO(audio_data))
            
            # Set target parameters
            target_sample_rate = sample_rate or self.target_sample_rate
            target_channels = channels or self.target_channels
            
            # Convert sample rate
            if audio.frame_rate != target_sample_rate:
                audio = audio.set_frame_rate(target_sample_rate)
                logger.debug(f"Converted sample rate to {target_sample_rate} Hz")
            
            # Convert to mono if needed
            if audio.channels != target_channels:
                if target_channels == 1:
                    audio = audio.set_channels(1)
                logger.debug(f"Converted to {target_channels} channel(s)")
            
            # Normalize audio levels
            audio = self._normalize_audio(audio)
            
            # Export to target format
            output_buffer = io.BytesIO()
            
            if target_format.lower() == 'wav':
                audio.export(output_buffer, format="wav", parameters=["-ac", "1"])
            else:
                audio.export(output_buffer, format=target_format)
            
            output_buffer.seek(0)
            result = output_buffer.read()
            
            logger.debug(f"Audio converted to {target_format}: {len(result)} bytes")
            return result
            
        except Exception as e:
            logger.error(f"Audio format conversion failed: {e}")
            raise SpeechProcessingError(f"Audio conversion failed: {e}")
    
    async def enhance_audio_quality(self, audio_data: bytes) -> bytes:
        """Enhance audio quality (noise reduction, normalization)."""
        try:
            # Load audio with librosa for advanced processing
            audio_segment = AudioSegment.from_file(io.BytesIO(audio_data))
            
            # Convert to numpy array for librosa processing
            samples = np.array(audio_segment.get_array_of_samples())
            if audio_segment.channels == 2:
                samples = samples.reshape((-1, 2))
                samples = samples.mean(axis=1)  # Convert to mono
            
            # Normalize to float32
            samples = samples.astype(np.float32) / np.iinfo(samples.dtype).max
            
            # Apply noise reduction using spectral gating
            samples_enhanced = await self._reduce_noise(samples, audio_segment.frame_rate)
            
            # Apply dynamic range compression
            samples_enhanced = self._apply_compression(samples_enhanced)
            
            # Convert back to audio segment
            samples_int = (samples_enhanced * np.iinfo(np.int16).max).astype(np.int16)
            enhanced_audio = AudioSegment(
                samples_int.tobytes(),
                frame_rate=audio_segment.frame_rate,
                sample_width=2,
                channels=1
            )
            
            # Normalize levels
            enhanced_audio = self._normalize_audio(enhanced_audio)
            
            # Export enhanced audio
            output_buffer = io.BytesIO()
            enhanced_audio.export(output_buffer, format="wav")
            output_buffer.seek(0)
            
            result = output_buffer.read()
            logger.debug(f"Audio enhanced: {len(audio_data)} -> {len(result)} bytes")
            return result
            
        except Exception as e:
            logger.warning(f"Audio enhancement failed: {e}, returning original audio")
            return audio_data
    
    def get_audio_info(self, audio_data: bytes) -> Dict[str, Any]:
        """Get audio metadata (duration, sample rate, etc.)."""
        try:
            audio = AudioSegment.from_file(io.BytesIO(audio_data))
            
            info = {
                'duration': len(audio) / 1000.0,  # Convert ms to seconds
                'sample_rate': audio.frame_rate,
                'channels': audio.channels,
                'sample_width': audio.sample_width,
                'frame_count': audio.frame_count(),
                'max_possible_amplitude': audio.max_possible_amplitude,
                'size_bytes': len(audio_data)
            }
            
            # Calculate additional metrics
            if hasattr(audio, 'dBFS'):
                info['db_level'] = audio.dBFS
            
            # Estimate bitrate
            if info['duration'] > 0:
                info['estimated_bitrate'] = (len(audio_data) * 8) / info['duration']
            
            return info
            
        except Exception as e:
            logger.error(f"Failed to get audio info: {e}")
            raise AudioValidationError(f"Cannot read audio metadata: {e}")
    
    def _normalize_audio(self, audio: AudioSegment) -> AudioSegment:
        """Normalize audio levels."""
        try:
            # Target level in dBFS (decibels relative to full scale)
            target_dBFS = -20.0
            
            # Calculate current level
            current_dBFS = audio.dBFS
            
            # Calculate gain needed
            if current_dBFS < -60:  # Very quiet audio
                gain = target_dBFS - current_dBFS
                gain = min(gain, 20)  # Limit gain to prevent distortion
            elif current_dBFS > -6:  # Very loud audio
                gain = target_dBFS - current_dBFS
            else:
                gain = 0  # Audio level is acceptable
            
            if abs(gain) > 1:  # Only apply gain if significant
                audio = audio + gain
                logger.debug(f"Applied gain: {gain:.1f} dB")
            
            return audio
            
        except Exception as e:
            logger.warning(f"Audio normalization failed: {e}")
            return audio
    
    async def _reduce_noise(self, samples: np.ndarray, sample_rate: int) -> np.ndarray:
        """Apply noise reduction using spectral gating."""
        try:
            # Run in executor to avoid blocking
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self._spectral_gating, samples, sample_rate)
            
        except Exception as e:
            logger.warning(f"Noise reduction failed: {e}")
            return samples
    
    def _spectral_gating(self, samples: np.ndarray, sample_rate: int) -> np.ndarray:
        """Apply spectral gating for noise reduction."""
        try:
            # Compute STFT
            stft = librosa.stft(samples, hop_length=512, n_fft=2048)
            magnitude = np.abs(stft)
            phase = np.angle(stft)
            
            # Estimate noise floor from first 0.5 seconds
            noise_frames = int(0.5 * sample_rate / 512)  # 512 is hop_length
            noise_profile = np.median(magnitude[:, :noise_frames], axis=1, keepdims=True)
            
            # Create spectral gate
            gate_threshold = noise_profile * 2.0  # 6dB above noise floor
            gate = magnitude > gate_threshold
            
            # Apply gate with smooth transitions
            gate_smooth = self._smooth_gate(gate)
            magnitude_gated = magnitude * gate_smooth
            
            # Reconstruct audio
            stft_gated = magnitude_gated * np.exp(1j * phase)
            samples_clean = librosa.istft(stft_gated, hop_length=512)
            
            return samples_clean
            
        except Exception as e:
            logger.warning(f"Spectral gating failed: {e}")
            return samples
    
    def _smooth_gate(self, gate: np.ndarray) -> np.ndarray:
        """Smooth the spectral gate to avoid artifacts."""
        try:
            # Apply median filter to reduce isolated noise
            from scipy import ndimage
            gate_smooth = ndimage.median_filter(gate.astype(float), size=(3, 3))
            
            # Apply Gaussian smoothing for gradual transitions
            gate_smooth = ndimage.gaussian_filter(gate_smooth, sigma=1.0)
            
            # Ensure minimum gate value to preserve some signal
            gate_smooth = np.maximum(gate_smooth, 0.1)
            
            return gate_smooth
            
        except ImportError:
            logger.warning("scipy not available, using simple gate smoothing")
            # Simple smoothing without scipy
            gate_float = gate.astype(float)
            gate_smooth = np.maximum(gate_float, 0.1)
            return gate_smooth
        except Exception as e:
            logger.warning(f"Gate smoothing failed: {e}")
            return gate.astype(float)
    
    def _apply_compression(self, samples: np.ndarray, threshold: float = 0.5, 
                         ratio: float = 4.0) -> np.ndarray:
        """Apply dynamic range compression."""
        try:
            # Simple compressor implementation
            abs_samples = np.abs(samples)
            
            # Find samples above threshold
            above_threshold = abs_samples > threshold
            
            if np.any(above_threshold):
                # Calculate compression
                excess = abs_samples[above_threshold] - threshold
                compressed_excess = excess / ratio
                
                # Apply compression while preserving sign
                compressed_samples = samples.copy()
                compressed_samples[above_threshold] = (
                    np.sign(samples[above_threshold]) * 
                    (threshold + compressed_excess)
                )
                
                return compressed_samples
            
            return samples
            
        except Exception as e:
            logger.warning(f"Audio compression failed: {e}")
            return samples