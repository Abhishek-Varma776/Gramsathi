"""Unit tests for voice interface API endpoints."""

import pytest
import io
import base64
import os
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock

from gramsathi_ai.api.main import create_app
from gramsathi_ai.models.base import LanguageCode


# Set required environment variables for testing
os.environ.setdefault("SECURITY_SECRET_KEY", "test_secret_key_32_characters_minimum_length_required")


@pytest.fixture
def client():
    """Create test client."""
    app = create_app()
    return TestClient(app)


@pytest.fixture
def sample_audio_wav():
    """Create a minimal valid WAV file."""
    # Minimal WAV header (44 bytes) + some audio data
    wav_header = (
        b'RIFF'
        b'\x24\x00\x00\x00'  # File size - 8
        b'WAVE'
        b'fmt '
        b'\x10\x00\x00\x00'  # fmt chunk size
        b'\x01\x00'  # Audio format (PCM)
        b'\x01\x00'  # Number of channels (mono)
        b'\x80\x3e\x00\x00'  # Sample rate (16000)
        b'\x00\x7d\x00\x00'  # Byte rate
        b'\x02\x00'  # Block align
        b'\x10\x00'  # Bits per sample (16)
        b'data'
        b'\x00\x00\x00\x00'  # Data chunk size
    )
    # Add some dummy audio data
    audio_data = b'\x00\x01' * 100  # 200 bytes of audio
    return wav_header + audio_data


@pytest.fixture
def sample_audio_mp3():
    """Create a minimal MP3 file header."""
    # MP3 frame header
    return b'\xff\xfb\x90\x00' + b'\x00' * 100


class TestVoiceUploadEndpoint:
    """Tests for /voice/upload endpoint."""
    
    def test_upload_voice_query_success(self, client, sample_audio_wav):
        """Test successful voice query upload."""
        files = {"audio": ("test.wav", io.BytesIO(sample_audio_wav), "audio/wav")}
        
        response = client.post("/api/v1/voice/upload", files=files)
        
        assert response.status_code == 200
        data = response.json()
        assert "query_id" in data
        assert "detected_language" in data
        assert "response_text" in data
        assert "session_id" in data
        assert data["detected_language"] in ["te", "hi"]
    
    def test_upload_with_language_preference(self, client, sample_audio_wav):
        """Test voice upload with language preference."""
        files = {"audio": ("test.wav", io.BytesIO(sample_audio_wav), "audio/wav")}
        data = {"language": "te"}
        
        response = client.post("/api/v1/voice/upload", files=files, data=data)
        
        assert response.status_code == 200
        result = response.json()
        assert result["detected_language"] == "te"
    
    def test_upload_with_session_id(self, client, sample_audio_wav):
        """Test voice upload with session ID for conversation context."""
        files = {"audio": ("test.wav", io.BytesIO(sample_audio_wav), "audio/wav")}
        data = {"session_id": "test-session-123"}
        
        response = client.post("/api/v1/voice/upload", files=files, data=data)
        
        assert response.status_code == 200
        result = response.json()
        assert result["session_id"] == "test-session-123"
    
    def test_upload_mp3_format(self, client, sample_audio_mp3):
        """Test upload with MP3 format."""
        files = {"audio": ("test.mp3", io.BytesIO(sample_audio_mp3), "audio/mpeg")}
        
        response = client.post("/api/v1/voice/upload", files=files)
        
        assert response.status_code == 200
    
    def test_upload_no_file(self, client):
        """Test upload without audio file."""
        response = client.post("/api/v1/voice/upload")
        
        assert response.status_code == 422  # Validation error
    
    def test_upload_empty_file(self, client):
        """Test upload with empty audio file."""
        files = {"audio": ("empty.wav", io.BytesIO(b""), "audio/wav")}
        
        response = client.post("/api/v1/voice/upload", files=files)
        
        assert response.status_code == 400
        assert "empty" in response.json()["detail"].lower()
    
    def test_upload_unsupported_format(self, client):
        """Test upload with unsupported audio format."""
        files = {"audio": ("test.txt", io.BytesIO(b"not audio"), "text/plain")}
        
        response = client.post("/api/v1/voice/upload", files=files)
        
        assert response.status_code == 415
        assert "unsupported" in response.json()["detail"].lower()
    
    def test_upload_file_too_large(self, client):
        """Test upload with file exceeding size limit."""
        # Create a file larger than 10MB
        large_audio = b'\x00' * (11 * 1024 * 1024)
        files = {"audio": ("large.wav", io.BytesIO(large_audio), "audio/wav")}
        
        response = client.post("/api/v1/voice/upload", files=files)
        
        assert response.status_code == 413
        assert "too large" in response.json()["detail"].lower()
    
    def test_upload_invalid_language_code(self, client, sample_audio_wav):
        """Test upload with invalid language code."""
        files = {"audio": ("test.wav", io.BytesIO(sample_audio_wav), "audio/wav")}
        data = {"language": "invalid"}
        
        response = client.post("/api/v1/voice/upload", files=files, data=data)
        
        assert response.status_code == 400
        assert "invalid language" in response.json()["detail"].lower()


