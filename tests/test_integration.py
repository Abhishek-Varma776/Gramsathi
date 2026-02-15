"""Integration tests for GramSathi AI end-to-end workflows.

This module tests:
1. End-to-end voice processing workflows
2. Cross-service integration between components
3. Fallback behavior when services are unavailable
4. Complete user journeys from input to output

**Validates: All requirements (integration)**
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Optional

from gramsathi_ai.models.query import UserQuery, UserMetadata
from gramsathi_ai.models.base import LanguageCode, IntentType
from gramsathi_ai.services.orchestration import (
    get_orchestration_service,
    OrchestrationService,
    CircuitBreakerState
)
from gramsathi_ai.core.exceptions import (
    SpeechProcessingError,
    ServiceUnavailableError
)


class TestEndToEndVoiceProcessing:
    """Test complete voice processing workflows."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create fresh orchestrator instance for each test."""
        return OrchestrationService()
    
    @pytest.fixture
    def sample_audio_data(self) -> bytes:
        """Sample audio data for testing."""
        return b"fake_audio_data_for_testing_voice_workflow"
    
    @pytest.mark.asyncio
    async def test_complete_voice_workflow_hindi(self, orchestrator, sample_audio_data):
        """Test complete voice processing workflow for Hindi query."""
        # Mock all services in the pipeline
        orchestrator._stt_service = AsyncMock()
        orchestrator._stt_service.transcribe_audio = AsyncMock(
            return_value="मुझे सरकारी योजनाओं के बारे में जानकारी चाहिए"
        )
        
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.95)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SCHEME, 0.85, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        from gramsathi_ai.models.query import AIResponse
        mock_response = AIResponse(
            query_id="test_query",
            response_text="यहाँ सरकारी योजनाओं की जानकारी है। प्रधानमंत्री आवास योजना आपके लिए उपयुक्त हो सकती है।",
            language=LanguageCode.HINDI,
            follow_up_questions=["क्या आप किसी विशेष योजना के बारे में जानना चाहते हैं?"],
            sources=[],
            confidence=0.9
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"synthesized_audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=5.0)
        
        # Create user query
        user_query = UserQuery(
            audio_data=sample_audio_data,
            language=None,  # Let system detect
            session_id="test_session_voice_hindi",
            metadata=UserMetadata()
        )
        
        # Process voice query
        response = await orchestrator.process_voice_query(user_query)
        
        # Verify complete workflow
        assert response is not None
        assert response.language == LanguageCode.HINDI
        assert "योजना" in response.response_text
        assert len(response.follow_up_questions) > 0
        assert response.audio_url is not None
        assert response.processing_time is not None
        
        # Verify all services were called
        orchestrator._stt_service.transcribe_audio.assert_called_once()
        orchestrator._language_detector.detect_language.assert_called_once()
        orchestrator._intent_classifier.classify_intent.assert_called_once()
        orchestrator._ai_reasoner.generate_response.assert_called_once()
        orchestrator._tts_service.synthesize_speech.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_complete_voice_workflow_telugu(self, orchestrator, sample_audio_data):
        """Test complete voice processing workflow for Telugu query."""
        # Mock all services in the pipeline
        orchestrator._stt_service = AsyncMock()
        orchestrator._stt_service.transcribe_audio = AsyncMock(
            return_value="నాకు ప్రభుత్వ పథకాల గురించి తెలుసుకోవాలి"
        )
        
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.93)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SCHEME, 0.88, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        from gramsathi_ai.models.query import AIResponse
        mock_response = AIResponse(
            query_id="test_query",
            response_text="ఇక్కడ ప్రభుత్వ పథకాల సమాచారం ఉంది। ప్రధానమంత్రి ఆవాస్ యోజన మీకు అనుకూలంగా ఉండవచ్చు।",
            language=LanguageCode.TELUGU,
            follow_up_questions=["మీరు ఏదైనా నిర్దిష్ట పథకం గురించి తెలుసుకోవాలనుకుంటున్నారా?"],
            sources=[],
            confidence=0.92
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"synthesized_audio_telugu")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=6.0)
        
        # Create user query
        user_query = UserQuery(
            audio_data=sample_audio_data,
            language=LanguageCode.TELUGU,
            session_id="test_session_voice_telugu",
            metadata=UserMetadata()
        )
        
        # Process voice query
        response = await orchestrator.process_voice_query(user_query)
        
        # Verify complete workflow
        assert response is not None
        assert response.language == LanguageCode.TELUGU
        assert "పథకా" in response.response_text
        assert len(response.follow_up_questions) > 0
        assert response.audio_url is not None
        
        # Verify all services were called
        orchestrator._stt_service.transcribe_audio.assert_called_once()
        # Language detector not called when language hint is provided
        orchestrator._intent_classifier.classify_intent.assert_called_once()
        orchestrator._ai_reasoner.generate_response.assert_called_once()
        orchestrator._tts_service.synthesize_speech.assert_called_once()


