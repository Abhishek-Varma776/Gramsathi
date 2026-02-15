"""Property-based tests for audio playback follow-up consistency."""

import pytest
import asyncio
import os
import re
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from hypothesis.strategies import composite
from unittest.mock import Mock, patch, AsyncMock
from typing import Tuple, Dict, Any, List
from datetime import datetime

# Set up test environment variables
os.environ['SECURITY_SECRET_KEY'] = 'test_secret_key_32_characters_long_minimum'
os.environ['APP_ENVIRONMENT'] = 'development'
os.environ['AI_OPENAI_API_KEY'] = 'test_openai_key'

from gramsathi_ai.services.orchestration import OrchestrationService
from gramsathi_ai.models.base import LanguageCode, IntentType, ConversationState
from gramsathi_ai.models.query import (
    UserQuery, AIResponse, ConversationContext, UserPreferences,
    UserMetadata
)


# Hypothesis strategies for generating test data
supported_languages = st.sampled_from([LanguageCode.TELUGU, LanguageCode.HINDI])
intent_types = st.sampled_from([
    IntentType.SCHEME, IntentType.JOB, IntentType.EDUCATION, 
    IntentType.SKILL, IntentType.GENERAL
])


@composite
def telugu_text_strategy(draw):
    """Generate realistic Telugu text queries."""
    queries = [
        "ప్రధానమంత్రి కిసాన్ సమ్మాన్ నిధి పథకం గురించి చెప్పండి",
        "నాకు ఉద్యోగ అవకాశాలు కావాలి",
        "విద్య కోసం స్కాలర్‌షిప్ ఎలా పొందాలి",
        "నైపుణ్య అభివృద్ధి కార్యక్రమాలు ఏవి",
        "ఈ పథకానికి అర్హత ప్రమాణాలు ఏమిటి",
        "దరఖాస్తు చేయడానికి ఏ పత్రాలు అవసరం",
        "రైతులకు ఏ పథకాలు అందుబాటులో ఉన్నాయి",
        "ప్రభుత్వ ఉద్యోగాల గురించి సమాచారం కావాలి",
        "విద్యార్థులకు ఏ స్కాలర్‌షిప్‌లు ఉన్నాయి",
        "నైపుణ్య శిక్షణ కోసం ఎక్కడ దరఖాస్తు చేయాలి"
    ]
    return draw(st.sampled_from(queries))


@composite
def hindi_text_strategy(draw):
    """Generate realistic Hindi text queries."""
    queries = [
        "प्रधानमंत्री किसान सम्मान निधि योजना के बारे में बताएं",
        "मुझे नौकरी के अवसर चाहिए",
        "शिक्षा के लिए छात्रवृत्ति कैसे प्राप्त करें",
        "कौशल विकास कार्यक्रम कौन से हैं",
        "इस योजना की पात्रता मानदंड क्या हैं",
        "आवेदन के लिए कौन से दस्तावेज आवश्यक हैं",
        "किसानों के लिए कौन सी योजनाएं उपलब्ध हैं",
        "सरकारी नौकरियों के बारे में जानकारी चाहिए",
        "छात्रों के लिए कौन सी छात्रवृत्तियां हैं",
        "कौशल प्रशिक्षण के लिए कहां आवेदन करें"
    ]
    return draw(st.sampled_from(queries))


@composite
def user_query_strategy(draw):
    """Generate user query with text input."""
    language = draw(supported_languages)
    
    if language == LanguageCode.TELUGU:
        text = draw(telugu_text_strategy())
    else:
        text = draw(hindi_text_strategy())
    
    session_id = f"test_session_{draw(st.integers(min_value=1, max_value=1000))}"
    
    query = UserQuery(
        text_input=text,
        language=language,
        session_id=session_id,
        metadata=UserMetadata(
            user_agent="test_agent",
            device_type="mobile"
        )
    )
    
    return query


