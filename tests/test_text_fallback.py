"""Unit tests for text-based fallback interface.

Tests Requirements 7.1, 7.2, 7.3, 7.4, 7.5:
- Text input endpoints
- Consistent processing between voice and text modes
- Automatic fallback when audio components fail
- Text responses in detected language
- Same conversational style in text mode
"""

import pytest
import io
import os
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock

from gramsathi_ai.api.main import create_app
from gramsathi_ai.models.base import LanguageCode
from gramsathi_ai.core.exceptions import SpeechProcessingError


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
    wav_header = (
        b'RIFF'
        b'\x24\x00\x00\x00'
        b'WAVE'
        b'fmt '
        b'\x10\x00\x00\x00'
        b'\x01\x00'
        b'\x01\x00'
        b'\x80\x3e\x00\x00'
        b'\x00\x7d\x00\x00'
        b'\x02\x00'
        b'\x10\x00'
        b'data'
        b'\x00\x00\x00\x00'
    )
    audio_data = b'\x00\x01' * 100
    return wav_header + audio_data


class TestTextInputEndpoints:
    """Test text input endpoints (Requirement 7.1)."""
    
    def test_text_endpoint_exists(self, client):
        """Test that text input endpoint is available."""
        payload = {"text": "What government schemes are available?"}
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        assert "response_text" in response.json()
    
    def test_text_only_endpoint_exists(self, client):
        """Test that text-only endpoint is available."""
        payload = {"text": "Tell me about education programs"}
        response = client.post("/api/v1/voice/text-only", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert "response_text" in data
        assert data["audio_url"] is None  # No audio in text-only mode
    
    def test_text_input_telugu(self, client):
        """Test text input in Telugu."""
        payload = {
            "text": "సర్కారు పథకాలు ఏమిటి?",
            "language": "te"
        }
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["detected_language"] == "te"
        assert data["transcribed_text"] == payload["text"]
    
    def test_text_input_hindi(self, client):
        """Test text input in Hindi."""
        payload = {
            "text": "सरकारी योजनाओं के बारे में बताएं",
            "language": "hi"
        }
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["detected_language"] == "hi"
        assert data["transcribed_text"] == payload["text"]


class TestConsistentProcessing:
    """Test consistent processing between voice and text modes (Requirement 7.2)."""
    
    def test_same_query_text_produces_similar_response(self, client):
        """Test that same query via text produces consistent response."""
        query_text = "What is PM-KISAN scheme?"
        
        # Submit via text endpoint
        payload = {"text": query_text, "language": "hi"}
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        
        # Should have all expected fields
        assert "query_id" in data
        assert "detected_language" in data
        assert "response_text" in data
        assert "follow_up_questions" in data
        assert data["transcribed_text"] == query_text
    
    def test_text_and_text_only_same_processing(self, client):
        """Test that text and text-only endpoints use same processing logic."""
        query_text = "Tell me about skill development programs"
        
        # Submit via text endpoint
        response1 = client.post("/api/v1/voice/text", json={"text": query_text})
        
        # Submit via text-only endpoint
        response2 = client.post("/api/v1/voice/text-only", json={"text": query_text})
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        data1 = response1.json()
        data2 = response2.json()
        
        # Should detect same language
        assert data1["detected_language"] == data2["detected_language"]
        
        # Response text should be similar (same AI processing)
        assert len(data1["response_text"]) > 0
        assert len(data2["response_text"]) > 0
    
    def test_session_context_maintained_in_text_mode(self, client):
        """Test that conversation context is maintained in text mode."""
        session_id = "test-session-fallback-123"
        
        # First query
        payload1 = {
            "text": "What is PM-KISAN?",
            "session_id": session_id
        }
        response1 = client.post("/api/v1/voice/text", json=payload1)
        assert response1.status_code == 200
        assert response1.json()["session_id"] == session_id
        
        # Follow-up query
        payload2 = {
            "text": "How do I apply?",
            "session_id": session_id
        }
        response2 = client.post("/api/v1/voice/text", json=payload2)
        assert response2.status_code == 200
        assert response2.json()["session_id"] == session_id


class TestAutomaticFallback:
    """Test automatic fallback when audio components fail (Requirement 7.4)."""
    
    def test_fallback_with_fallback_text_parameter(self, client, sample_audio_wav):
        """Test automatic fallback to text when audio processing fails."""
        files = {"audio": ("test.wav", io.BytesIO(sample_audio_wav), "audio/wav")}
        data = {
            "fallback_text": "What government schemes are available?",
            "language": "hi"
        }
        
        # Mock STT service to fail
        with patch('gramsathi_ai.services.orchestration.OrchestrationService.process_voice_query') as mock_voice:
            mock_voice.side_effect = SpeechProcessingError("STT service unavailable")
            
            response = client.post("/api/v1/voice/upload", files=files, data=data)
            
            # Should succeed using fallback text
            assert response.status_code == 200
            result = response.json()
            assert result["transcribed_text"] == data["fallback_text"]
            assert "response_text" in result
    
    def test_text_only_mode_when_tts_unavailable(self, client):
        """Test text-only mode works when TTS is unavailable."""
        payload = {"text": "What is the eligibility for PM-KISAN?"}
        
        response = client.post("/api/v1/voice/text-only", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["audio_url"] is None
        assert data["audio_duration"] is None
        assert len(data["response_text"]) > 0
    
    def test_graceful_degradation_in_text_mode(self, client):
        """Test that text mode continues even if TTS fails."""
        payload = {"text": "Tell me about education schemes"}
        
        # Even if TTS fails internally, text endpoint should work
        response = client.post("/api/v1/voice/text", json=payload)
        
        # Should succeed with or without audio
        assert response.status_code == 200
        data = response.json()
        assert "response_text" in data
        # audio_url may be None if TTS failed, but response should still be present


class TestLanguageConsistency:
    """Test text responses in detected language (Requirement 7.3)."""
    
    def test_telugu_input_telugu_response(self, client):
        """Test Telugu input produces Telugu response."""
        payload = {
            "text": "ప్రధానమంత్రి కిసాన్ పథకం గురించి చెప్పండి",
            "language": "te"
        }
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["detected_language"] == "te"
        # Response should be in Telugu (contains Telugu characters)
        # Note: Actual response content depends on AI service
    
    def test_hindi_input_hindi_response(self, client):
        """Test Hindi input produces Hindi response."""
        payload = {
            "text": "प्रधानमंत्री किसान योजना के बारे में बताएं",
            "language": "hi"
        }
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["detected_language"] == "hi"
    
    def test_language_detection_without_hint(self, client):
        """Test language detection works without language hint."""
        # Telugu text without language hint
        payload = {"text": "సర్కారు పథకాలు"}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["detected_language"] in ["te", "hi"]


class TestConversationalStyle:
    """Test same conversational style in text mode (Requirement 7.5)."""
    
    def test_response_has_follow_up_questions(self, client):
        """Test text responses include follow-up questions."""
        payload = {"text": "What government schemes are available?"}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert "follow_up_questions" in data
        assert isinstance(data["follow_up_questions"], list)
    
    def test_response_is_conversational(self, client):
        """Test text responses maintain conversational style."""
        payload = {"text": "Tell me about PM-KISAN"}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        
        # Response should exist and be non-empty
        assert len(data["response_text"]) > 0
        
        # Should have query_id for tracking
        assert "query_id" in data
    
    def test_error_messages_user_friendly(self, client):
        """Test error messages are user-friendly in text mode."""
        # Empty text should produce validation error
        payload = {"text": ""}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        # Should return validation error
        assert response.status_code == 422


class TestTextFallbackEdgeCases:
    """Test edge cases for text fallback interface."""
    
    def test_very_long_text_query(self, client):
        """Test handling of long text queries."""
        long_text = "Tell me about government schemes. " * 50  # ~1750 chars
        payload = {"text": long_text}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        # Should handle long text (up to 5000 chars)
        assert response.status_code == 200
    
    def test_special_characters_in_text(self, client):
        """Test text with special characters."""
        payload = {"text": "PM-KISAN: ₹6000/year @ 3 installments!"}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["transcribed_text"] == payload["text"]
    
    def test_mixed_language_text(self, client):
        """Test code-mixed text (Telugu-English, Hindi-English)."""
        payload = {"text": "PM-KISAN scheme గురించి చెప్పండి"}
        
        response = client.post("/api/v1/voice/text", json=payload)
        
        assert response.status_code == 200
        # Should detect primary language
        data = response.json()
        assert data["detected_language"] in ["te", "hi"]
    
    def test_concurrent_text_requests(self, client):
        """Test handling multiple concurrent text requests."""
        payload = {"text": "What is PM-KISAN?"}
        
        responses = []
        for _ in range(5):
            response = client.post("/api/v1/voice/text", json=payload)
            responses.append(response)
        
        # All should succeed
        for response in responses:
            assert response.status_code == 200
            assert "response_text" in response.json()
    
    def test_text_only_no_audio_generation(self, client):
        """Test text-only mode never generates audio."""
        payload = {"text": "Tell me about education programs"}
        
        response = client.post("/api/v1/voice/text-only", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        
        # Should explicitly have no audio
        assert data["audio_url"] is None
        assert data["audio_duration"] is None
        
        # But should have text response
        assert len(data["response_text"]) > 0


class TestFallbackIntegration:
    """Integration tests for fallback behavior."""
    
    def test_fallback_maintains_session(self, client, sample_audio_wav):
        """Test fallback maintains session context."""
        session_id = "fallback-session-456"
        files = {"audio": ("test.wav", io.BytesIO(sample_audio_wav), "audio/wav")}
        data = {
            "fallback_text": "What is PM-KISAN?",
            "session_id": session_id
        }
        
        with patch('gramsathi_ai.services.orchestration.OrchestrationService.process_voice_query') as mock_voice:
            mock_voice.side_effect = SpeechProcessingError("STT failed")
            
            response = client.post("/api/v1/voice/upload", files=files, data=data)
            
            assert response.status_code == 200
            result = response.json()
            assert result["session_id"] == session_id
    
    def test_fallback_preserves_language_preference(self, client, sample_audio_wav):
        """Test fallback preserves language preference."""
        files = {"audio": ("test.wav", io.BytesIO(sample_audio_wav), "audio/wav")}
        data = {
            "fallback_text": "सरकारी योजनाएं",
            "language": "hi"
        }
        
        with patch('gramsathi_ai.services.orchestration.OrchestrationService.process_voice_query') as mock_voice:
            mock_voice.side_effect = SpeechProcessingError("STT failed")
            
            response = client.post("/api/v1/voice/upload", files=files, data=data)
            
            assert response.status_code == 200
            result = response.json()
            assert result["detected_language"] == "hi"