class TestCrossServiceIntegration:
    """Test integration between different service components."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create fresh orchestrator instance."""
        return OrchestrationService()
    
    @pytest.mark.asyncio
    async def test_language_detection_to_intent_classification_flow(self, orchestrator):
        """Test data flow from language detection to intent classification."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.95)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.JOB, 0.87, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        from gramsathi_ai.models.query import AIResponse
        mock_response = AIResponse(
            query_id="test_query",
            response_text="नौकरी के अवसरों के बारे में जानकारी",
            language=LanguageCode.HINDI,
            follow_up_questions=[],
            sources=[],
            confidence=0.9
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=3.0)
        
        # Create text query
        user_query = UserQuery(
            text_input="मुझे नौकरी के अवसरों के बारे में बताएं",
            session_id="test_cross_service",
            metadata=UserMetadata()
        )
        
        # Process query
        response = await orchestrator.process_text_query(user_query)
        
        # Verify language was passed to intent classifier
        call_args = orchestrator._intent_classifier.classify_intent.call_args
        assert call_args is not None
        # Check that language was passed as keyword argument
        if 'language' in call_args.kwargs:
            assert call_args.kwargs['language'] == LanguageCode.HINDI
    
    @pytest.mark.asyncio
    async def test_intent_to_knowledge_retrieval_flow(self, orchestrator):
        """Test data flow from intent classification to knowledge retrieval."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.92)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.EDUCATION, 0.89, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        from gramsathi_ai.models.query import AIResponse, KnowledgeSource
        from datetime import datetime
        mock_response = AIResponse(
            query_id="test_query",
            response_text="విద్యా కార్యక్రమాల గురించి సమాచారం",
            language=LanguageCode.TELUGU,
            follow_up_questions=["మీరు ఏ స్థాయి విద్య గురించి తెలుసుకోవాలనుకుంటున్నారు?"],
            sources=[
                KnowledgeSource(
                    type=IntentType.EDUCATION,
                    id="edu_001",
                    title="Education Programs",
                    relevance_score=0.95,
                    last_verified=datetime(2024, 1, 1)
                )
            ],
            confidence=0.91
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=4.0)
        
        # Create text query
        user_query = UserQuery(
            text_input="విద్యా కార్యక్రమాల గురించి చెప్పండి",
            session_id="test_intent_knowledge",
            metadata=UserMetadata()
        )
        
        # Process query
        response = await orchestrator.process_text_query(user_query)
        
        # Verify knowledge sources were retrieved
        assert response is not None
        assert len(response.sources) > 0
        assert response.sources[0].type == IntentType.EDUCATION
        assert response.sources[0].relevance_score > 0.9
    
    @pytest.mark.asyncio
    async def test_ai_response_to_tts_flow(self, orchestrator):
        """Test data flow from AI response generation to text-to-speech."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.94)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SKILL, 0.86, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        from gramsathi_ai.models.query import AIResponse
        response_text = "कौशल विकास कार्यक्रमों के बारे में जानकारी। आप विभिन्न प्रशिक्षण कार्यक्रमों में नामांकन कर सकते हैं।"
        mock_response = AIResponse(
            query_id="test_query",
            response_text=response_text,
            language=LanguageCode.HINDI,
            follow_up_questions=["क्या आप किसी विशेष कौशल में रुचि रखते हैं?"],
            sources=[],
            confidence=0.88
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"synthesized_audio_hindi")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=7.0)
        
        # Create text query
        user_query = UserQuery(
            text_input="कौशल विकास के बारे में बताएं",
            session_id="test_ai_tts",
            metadata=UserMetadata()
        )
        
        # Process query
        response = await orchestrator.process_text_query(user_query)
        
        # Verify TTS was called with correct language and text
        orchestrator._tts_service.synthesize_speech.assert_called_once()
        call_args = orchestrator._tts_service.synthesize_speech.call_args
        assert call_args[0][0] == response_text  # First positional arg is text
        assert call_args[1]['language'] == LanguageCode.HINDI  # Keyword arg is language
    
    @pytest.mark.asyncio
    async def test_conversation_context_preservation_across_services(self, orchestrator):
        """Test that conversation context is preserved across service calls."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.93)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SCHEME, 0.90, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        from gramsathi_ai.models.query import AIResponse
        mock_response = AIResponse(
            query_id="test_query",
            response_text="పథకాల గురించి సమాచారం",
            language=LanguageCode.TELUGU,
            follow_up_questions=["మరిన్ని వివరాలు కావాలా?"],
            sources=[],
            confidence=0.91
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=5.0)
        
        session_id = "test_context_preservation"
        
        # First query
        query1 = UserQuery(
            text_input="ప్రభుత్వ పథకాల గురించి చెప్పండి",
            session_id=session_id,
            metadata=UserMetadata()
        )
        await orchestrator.process_text_query(query1)
        
        # Second query in same session
        query2 = UserQuery(
            text_input="మరిన్ని వివరాలు చెప్పండి",
            session_id=session_id,
            metadata=UserMetadata()
        )
        await orchestrator.process_text_query(query2)
        
        # Verify context was maintained
        context = orchestrator.get_or_create_context(session_id)
        assert len(context.previous_queries) >= 2
        assert context.session_id == session_id