@pytest.mark.property
class TestAudioPlaybackFollowup:
    """
    Feature: gramsathi-ai, Property 15: Audio Playback Follow-up Consistency
    **Validates: Requirements 6.5**
    
    For any completed audio response playback, the system should ask if the user 
    needs further assistance.
    """
    
    @pytest.fixture(autouse=True)
    def setup_mocks(self):
        """Set up common mocks for all tests."""
        self.mock_responses = {
            LanguageCode.TELUGU: [
                "ప్రధానమంత్రి కిసాన్ సమ్మాన్ నిధి పథకం రైతులకు ఆర్థిక సహాయం అందిస్తుంది. ఈ పథకం కింద సంవత్సరానికి ₹6000 మూడు విడతలుగా నేరుగా రైతుల బ్యాంక్ ఖాతాలోకి జమ చేయబడుతుంది. మీకు మరింత సమాచారం కావాలా?",
                "ఉద్యోగ అవకాశాల కోసం మీరు ప్రభుత్వ ఉద్యోగ వెబ్‌సైట్‌లను చూడవచ్చు. మీ అర్హత ఆధారంగా వివిధ పోస్టులకు దరఖాస్తు చేసుకోవచ్చు. మరేదైనా సహాయం కావాలా?",
                "విద్యార్థులకు అనేక స్కాలర్‌షిప్‌లు అందుబాటులో ఉన్నాయి. మీ విద్యా స్థాయి మరియు కుటుంబ ఆదాయం ఆధారంగా మీరు దరఖాస్తు చేసుకోవచ్చు. మీకు ఇంకా ఏదైనా తెలుసుకోవాలా?",
                "నైపుణ్య అభివృద్ధి కార్యక్రమాలు వివిధ రంగాలలో అందుబాటులో ఉన్నాయి. మీకు ఏ రంగంలో శిక్షణ కావాలి?",
                "ఈ పథకానికి అర్హత ప్రమాణాలు వయస్సు, ఆదాయం మరియు విద్యా స్థాయిపై ఆధారపడి ఉంటాయి. మరిన్ని వివరాలు కావాలా?"
            ],
            LanguageCode.HINDI: [
                "प्रधानमंत्री किसान सम्मान निधि योजना किसानों को वित्तीय सहायता प्रदान करती है। इस योजना के तहत प्रति वर्ष ₹6000 तीन किस्तों में सीधे किसानों के बैंक खाते में जमा किए जाते हैं। क्या आपको और जानकारी चाहिए?",
                "नौकरी के अवसरों के लिए आप सरकारी नौकरी वेबसाइटों को देख सकते हैं। अपनी योग्यता के आधार पर विभिन्न पदों के लिए आवेदन कर सकते हैं। क्या आपको और कोई सहायता चाहिए?",
                "छात्रों के लिए कई छात्रवृत्तियां उपलब्ध हैं। अपनी शिक्षा स्तर और पारिवारिक आय के आधार पर आप आवेदन कर सकते हैं। क्या आपको कुछ और जानना है?",
                "कौशल विकास कार्यक्रम विभिन्न क्षेत्रों में उपलब्ध हैं। आपको किस क्षेत्र में प्रशिक्षण चाहिए?",
                "इस योजना की पात्रता मानदंड आयु, आय और शिक्षा स्तर पर निर्भर करते हैं। क्या आपको अधिक विवरण चाहिए?"
            ]
        }
        
        self.follow_up_questions = {
            LanguageCode.TELUGU: [
                "మీకు దరఖాస్తు ప్రక్రియ గురించి తెలుసుకోవాలా?",
                "అర్హత ప్రమాణాల గురించి మరిన్ని వివరాలు కావాలా?",
                "ఇతర పథకాల గురించి తెలుసుకోవాలనుకుంటున్నారా?",
                "మీకు ఇంకా ఏదైనా సహాయం కావాలా?"
            ],
            LanguageCode.HINDI: [
                "क्या आप आवेदन प्रक्रिया के बारे में जानना चाहते हैं?",
                "क्या आपको पात्रता मानदंड के बारे में अधिक जानकारी चाहिए?",
                "क्या आप अन्य योजनाओं के बारे में जानना चाहते हैं?",
                "क्या आपको कोई और सहायता चाहिए?"
            ]
        }
        yield
    
    @given(user_query_strategy())
    @settings(max_examples=2, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_audio_response_includes_followup_offer(self, query):
        """
        Property: When audio playback completes, the system should ask if the user 
        needs further assistance.
        
        This test verifies that responses intended for audio playback include either:
        1. A follow-up question in the response text asking if user needs help
        2. Explicit follow-up questions in the follow_up_questions list
        
        Note: The requirement is about the response content, not the TTS generation.
        The system should always include a follow-up offer in responses that would
        be played as audio.
        
        **Validates: Requirement 6.5**
        """
        assume(len(query.text_input.strip()) > 5)
        
        with patch('gramsathi_ai.services.speech_to_text.get_speech_to_text_service') as mock_stt, \
             patch('gramsathi_ai.services.text_to_speech.get_text_to_speech_service') as mock_tts, \
             patch('gramsathi_ai.services.language_detection.get_language_detection_service') as mock_lang, \
             patch('gramsathi_ai.services.intent_classification.get_intent_classification_service') as mock_intent, \
             patch('gramsathi_ai.services.ai_reasoning.get_ai_reasoning_service') as mock_ai:
            
            # Setup mocks
            mock_lang_service = self._create_mock_language_detector(query.language)
            mock_lang.return_value = mock_lang_service
            
            mock_intent_service = self._create_mock_intent_classifier()
            mock_intent.return_value = mock_intent_service
            
            mock_ai_service = self._create_mock_ai_reasoner(query.language)
            mock_ai.return_value = mock_ai_service
            
            mock_tts_service = self._create_mock_tts_service(query.language)
            mock_tts.return_value = mock_tts_service
            
            # Create orchestration service
            orchestration = OrchestrationService()
            
            # Process query
            response = await orchestration.process_text_query(query)
            
            # Verify follow-up assistance offer is present
            # This is the core requirement: responses should ask if user needs further assistance
            has_followup_in_text = self._check_followup_in_text(
                response.response_text, 
                query.language
            )
            has_followup_questions = len(response.follow_up_questions) > 0
            
            assert has_followup_in_text or has_followup_questions, \
                f"Response should ask if user needs further assistance. " \
                f"Response: {response.response_text[:200]}, " \
                f"Follow-ups: {response.follow_up_questions}"
    
    @given(user_query_strategy())
    @settings(max_examples=3, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_followup_offer_in_correct_language(self, query):
        """
        Property: The follow-up assistance offer should be in the same language 
        as the response.
        
        **Validates: Requirement 6.5**
        """
        assume(len(query.text_input.strip()) > 5)
        
        with patch('gramsathi_ai.services.speech_to_text.get_speech_to_text_service') as mock_stt, \
             patch('gramsathi_ai.services.text_to_speech.get_text_to_speech_service') as mock_tts, \
             patch('gramsathi_ai.services.language_detection.get_language_detection_service') as mock_lang, \
             patch('gramsathi_ai.services.intent_classification.get_intent_classification_service') as mock_intent, \
             patch('gramsathi_ai.services.ai_reasoning.get_ai_reasoning_service') as mock_ai:
            
            # Setup mocks
            mock_lang_service = self._create_mock_language_detector(query.language)
            mock_lang.return_value = mock_lang_service
            
            mock_intent_service = self._create_mock_intent_classifier()
            mock_intent.return_value = mock_intent_service
            
            mock_ai_service = self._create_mock_ai_reasoner(query.language)
            mock_ai.return_value = mock_ai_service
            
            mock_tts_service = self._create_mock_tts_service(query.language)
            mock_tts.return_value = mock_tts_service
            
            # Create orchestration service
            orchestration = OrchestrationService()
            
            # Process query
            response = await orchestration.process_text_query(query)
            
            # Verify response has audio
            if response.has_audio():
                # Check that response language matches query language
                assert response.language == query.language, \
                    f"Response language {response.language} should match query language {query.language}"
                
                # Verify follow-up offer is in correct language
                if len(response.follow_up_questions) > 0:
                    for followup in response.follow_up_questions:
                        is_correct_language = self._is_text_in_language(
                            followup, 
                            query.language
                        )
                        assert is_correct_language, \
                            f"Follow-up question '{followup}' should be in {query.language}"
    
    @given(user_query_strategy())
    @settings(max_examples=3, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_followup_offer_is_conversational(self, query):
        """
        Property: The follow-up assistance offer should be conversational and 
        natural, suitable for voice interaction.
        
        **Validates: Requirement 6.5**
        """
        assume(len(query.text_input.strip()) > 5)
        
        with patch('gramsathi_ai.services.speech_to_text.get_speech_to_text_service') as mock_stt, \
             patch('gramsathi_ai.services.text_to_speech.get_text_to_speech_service') as mock_tts, \
             patch('gramsathi_ai.services.language_detection.get_language_detection_service') as mock_lang, \
             patch('gramsathi_ai.services.intent_classification.get_intent_classification_service') as mock_intent, \
             patch('gramsathi_ai.services.ai_reasoning.get_ai_reasoning_service') as mock_ai:
            
            # Setup mocks
            mock_lang_service = self._create_mock_language_detector(query.language)
            mock_lang.return_value = mock_lang_service
            
            mock_intent_service = self._create_mock_intent_classifier()
            mock_intent.return_value = mock_intent_service
            
            mock_ai_service = self._create_mock_ai_reasoner(query.language)
            mock_ai.return_value = mock_ai_service
            
            mock_tts_service = self._create_mock_tts_service(query.language)
            mock_tts.return_value = mock_tts_service
            
            # Create orchestration service
            orchestration = OrchestrationService()
            
            # Process query
            response = await orchestration.process_text_query(query)
            
            # Verify response has audio
            if response.has_audio():
                # Check for conversational elements (questions, polite phrases)
                conversational_indicators = self._get_conversational_indicators(query.language)
                
                # Check response text
                response_has_conversational = any(
                    indicator in response.response_text 
                    for indicator in conversational_indicators
                )
                
                # Check follow-up questions
                followups_are_conversational = all(
                    any(indicator in followup for indicator in conversational_indicators)
                    for followup in response.follow_up_questions
                ) if response.follow_up_questions else True
                
                assert response_has_conversational or len(response.follow_up_questions) > 0, \
                    "Response should have conversational follow-up offer"
    
    def _create_mock_language_detector(self, language: LanguageCode):
        """Create mock language detection service."""
        mock_service = Mock()
        mock_service.detect_language = AsyncMock(return_value=(language, 0.95))
        return mock_service
    
    def _create_mock_intent_classifier(self):
        """Create mock intent classification service."""
        mock_service = Mock()
        import random
        intent = random.choice(list(IntentType))
        mock_service.classify_intent = AsyncMock(
            return_value=(intent, 0.85, {})
        )
        return mock_service
    
    def _create_mock_ai_reasoner(self, language: LanguageCode):
        """Create mock AI reasoning service."""
        mock_service = Mock()
        
        # Get appropriate response for language
        import random
        response_text = random.choice(self.mock_responses[language])
        follow_ups = random.sample(
            self.follow_up_questions[language], 
            k=random.randint(1, 2)
        )
        
        mock_response = AIResponse(
            query_id="test_query_id",
            response_text=response_text,
            language=language,
            follow_up_questions=follow_ups,
            sources=[],
            confidence=0.9
        )
        
        mock_service.generate_response = AsyncMock(return_value=mock_response)
        return mock_service
    
    def _create_mock_tts_service(self, language: LanguageCode):
        """Create mock text-to-speech service."""
        mock_service = Mock()
        
        # Mock the synthesize_speech method to return fake audio data
        async def mock_synthesize(text, language=None):
            return b"fake_audio_data"
        
        mock_service.synthesize_speech = mock_synthesize
        mock_service.estimate_duration = Mock(return_value=5.0)
        return mock_service
    
    def _check_followup_in_text(self, text: str, language: LanguageCode) -> bool:
        """Check if text contains follow-up assistance offer."""
        followup_patterns = {
            LanguageCode.TELUGU: [
                'సహాయం కావాలా', 'మరింత సమాచారం', 'ఇంకా ఏదైనా',
                'మరేదైనా', 'తెలుసుకోవాలా', 'అడగండి', 'కావాలా',
                'తెలుసుకోవాలనుకుంటున్నారా', 'సహాయం చేయగలనా'
            ],
            LanguageCode.HINDI: [
                'सहायता चाहिए', 'और जानकारी', 'कुछ और',
                'और कोई', 'जानना है', 'पूछिए', 'चाहिए',
                'जानना चाहते हैं', 'मदद कर सकता हूं'
            ]
        }
        
        patterns = followup_patterns.get(language, [])
        return any(pattern in text for pattern in patterns)
    
    def _is_text_in_language(self, text: str, language: LanguageCode) -> bool:
        """Check if text is in the specified language."""
        # Simple heuristic: check for language-specific characters
        if language == LanguageCode.TELUGU:
            # Telugu Unicode range: 0C00-0C7F
            telugu_chars = sum(1 for char in text if '\u0C00' <= char <= '\u0C7F')
            return telugu_chars > len(text) * 0.3  # At least 30% Telugu characters
        elif language == LanguageCode.HINDI:
            # Devanagari Unicode range: 0900-097F
            hindi_chars = sum(1 for char in text if '\u0900' <= char <= '\u097F')
            return hindi_chars > len(text) * 0.3  # At least 30% Hindi characters
        return False
    
    def _get_conversational_indicators(self, language: LanguageCode) -> List[str]:
        """Get conversational indicators for language."""
        if language == LanguageCode.TELUGU:
            return [
                '?', 'మీ', 'మీరు', 'మీకు', 'దయచేసి', 'కావాలా',
                'తెలుసుకోవాలా', 'అడగండి', 'చెప్పండి'
            ]
        else:  # Hindi
            return [
                '?', 'आप', 'आपको', 'आपका', 'कृपया', 'चाहिए',
                'जानना है', 'पूछिए', 'बताएं'
            ]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