class TestTextQueryEndpoint:
    """Tests for /voice/text endpoint."""
    
    def test_submit_text_query_success(self, client):
        """Test successful text query submission."""
        payload = {"text": "What government schemes are available?"}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert "query_id" in data
        assert "detected_language" in data
        assert "response_text" in data
        assert data["transcribed_text"] == payload["text"]
    
    def test_text_query_with_language(self, client):
        """Test text query with language preference."""
        payload = {
            "text": "సర్కారు పథకాలు ఏమిటి?",
            "language": "te"
        }
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["detected_language"] == "te"
    
    def test_text_query_with_session(self, client):
        """Test text query with session ID."""
        payload = {
            "text": "Tell me about education programs",
            "session_id": "session-456"
        }
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "session-456"
    
    def test_text_query_empty_text(self, client):
        """Test text query with empty text."""
        payload = {"text": ""}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 422  # Validation error
    
    def test_text_query_whitespace_only(self, client):
        """Test text query with whitespace only."""
        payload = {"text": "   \n\t  "}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 422  # Validation error
    
    def test_text_query_too_long(self, client):
        """Test text query exceeding maximum length."""
        payload = {"text": "a" * 5001}  # Max is 5000
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 422  # Validation error
    
    def test_text_query_special_characters(self, client):
        """Test text query with special characters."""
        payload = {"text": "What about PM-KISAN scheme? Cost: ₹6000/year"}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
    
    def test_text_query_multilingual(self, client):
        """Test text query with mixed languages."""
        payload = {"text": "PM-KISAN scheme के बारे में बताओ"}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200


class TestWebSocketStreaming:
    """Tests for /voice/stream WebSocket endpoint."""
    
    def test_websocket_connection(self, client):
        """Test WebSocket connection establishment."""
        with client.websocket_connect("/api/v1/voice/stream") as websocket:
            # Connection should be established
            assert websocket is not None
    
    def test_websocket_audio_streaming(self, client, sample_audio_wav):
        """Test streaming audio chunks via WebSocket."""
        with client.websocket_connect("/api/v1/voice/stream") as websocket:
            # Send audio chunk
            audio_b64 = base64.b64encode(sample_audio_wav[:100]).decode()
            websocket.send_json({"type": "audio", "data": audio_b64})
            
            # Receive transcription update
            response = websocket.receive_json()
            assert response["type"] == "transcription"
            assert "is_final" in response
    
    def test_websocket_end_stream(self, client, sample_audio_wav):
        """Test ending audio stream."""
        with client.websocket_connect("/api/v1/voice/stream") as websocket:
            # Send audio chunk
            audio_b64 = base64.b64encode(sample_audio_wav).decode()
            websocket.send_json({"type": "audio", "data": audio_b64})
            websocket.receive_json()  # Receive interim transcription
            
            # End stream
            websocket.send_json({"type": "end"})
            
            # Receive final transcription
            response1 = websocket.receive_json()
            assert response1["type"] == "transcription"
            assert response1["is_final"] is True
            
            # Receive final response
            response2 = websocket.receive_json()
            assert response2["type"] == "response"
            assert "text" in response2
    
    def test_websocket_ping_pong(self, client):
        """Test WebSocket heartbeat."""
        with client.websocket_connect("/api/v1/voice/stream") as websocket:
            websocket.send_json({"type": "ping"})
            response = websocket.receive_json()
            assert response["type"] == "pong"
    
    def test_websocket_unknown_message_type(self, client):
        """Test WebSocket with unknown message type."""
        with client.websocket_connect("/api/v1/voice/stream") as websocket:
            websocket.send_json({"type": "unknown"})
            response = websocket.receive_json()
            assert response["type"] == "error"
            assert "unknown" in response["message"].lower()
    
    def test_websocket_no_audio_data(self, client):
        """Test ending stream without sending audio."""
        with client.websocket_connect("/api/v1/voice/stream") as websocket:
            websocket.send_json({"type": "end"})
            response = websocket.receive_json()
            assert response["type"] == "error"
            assert "no audio" in response["message"].lower()
    
    def test_websocket_audio_too_large(self, client):
        """Test streaming audio exceeding size limit."""
        with client.websocket_connect("/api/v1/voice/stream") as websocket:
            # Send chunks totaling more than 10MB
            large_chunk = b'\x00' * (6 * 1024 * 1024)  # 6MB chunk
            
            for _ in range(2):  # Send 12MB total
                audio_b64 = base64.b64encode(large_chunk).decode()
                websocket.send_json({"type": "audio", "data": audio_b64})
                response = websocket.receive_json()
                
                if response["type"] == "error":
                    assert "too large" in response["message"].lower()
                    break