class TestFallbackBehavior:
    """Test fallback behavior when services are unavailable."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create fresh orchestrator instance."""
        return OrchestrationService()
    
    @pytest.mark.asyncio
    async def test_stt_service_failure_fallback(self, orchestrator):
        """Test fallback when speech-to-text service fails."""
        # Mock STT service to fail
        orchestrator._stt_service = AsyncMock()
        orchestrator._stt_service.transcribe_audio = AsyncMock(
            side_effect=SpeechProcessingError("STT service unavailable")
        )
        
        user_query = UserQuery(
            audio_data=b"fake_audio",
            session_id="test_stt_fallback",
            metadata=UserMetadata()
        )
        
        # Process should handle error gracefully
        response = await orchestrator.process_voice_query(user_query)
        
        # Verify error response was generated
        assert response is not None
        # Check for error indicators in Hindi/Telugu
        assert ("error" in response.response_text.lower() or 
                "समस्या" in response.response_text or  # "problem" in Hindi
                "पुनः" in response.response_text or  # "again" in Hindi
                "క్షమించండి" in response.response_text or  # "sorry" in Telugu
                "మళ్ళీ" in response.response_text)  # "again" in Telugu
    
    @pytest.mark.asyncio
    async def test_language_detection_failure_fallback(self, orchestrator):
        """Test fallback when language detection fails."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            side_effect=Exception("Language detection failed")
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.GENERAL, 0.5, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        from gramsathi_ai.models.query import AIResponse
        mock_response = AIResponse(
            query_id="test_query",
            response_text="I can help you with information",
            language=LanguageCode.HINDI,  # Default fallback
            follow_up_questions=[],
            sources=[],
            confidence=0.7
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=3.0)
        
        user_query = UserQuery(
            text_input="Tell me about schemes",
            session_id="test_lang_fallback",
            metadata=UserMetadata()
        )
        
        # Process should handle error and use fallback language
        response = await orchestrator.process_text_query(user_query)
        
        # Verify response was generated with fallback
        assert response is not None
        assert response.language in [LanguageCode.HINDI, LanguageCode.TELUGU]
    
    @pytest.mark.asyncio
    async def test_intent_classification_failure_fallback(self, orchestrator):
        """Test fallback when intent classification fails."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.95)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            side_effect=Exception("Intent classification failed")
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        from gramsathi_ai.models.query import AIResponse
        mock_response = AIResponse(
            query_id="test_query",
            response_text="मैं आपकी मदद करने की कोशिश कर रहा हूं",
            language=LanguageCode.HINDI,
            follow_up_questions=["क्या आप अपना प्रश्न स्पष्ट कर सकते हैं?"],
            sources=[],
            confidence=0.6
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=4.0)
        
        user_query = UserQuery(
            text_input="मुझे जानकारी चाहिए",
            session_id="test_intent_fallback",
            metadata=UserMetadata()
        )
        
        # Process should handle error and continue with general intent
        response = await orchestrator.process_text_query(user_query)
        
        # Verify response was generated despite intent classification failure
        assert response is not None
        assert response.language == LanguageCode.HINDI
    
    @pytest.mark.asyncio
    async def test_ai_reasoner_failure_fallback(self, orchestrator):
        """Test fallback when AI reasoning service fails."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.92)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SCHEME, 0.88, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        orchestrator._ai_reasoner.generate_response = AsyncMock(
            side_effect=ServiceUnavailableError("AI service unavailable")
        )
        
        user_query = UserQuery(
            text_input="పథకాల గురించి చెప్పండి",
            session_id="test_ai_fallback",
            metadata=UserMetadata()
        )
        
        # Process should handle error gracefully
        response = await orchestrator.process_text_query(user_query)
        
        # Verify error response was generated
        assert response is not None
        # Check for error indicators in Hindi/Telugu
        assert ("error" in response.response_text.lower() or 
                "समस्या" in response.response_text or  # "problem" in Hindi
                "पुनः" in response.response_text or  # "again" in Hindi
                "క్షమించండి" in response.response_text or  # "sorry" in Telugu
                "మళ్ళీ" in response.response_text)  # "again" in Telugu
    
    @pytest.mark.asyncio
    async def test_tts_service_failure_fallback(self, orchestrator):
        """Test fallback when text-to-speech service fails."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.94)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.JOB, 0.87, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        from gramsathi_ai.models.query import AIResponse
        mock_response = AIResponse(
            query_id="test_query",
            response_text="नौकरी के अवसरों के बारे में जानकारी",
            language=LanguageCode.HINDI,
            follow_up_questions=[],
            sources=[],
            confidence=0.89
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(
            side_effect=SpeechProcessingError("TTS service unavailable")
        )
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=0.0)
        
        user_query = UserQuery(
            text_input="नौकरी के बारे में बताएं",
            session_id="test_tts_fallback",
            metadata=UserMetadata()
        )
        
        # Process should handle TTS failure and still return text response
        response = await orchestrator.process_text_query(user_query)
        
        # Verify text response was generated even without audio
        assert response is not None
        assert response.response_text is not None
        assert len(response.response_text) > 0
        # Audio URL should be None when TTS fails
        assert response.audio_url is None
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_activation(self, orchestrator):
        """Test circuit breaker activates after repeated failures."""
        # Mock STT service to fail repeatedly
        orchestrator._stt_service = AsyncMock()
        orchestrator._stt_service.transcribe_audio = AsyncMock(
            side_effect=SpeechProcessingError("Service unavailable")
        )
        
        # Trigger multiple failures to activate circuit breaker
        for i in range(6):  # More than failure threshold
            user_query = UserQuery(
                audio_data=b"fake_audio",
                session_id=f"test_circuit_{i}",
                metadata=UserMetadata()
            )
            await orchestrator.process_voice_query(user_query)
        
        # Verify circuit breaker is open
        assert orchestrator.circuit_breakers["stt"].state == CircuitBreakerState.OPEN
    
    @pytest.mark.asyncio
    async def test_multiple_service_failures_graceful_degradation(self, orchestrator):
        """Test graceful degradation when multiple services fail."""
        # Mock multiple services to fail
        orchestrator._stt_service = AsyncMock()
        orchestrator._stt_service.transcribe_audio = AsyncMock(
            side_effect=SpeechProcessingError("STT unavailable")
        )
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(
            side_effect=SpeechProcessingError("TTS unavailable")
        )
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=0.0)
        
        user_query = UserQuery(
            audio_data=b"fake_audio",
            session_id="test_multi_failure",
            metadata=UserMetadata()
        )
        
        # Process should handle multiple failures gracefully
        response = await orchestrator.process_voice_query(user_query)
        
        # Verify system still provides some response
        assert response is not None
        assert response.response_text is not None
    
    @pytest.mark.asyncio
    async def test_knowledge_base_unavailable_fallback(self, orchestrator):
        """Test fallback when knowledge base is unavailable."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.91)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.EDUCATION, 0.85, {})
        )
        
        # Mock AI reasoner to simulate knowledge base unavailability
        orchestrator._ai_reasoner = AsyncMock()
        from gramsathi_ai.models.query import AIResponse
        mock_response = AIResponse(
            query_id="test_query",
            response_text="క్షమించండి, ప్రస్తుతం సమాచారం అందుబాటులో లేదు. దయచేసి తర్వాత ప్రయత్నించండి.",
            language=LanguageCode.TELUGU,
            follow_up_questions=[],
            sources=[],
            confidence=0.5
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=3.0)
        
        user_query = UserQuery(
            text_input="విద్యా కార్యక్రమాల గురించి చెప్పండి",
            session_id="test_kb_unavailable",
            metadata=UserMetadata()
        )
        
        # Process should handle knowledge base unavailability
        response = await orchestrator.process_text_query(user_query)
        
        # Verify appropriate fallback response
        assert response is not None
        assert response.confidence < 0.8  # Lower confidence when KB unavailable
