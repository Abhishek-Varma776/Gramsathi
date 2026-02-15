"""Comprehensive system tests for GramSathi AI.

This module tests complete user journeys from voice input to speech output,
validates response quality and accuracy, and tests error scenarios and recovery mechanisms.

**Validates: All requirements (system testing)**
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from typing import List, Dict
from datetime import datetime

from gramsathi_ai.models.query import UserQuery, UserMetadata, AIResponse, KnowledgeSource
from gramsathi_ai.models.base import LanguageCode, IntentType
from gramsathi_ai.services.orchestration import get_orchestration_service, OrchestrationService
from gramsathi_ai.core.exceptions import SpeechProcessingError, ServiceUnavailableError
from tests.sample_data.test_queries import get_test_queries, get_queries_by_intent, get_queries_by_language


class TestCompleteUserJourneys:
    """Test complete user journeys from voice input to speech output."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create fresh orchestrator instance for each test."""
        return OrchestrationService()
    
    @pytest.fixture
    def sample_audio_data(self) -> bytes:
        """Sample audio data for testing."""
        return b"fake_audio_data_for_comprehensive_system_testing"

    
    @pytest.mark.asyncio
    async def test_complete_scheme_query_journey_telugu(self, orchestrator, sample_audio_data):
        """Test complete journey: Telugu voice query about schemes -> response with audio."""
        # Mock all services in the pipeline
        orchestrator._stt_service = AsyncMock()
        orchestrator._stt_service.transcribe_audio = AsyncMock(
            return_value="రైతులకు ఏ పథకాలు అందుబాటులో ఉన్నాయి?"
        )
        
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.95)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SCHEME, 0.90, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="test_scheme_journey",
            response_text="రైతులకు అనేక ప్రభుత్వ పథకాలు అందుబాటులో ఉన్నాయి. PM-KISAN పథకం ద్వారా సంవత్సరానికి ₹6000 ఆర్థిక సహాయం లభిస్తుంది. దరఖాస్తు చేయడానికి మీ ఆధార్ కార్డు మరియు భూమి పత్రాలు అవసరం. మీరు సమీప CSC కేంద్రం లేదా ఆన్‌లైన్ ద్వారా దరఖాస్తు చేయవచ్చు.",
            language=LanguageCode.TELUGU,
            follow_up_questions=["మీరు ఏదైనా నిర్దిష్ట పథకం గురించి మరిన్ని వివరాలు తెలుసుకోవాలనుకుంటున్నారా?"],
            sources=[
                KnowledgeSource(
                    type=IntentType.SCHEME,
                    id="scheme_pmkisan",
                    title="PM-KISAN Scheme",
                    relevance_score=0.95,
                    last_verified=datetime(2024, 1, 1)
                )
            ],
            confidence=0.92
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"telugu_scheme_audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=12.0)
        
        # Create user query with audio
        user_query = UserQuery(
            audio_data=sample_audio_data,
            language=None,  # Let system detect
            session_id="journey_scheme_telugu",
            metadata=UserMetadata()
        )
        
        # Process complete journey
        response = await orchestrator.process_voice_query(user_query)
        
        # Verify complete journey
        assert response is not None
        assert response.language == LanguageCode.TELUGU
        assert "రైతు" in response.response_text or "పథకా" in response.response_text
        assert len(response.follow_up_questions) > 0
        assert response.audio_url is not None
        assert response.audio_duration > 0
        assert response.processing_time is not None
        assert len(response.sources) > 0
        assert response.confidence > 0.8
        
        # Verify all pipeline stages were executed
        orchestrator._stt_service.transcribe_audio.assert_called_once()
        orchestrator._language_detector.detect_language.assert_called_once()
        orchestrator._intent_classifier.classify_intent.assert_called_once()
        orchestrator._ai_reasoner.generate_response.assert_called_once()
        orchestrator._tts_service.synthesize_speech.assert_called_once()

    
    @pytest.mark.asyncio
    async def test_complete_job_query_journey_hindi(self, orchestrator, sample_audio_data):
        """Test complete journey: Hindi voice query about jobs -> response with audio."""
        # Mock all services
        orchestrator._stt_service = AsyncMock()
        orchestrator._stt_service.transcribe_audio = AsyncMock(
            return_value="सरकारी नौकरियों के लिए कहां आवेदन करें?"
        )
        
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.96)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.JOB, 0.88, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="test_job_journey",
            response_text="सरकारी नौकरियों के लिए आप विभिन्न तरीकों से आवेदन कर सकते हैं। SSC, UPSC, और राज्य सरकार की वेबसाइटों पर जाकर ऑनलाइन आवेदन कर सकते हैं। रोजगार कार्यालय में भी पंजीकरण करवा सकते हैं। नियमित रूप से अखबार और रोजगार समाचार पढ़ें।",
            language=LanguageCode.HINDI,
            follow_up_questions=["क्या आप किसी विशेष विभाग की नौकरी के बारे में जानना चाहते हैं?"],
            sources=[
                KnowledgeSource(
                    type=IntentType.JOB,
                    id="job_govt_001",
                    title="Government Job Opportunities",
                    relevance_score=0.93,
                    last_verified=datetime(2024, 1, 1)
                )
            ],
            confidence=0.90
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"hindi_job_audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=15.0)
        
        # Create user query
        user_query = UserQuery(
            audio_data=sample_audio_data,
            language=LanguageCode.HINDI,
            session_id="journey_job_hindi",
            metadata=UserMetadata()
        )
        
        # Process complete journey
        response = await orchestrator.process_voice_query(user_query)
        
        # Verify journey completion
        assert response is not None
        assert response.language == LanguageCode.HINDI
        assert "नौकरी" in response.response_text or "आवेदन" in response.response_text
        assert len(response.follow_up_questions) > 0
        assert response.audio_url is not None
        assert response.confidence > 0.8
        assert len(response.sources) > 0

    
    @pytest.mark.asyncio
    async def test_multi_turn_conversation_journey(self, orchestrator):
        """Test multi-turn conversation maintaining context across queries."""
        session_id = "journey_multi_turn"
        
        # First query: Ask about education
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.94)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.EDUCATION, 0.87, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        response1 = AIResponse(
            query_id="query1",
            response_text="ITI కోర్సులు సాంకేతిక నైపుణ్యాలను నేర్చుకోవడానికి మంచివి. వివిధ ట్రేడ్‌లు అందుబాటులో ఉన్నాయి.",
            language=LanguageCode.TELUGU,
            follow_up_questions=["మీరు ఏ ట్రేడ్ గురించి తెలుసుకోవాలనుకుంటున్నారు?"],
            sources=[],
            confidence=0.89
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=response1)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio1")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=8.0)
        
        query1 = UserQuery(
            text_input="ITI కోర్సుల గురించి చెప్పండి",
            session_id=session_id,
            metadata=UserMetadata()
        )
        
        await orchestrator.process_text_query(query1)
        
        # Second query: Follow-up in same session
        response2 = AIResponse(
            query_id="query2",
            response_text="ఎలక్ట్రీషియన్ ట్రేడ్ చాలా డిమాండ్ ఉంది. 2 సంవత్సరాల కోర్సు. పూర్తి చేసిన తర్వాత మంచి ఉద్యోగ అవకాశాలు ఉన్నాయి.",
            language=LanguageCode.TELUGU,
            follow_up_questions=["ప్రవేశ ప్రక్రియ గురించి తెలుసుకోవాలా?"],
            sources=[],
            confidence=0.91
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=response2)
        
        query2 = UserQuery(
            text_input="ఎలక్ట్రీషియన్ ట్రేడ్ గురించి చెప్పండి",
            session_id=session_id,
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(query2)
        
        # Verify context preservation
        context = orchestrator.get_or_create_context(session_id)
        assert len(context.previous_queries) >= 2
        assert context.session_id == session_id
        assert response.language == LanguageCode.TELUGU

    
    @pytest.mark.asyncio
    async def test_text_to_voice_journey(self, orchestrator):
        """Test journey starting with text input and ending with voice output."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.95)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SKILL, 0.86, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="test_text_voice",
            response_text="PMKVY योजना के तहत मुफ्त कौशल प्रशिक्षण मिलता है। विभिन्न ट्रेड्स में प्रशिक्षण उपलब्ध है। प्रशिक्षण पूरा करने पर सर्टिफिकेट मिलता है।",
            language=LanguageCode.HINDI,
            follow_up_questions=["क्या आप किसी विशेष ट्रेड में रुचि रखते हैं?"],
            sources=[],
            confidence=0.88
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"pmkvy_audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=10.0)
        
        # Text input
        user_query = UserQuery(
            text_input="PMKVY योजना के बारे में बताएं",
            session_id="text_to_voice_journey",
            metadata=UserMetadata()
        )
        
        # Process and verify voice output is generated
        response = await orchestrator.process_text_query(user_query)
        
        assert response is not None
        assert response.language == LanguageCode.HINDI
        assert response.audio_url is not None  # Voice output generated
        assert response.audio_duration > 0
        assert "PMKVY" in response.response_text or "कौशल" in response.response_text


class TestResponseQualityValidation:
    """Test response quality and accuracy validation."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator instance."""
        return OrchestrationService()
    
    @pytest.mark.asyncio
    async def test_response_language_consistency(self, orchestrator):
        """Test that response language matches input language."""
        test_cases = [
            (LanguageCode.TELUGU, "పథకాల గురించి చెప్పండి"),
            (LanguageCode.HINDI, "योजनाओं के बारे में बताएं")
        ]
        
        for expected_lang, query_text in test_cases:
            # Mock services
            orchestrator._language_detector = AsyncMock()
            orchestrator._language_detector.detect_language = AsyncMock(
                return_value=(expected_lang, 0.95)
            )
            
            orchestrator._intent_classifier = AsyncMock()
            orchestrator._intent_classifier.classify_intent = AsyncMock(
                return_value=(IntentType.SCHEME, 0.85, {})
            )
            
            orchestrator._ai_reasoner = AsyncMock()
            mock_response = AIResponse(
                query_id="test_lang_consistency",
                response_text="Response in correct language",
                language=expected_lang,
                follow_up_questions=[],
                sources=[],
                confidence=0.9
            )
            orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
            
            orchestrator._tts_service = AsyncMock()
            orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
            orchestrator._tts_service.estimate_duration = MagicMock(return_value=5.0)
            
            user_query = UserQuery(
                text_input=query_text,
                session_id=f"lang_test_{expected_lang}",
                metadata=UserMetadata()
            )
            
            response = await orchestrator.process_text_query(user_query)
            
            # Verify language consistency
            assert response.language == expected_lang

    
    @pytest.mark.asyncio
    async def test_response_includes_follow_up_questions(self, orchestrator):
        """Test that responses include helpful follow-up questions."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.94)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.EDUCATION, 0.87, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="test_followup",
            response_text="విద్యా కార్యక్రమాల గురించి సమాచారం",
            language=LanguageCode.TELUGU,
            follow_up_questions=[
                "మీరు ఏ స్థాయి విద్య గురించి తెలుసుకోవాలనుకుంటున్నారు?",
                "స్కాలర్‌షిప్‌ల గురించి తెలుసుకోవాలా?"
            ],
            sources=[],
            confidence=0.89
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=6.0)
        
        user_query = UserQuery(
            text_input="విద్యా కార్యక్రమాల గురించి చెప్పండి",
            session_id="followup_test",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(user_query)
        
        # Verify follow-up questions are present
        assert len(response.follow_up_questions) > 0
        assert all(isinstance(q, str) for q in response.follow_up_questions)
        assert all(len(q) > 0 for q in response.follow_up_questions)
    
    @pytest.mark.asyncio
    async def test_response_includes_knowledge_sources(self, orchestrator):
        """Test that responses include relevant knowledge sources."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.95)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SCHEME, 0.90, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="test_sources",
            response_text="योजनाओं की जानकारी",
            language=LanguageCode.HINDI,
            follow_up_questions=[],
            sources=[
                KnowledgeSource(
                    type=IntentType.SCHEME,
                    id="scheme_001",
                    title="PM-KISAN",
                    relevance_score=0.95,
                    last_verified=datetime(2024, 1, 1)
                ),
                KnowledgeSource(
                    type=IntentType.SCHEME,
                    id="scheme_002",
                    title="Ayushman Bharat",
                    relevance_score=0.88,
                    last_verified=datetime(2024, 1, 1)
                )
            ],
            confidence=0.92
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=5.0)
        
        user_query = UserQuery(
            text_input="सरकारी योजनाओं के बारे में बताएं",
            session_id="sources_test",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(user_query)
        
        # Verify knowledge sources are included
        assert len(response.sources) > 0
        assert all(isinstance(s, KnowledgeSource) for s in response.sources)
        assert all(s.relevance_score > 0 for s in response.sources)

    
    @pytest.mark.asyncio
    async def test_response_confidence_scoring(self, orchestrator):
        """Test that responses include appropriate confidence scores."""
        # Mock services with varying confidence
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.92)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.JOB, 0.85, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="test_confidence",
            response_text="ఉద్యోగ అవకాశాల గురించి సమాచారం",
            language=LanguageCode.TELUGU,
            follow_up_questions=[],
            sources=[],
            confidence=0.87
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=5.0)
        
        user_query = UserQuery(
            text_input="ఉద్యోగాల గురించి చెప్పండి",
            session_id="confidence_test",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(user_query)
        
        # Verify confidence score is present and reasonable
        assert response.confidence is not None
        assert 0.0 <= response.confidence <= 1.0
        assert response.confidence > 0.5  # Should be reasonably confident
    
    @pytest.mark.asyncio
    async def test_response_processing_time_tracking(self, orchestrator):
        """Test that processing time is tracked for all responses."""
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
        mock_response = AIResponse(
            query_id="test_timing",
            response_text="कौशल विकास की जानकारी",
            language=LanguageCode.HINDI,
            follow_up_questions=[],
            sources=[],
            confidence=0.88
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=5.0)
        
        user_query = UserQuery(
            text_input="कौशल विकास के बारे में बताएं",
            session_id="timing_test",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(user_query)
        
        # Verify processing time is tracked
        assert response.processing_time is not None
        assert response.processing_time >= 0  # Can be 0 for very fast mocked operations
        assert response.processing_time < 60  # Should complete within reasonable time


class TestErrorScenariosAndRecovery:
    """Test error scenarios and recovery mechanisms."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator instance."""
        return OrchestrationService()
    
    @pytest.mark.asyncio
    async def test_audio_processing_failure_with_recovery(self, orchestrator):
        """Test recovery when audio processing fails."""
        # Mock STT to fail
        orchestrator._stt_service = AsyncMock()
        orchestrator._stt_service.transcribe_audio = AsyncMock(
            side_effect=SpeechProcessingError("Audio quality too low")
        )
        
        user_query = UserQuery(
            audio_data=b"poor_quality_audio",
            session_id="audio_fail_test",
            metadata=UserMetadata()
        )
        
        # Process should handle error gracefully
        response = await orchestrator.process_voice_query(user_query)
        
        # Verify error response is user-friendly
        assert response is not None
        assert response.response_text is not None
        assert len(response.response_text) > 0
        # Should contain error indicators
        error_keywords = ["error", "समस्या", "క్షమించండి", "पुनः", "మళ్ళీ", "again", "try"]
        assert any(keyword in response.response_text.lower() for keyword in error_keywords)

    
    @pytest.mark.asyncio
    async def test_service_unavailable_with_fallback(self, orchestrator):
        """Test fallback when AI service is unavailable."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.93)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SCHEME, 0.87, {})
        )
        
        # AI service fails
        orchestrator._ai_reasoner = AsyncMock()
        orchestrator._ai_reasoner.generate_response = AsyncMock(
            side_effect=ServiceUnavailableError("AI service temporarily unavailable")
        )
        
        user_query = UserQuery(
            text_input="పథకాల గురించి చెప్పండి",
            language=LanguageCode.TELUGU,  # Explicitly set language
            session_id="service_unavailable_test",
            metadata=UserMetadata()
        )
        
        # Process should provide fallback response
        response = await orchestrator.process_text_query(user_query)
        
        # Verify fallback response
        assert response is not None
        assert response.response_text is not None
        # Should inform user about temporary unavailability
        # Check for error keywords in Telugu or Hindi
        telugu_keywords = ["క్షమించండి", "సమస్య", "మళ్ళీ", "ప్రయత్నించండి", "సేవ", "అందుబాటు"]
        hindi_keywords = ["क्षमा", "समस्या", "पुनः", "प्रयास", "सेवा", "अनुपलब्ध"]
        all_keywords = telugu_keywords + hindi_keywords
        assert any(word in response.response_text for word in all_keywords), f"Response text: {response.response_text}"
    
    @pytest.mark.asyncio
    async def test_ambiguous_query_clarification(self, orchestrator):
        """Test system asks for clarification on ambiguous queries."""
        # Mock services with low confidence
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.65)  # Lower confidence
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.GENERAL, 0.55, {})  # Ambiguous intent
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="test_ambiguous",
            response_text="मैं आपकी मदद करना चाहता हूं। क्या आप अपना प्रश्न स्पष्ट कर सकते हैं?",
            language=LanguageCode.HINDI,
            follow_up_questions=[
                "क्या आप सरकारी योजनाओं के बारे में जानना चाहते हैं?",
                "क्या आप नौकरी के अवसरों के बारे में पूछ रहे हैं?"
            ],
            sources=[],
            confidence=0.60
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=5.0)
        
        user_query = UserQuery(
            text_input="मुझे जानकारी चाहिए",  # Vague query
            session_id="ambiguous_test",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(user_query)
        
        # Verify clarification is requested
        assert response is not None
        assert len(response.follow_up_questions) > 0
        assert response.confidence < 0.8  # Lower confidence for ambiguous queries
    
    @pytest.mark.asyncio
    async def test_multiple_service_failures_graceful_degradation(self, orchestrator):
        """Test graceful degradation when multiple services fail."""
        # Mock multiple service failures
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            side_effect=Exception("Language detection failed")
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.GENERAL, 0.5, {})  # Fallback to general
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="test_degradation",
            response_text="I can help you with information about government services.",
            language=LanguageCode.HINDI,  # Default fallback
            follow_up_questions=[],
            sources=[],
            confidence=0.5
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(
            side_effect=SpeechProcessingError("TTS unavailable")
        )
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=0.0)
        
        user_query = UserQuery(
            text_input="Tell me about schemes",
            session_id="degradation_test",
            metadata=UserMetadata()
        )
        
        # System should still provide some response
        response = await orchestrator.process_text_query(user_query)
        
        # Verify graceful degradation
        assert response is not None
        assert response.response_text is not None
        assert response.audio_url is None  # TTS failed, no audio
        assert response.confidence < 0.8  # Lower confidence due to failures

    
    @pytest.mark.asyncio
    async def test_network_timeout_recovery(self, orchestrator):
        """Test recovery from network timeout errors."""
        # Mock service with timeout
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.94)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.JOB, 0.86, {})
        )
        
        # First call times out, second succeeds (retry logic)
        orchestrator._ai_reasoner = AsyncMock()
        call_count = 0
        
        async def mock_generate_with_retry(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise asyncio.TimeoutError("Request timeout")
            return AIResponse(
                query_id="test_timeout",
                response_text="ఉద్యోగ అవకాశాల గురించి సమాచారం",
                language=LanguageCode.TELUGU,
                follow_up_questions=[],
                sources=[],
                confidence=0.85
            )
        
        orchestrator._ai_reasoner.generate_response = mock_generate_with_retry
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=5.0)
        
        user_query = UserQuery(
            text_input="ఉద్యోగాల గురించి చెప్పండి",
            session_id="timeout_test",
            metadata=UserMetadata()
        )
        
        # Should recover from timeout with retry
        response = await orchestrator.process_text_query(user_query)
        
        # Verify recovery
        assert response is not None
        assert response.response_text is not None
    
    @pytest.mark.asyncio
    async def test_invalid_audio_format_error_handling(self, orchestrator):
        """Test handling of invalid audio format errors."""
        # Mock STT to reject invalid format
        orchestrator._stt_service = AsyncMock()
        orchestrator._stt_service.transcribe_audio = AsyncMock(
            side_effect=SpeechProcessingError("Unsupported audio format")
        )
        
        user_query = UserQuery(
            audio_data=b"invalid_audio_format_data",
            session_id="invalid_format_test",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_voice_query(user_query)
        
        # Verify error is handled gracefully
        assert response is not None
        assert response.response_text is not None
        # Should contain error message in Telugu or Hindi
        error_indicators = ["క్షమించండి", "समस्या", "సమస్య", "ప్రయత్నించండి", "पुनः", "మళ్ళీ", "ఆడియో", "ऑडियो", "నాణ్యత", "गुणवत्ता"]
        assert any(indicator in response.response_text for indicator in error_indicators)
    
    @pytest.mark.asyncio
    async def test_empty_query_handling(self, orchestrator):
        """Test handling of empty or whitespace-only queries."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.5)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.GENERAL, 0.3, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="test_empty",
            response_text="मैं आपकी मदद करने के लिए यहां हूं। कृपया अपना प्रश्न पूछें।",
            language=LanguageCode.HINDI,
            follow_up_questions=["क्या आप सरकारी योजनाओं के बारे में जानना चाहते हैं?"],
            sources=[],
            confidence=0.4
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=3.0)
        
        user_query = UserQuery(
            text_input="   ",  # Whitespace only
            session_id="empty_query_test",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(user_query)
        
        # Verify helpful response for empty query
        assert response is not None
        assert len(response.follow_up_questions) > 0
        assert response.confidence < 0.7


class TestSystemIntegrationScenarios:
    """Test realistic system integration scenarios."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator instance."""
        return OrchestrationService()
    
    @pytest.mark.asyncio
    async def test_real_world_scheme_query_scenario(self, orchestrator):
        """Test realistic scenario: User asks about PM-KISAN scheme."""
        # Mock complete pipeline
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.96)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SCHEME, 0.92, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="real_pmkisan",
            response_text="PM-KISAN योजना किसानों के लिए है। इसमें सालाना ₹6000 की सहायता मिलती है। यह राशि तीन किस्तों में दी जाती है। आवेदन के लिए आधार कार्ड और जमीन के कागजात चाहिए। आप नजदीकी CSC सेंटर या ऑनलाइन pmkisan.gov.in पर जाकर आवेदन कर सकते हैं।",
            language=LanguageCode.HINDI,
            follow_up_questions=[
                "क्या आप आवेदन प्रक्रिया के बारे में विस्तार से जानना चाहते हैं?",
                "क्या आप पात्रता मानदंड जानना चाहते हैं?"
            ],
            sources=[
                KnowledgeSource(
                    type=IntentType.SCHEME,
                    id="scheme_pmkisan",
                    title="PM-KISAN Scheme",
                    relevance_score=0.98,
                    last_verified=datetime(2024, 1, 1)
                )
            ],
            confidence=0.94
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"pmkisan_response_audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=18.0)
        
        user_query = UserQuery(
            text_input="PM-KISAN योजना के बारे में बताएं",
            session_id="real_scenario_pmkisan",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(user_query)
        
        # Verify comprehensive response
        assert response is not None
        assert "PM-KISAN" in response.response_text or "किसान" in response.response_text
        assert "₹6000" in response.response_text or "6000" in response.response_text
        assert len(response.follow_up_questions) >= 1
        assert len(response.sources) > 0
        assert response.confidence > 0.9
        assert response.audio_url is not None

    
    @pytest.mark.asyncio
    async def test_real_world_job_search_scenario(self, orchestrator):
        """Test realistic scenario: User searches for teaching jobs."""
        # Mock complete pipeline
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.TELUGU, 0.95)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.JOB, 0.89, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="real_teaching_job",
            response_text="ఉపాధ్యాయుడి ఉద్యోగాల కోసం మీరు DSC (District Selection Committee) పరీక్షలు రాయాలి. B.Ed లేదా D.Ed అర్హత అవసరం. ప్రతి సంవత్సరం ప్రభుత్వం నోటిఫికేషన్ విడుదల చేస్తుంది. వయస్సు పరిమితి 18-42 సంవత్సరాలు. మరిన్ని వివరాలకు aptet.apcfss.in వెబ్‌సైట్ చూడండి.",
            language=LanguageCode.TELUGU,
            follow_up_questions=[
                "DSC పరీక్ష విధానం గురించి తెలుసుకోవాలా?",
                "B.Ed కోర్సు గురించి సమాచారం కావాలా?"
            ],
            sources=[
                KnowledgeSource(
                    type=IntentType.JOB,
                    id="job_teaching_001",
                    title="Teaching Jobs - Government",
                    relevance_score=0.94,
                    last_verified=datetime(2024, 1, 1)
                )
            ],
            confidence=0.91
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"teaching_job_audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=20.0)
        
        user_query = UserQuery(
            text_input="ఉపాధ్యాయుడి ఉద్యోగం కోసం ఎలా దరఖాస్తు చేయాలి?",
            session_id="real_scenario_teaching",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(user_query)
        
        # Verify comprehensive job information
        assert response is not None
        assert "ఉపాధ్యాయు" in response.response_text or "DSC" in response.response_text
        assert len(response.follow_up_questions) >= 1
        assert len(response.sources) > 0
        assert response.confidence > 0.85
    
    @pytest.mark.asyncio
    async def test_real_world_skill_training_scenario(self, orchestrator):
        """Test realistic scenario: User wants to learn mobile repair."""
        # Mock complete pipeline
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.94)
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.SKILL, 0.88, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="real_mobile_repair",
            response_text="मोबाइल रिपेयर का प्रशिक्षण PMKVY योजना के तहत मुफ्त में मिलता है। कोर्स की अवधि 3-6 महीने है। प्रशिक्षण पूरा करने पर सर्टिफिकेट मिलता है। नजदीकी PMKVY सेंटर में जाकर पंजीकरण करवाएं। प्रशिक्षण के बाद रोजगार में मदद भी मिलती है। 10वीं पास होना जरूरी है।",
            language=LanguageCode.HINDI,
            follow_up_questions=[
                "क्या आप नजदीकी प्रशिक्षण केंद्र की जानकारी चाहते हैं?",
                "PMKVY योजना के बारे में और जानना चाहते हैं?"
            ],
            sources=[
                KnowledgeSource(
                    type=IntentType.SKILL,
                    id="skill_mobile_repair",
                    title="Mobile Repair Training - PMKVY",
                    relevance_score=0.96,
                    last_verified=datetime(2024, 1, 1)
                )
            ],
            confidence=0.90
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"mobile_repair_audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=16.0)
        
        user_query = UserQuery(
            text_input="मोबाइल रिपेयर सीखना है, कहां से सीख सकता हूं?",
            session_id="real_scenario_mobile_repair",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(user_query)
        
        # Verify skill training information
        assert response is not None
        assert "मोबाइल" in response.response_text or "PMKVY" in response.response_text
        assert "प्रशिक्षण" in response.response_text or "सीख" in response.response_text
        assert len(response.follow_up_questions) >= 1
        assert response.confidence > 0.85
    
    @pytest.mark.asyncio
    async def test_cross_language_query_handling(self, orchestrator):
        """Test handling queries with mixed language content."""
        # Mock services
        orchestrator._language_detector = AsyncMock()
        orchestrator._language_detector.detect_language = AsyncMock(
            return_value=(LanguageCode.HINDI, 0.85)  # Detects primary language
        )
        
        orchestrator._intent_classifier = AsyncMock()
        orchestrator._intent_classifier.classify_intent = AsyncMock(
            return_value=(IntentType.EDUCATION, 0.84, {})
        )
        
        orchestrator._ai_reasoner = AsyncMock()
        mock_response = AIResponse(
            query_id="cross_lang",
            response_text="ITI कोर्स तकनीकी प्रशिक्षण के लिए अच्छा विकल्प है। विभिन्न ट्रेड्स उपलब्ध हैं।",
            language=LanguageCode.HINDI,
            follow_up_questions=["किस ट्रेड में रुचि है?"],
            sources=[],
            confidence=0.82
        )
        orchestrator._ai_reasoner.generate_response = AsyncMock(return_value=mock_response)
        
        orchestrator._tts_service = AsyncMock()
        orchestrator._tts_service.synthesize_speech = AsyncMock(return_value=b"audio")
        orchestrator._tts_service.estimate_duration = MagicMock(return_value=7.0)
        
        # Query with English words mixed in Hindi
        user_query = UserQuery(
            text_input="ITI course के बारे में बताएं",
            session_id="cross_lang_test",
            metadata=UserMetadata()
        )
        
        response = await orchestrator.process_text_query(user_query)
        
        # Verify system handles mixed language
        assert response is not None
        assert response.language == LanguageCode.HINDI
        assert response.confidence > 0.7


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