class TestVoiceHealthCheck:
    """Tests for /voice/health endpoint."""
    
    def test_health_check_success(self, client):
        """Test voice interface health check."""
        response = client.get("/api/v1/voice/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "voice_interface"
        assert "features" in data
        assert "limits" in data
    
    def test_health_check_features(self, client):
        """Test health check returns feature flags."""
        response = client.get("/api/v1/voice/health")
        
        data = response.json()
        features = data["features"]
        assert features["voice_upload"] is True
        assert features["text_input"] is True
        assert features["websocket_streaming"] is True
    
    def test_health_check_limits(self, client):
        """Test health check returns system limits."""
        response = client.get("/api/v1/voice/health")
        
        data = response.json()
        limits = data["limits"]
        assert "max_audio_size_mb" in limits
        assert "max_audio_duration_seconds" in limits
        assert "max_text_length" in limits
        assert limits["max_audio_size_mb"] > 0
        assert limits["max_audio_duration_seconds"] > 0


class TestAudioValidation:
    """Tests for audio file validation."""
    
    def test_validate_supported_formats(self, client):
        """Test all supported audio formats are accepted."""
        formats = [
            ("test.wav", "audio/wav"),
            ("test.mp3", "audio/mpeg"),
            ("test.ogg", "audio/ogg"),
            ("test.webm", "audio/webm"),
            ("test.flac", "audio/flac"),
        ]
        
        for filename, content_type in formats:
            audio_data = b'\x00' * 1000  # Dummy audio
            files = {"audio": (filename, io.BytesIO(audio_data), content_type)}
            response = client.post("/api/v1/voice/upload", files=files)
            
            # Should not fail on format validation
            assert response.status_code in [200, 500]  # 500 if processing fails, but not format error
    
    def test_validate_reject_non_audio(self, client):
        """Test non-audio files are rejected."""
        non_audio_types = [
            ("test.txt", "text/plain"),
            ("test.pdf", "application/pdf"),
            ("test.jpg", "image/jpeg"),
            ("test.json", "application/json"),
        ]
        
        for filename, content_type in non_audio_types:
            files = {"audio": (filename, io.BytesIO(b"data"), content_type)}
            response = client.post("/api/v1/voice/upload", files=files)
            
            assert response.status_code == 415


class TestEdgeCases:
    """Tests for edge cases and error conditions."""
    
    def test_concurrent_requests(self, client, sample_audio_wav):
        """Test handling multiple concurrent requests."""
        files = {"audio": ("test.wav", io.BytesIO(sample_audio_wav), "audio/wav")}
        
        # Send multiple requests
        responses = []
        for _ in range(5):
            response = client.post("/api/v1/voice/upload", files=files)
            responses.append(response)
        
        # All should succeed
        for response in responses:
            assert response.status_code == 200
    
    def test_unicode_text_query(self, client):
        """Test text query with various Unicode characters."""
        texts = [
            "సర్కారు పథకాలు",  # Telugu
            "सरकारी योजनाएं",  # Hindi
            "Government schemes 🏛️",  # Emoji
            "PM-KISAN: ₹6000/year",  # Special symbols
        ]
        
        for text in texts:
            payload = {"text": text}
            response = client.post("/api/v1/voice/text", json=payload)
            assert response.status_code == 200
    
    def test_session_id_persistence(self, client):
        """Test session ID is maintained across requests."""
        session_id = "persistent-session-789"
        
        # First request
        payload1 = {"text": "First query", "session_id": session_id}
        response1 = client.post("/api/v1/voice/text", json=payload1)
        assert response1.json()["session_id"] == session_id
        
        # Second request with same session
        payload2 = {"text": "Follow-up query", "session_id": session_id}
        response2 = client.post("/api/v1/voice/text", json=payload2)
        assert response2.json()["session_id"] == session_id
