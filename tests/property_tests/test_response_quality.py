"""Property-based tests for AI response generation quality."""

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

from gramsathi_ai.services.ai_reasoning import AIReasoningService, get_ai_reasoning_service
from gramsathi_ai.models.base import LanguageCode, IntentType, ConversationState
from gramsathi_ai.models.query import (
    ProcessedQuery, AIResponse, ConversationContext, UserPreferences,
    Entity, KnowledgeSource
)
from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram,
    MultilingualText
)


# Hypothesis strategies for generating test data
supported_languages = st.sampled_from([LanguageCode.TELUGU, LanguageCode.HINDI])
intent_types = st.sampled_from([
    IntentType.SCHEME, IntentType.JOB, IntentType.EDUCATION, 
    IntentType.SKILL, IntentType.GENERAL
])


@composite
def telugu_query_strategy(draw):
    """Generate realistic Telugu queries."""
    queries = [
        "ప్రధానమంత్రి కిసాన్ సమ్మాన్ నిధి పథకం గురించి చెప్పండి",
        "నాకు ఉద్యోగ అవకాశాలు కావాలి",
        "విద్య కోసం స్కాలర్‌షిప్ ఎలా పొందాలి",
        "నైపుణ్య అభివృద్ధి కార్యక్రమాలు ఏవి",
        "ఈ పథకానికి అర్హత ప్రమాణాలు ఏమిటి",
        "దరఖాస్తు చేయడానికి ఏ పత్రాలు అవసరం",
        "రైతులకు ఏ పథకాలు అందుబాటులో ఉన్నాయి",
        "ప్రభుత్వ ఉద్యోగాల గురించి సమాచారం కావాలి"
    ]
    return draw(st.sampled_from(queries))


@composite
def hindi_query_strategy(draw):
    """Generate realistic Hindi queries."""
    queries = [
        "प्रधानमंत्री किसान सम्मान निधि योजना के बारे में बताएं",
        "मुझे नौकरी के अवसर चाहिए",
        "शिक्षा के लिए छात्रवृत्ति कैसे प्राप्त करें",
        "कौशल विकास कार्यक्रम कौन से हैं",
        "इस योजना की पात्रता मानदंड क्या हैं",
        "आवेदन के लिए कौन से दस्तावेज आवश्यक हैं",
        "किसानों के लिए कौन सी योजनाएं उपलब्ध हैं",
        "सरकारी नौकरियों के बारे में जानकारी चाहिए"
    ]
    return draw(st.sampled_from(queries))


@composite
def processed_query_strategy(draw):
    """Generate processed query with intent and language."""
    language = draw(supported_languages)
    intent = draw(intent_types)
    
    if language == LanguageCode.TELUGU:
        text = draw(telugu_query_strategy())
    else:
        text = draw(hindi_query_strategy())
    
    context = ConversationContext(
        session_id=f"test_session_{draw(st.integers(min_value=1, max_value=1000))}",
        previous_queries=[],
        user_preferences=UserPreferences(preferred_language=language),
        conversation_state=ConversationState.INITIAL
    )
    
    query = ProcessedQuery(
        original_query_id=f"query_{draw(st.integers(min_value=1, max_value=10000))}",
        transcribed_text=text,
        detected_language=language,
        language_confidence=draw(st.floats(min_value=0.7, max_value=1.0)),
        intent=intent,
        intent_confidence=draw(st.floats(min_value=0.6, max_value=1.0)),
        entities=[],
        context=context
    )
    
    return query


@pytest.mark.property
class TestResponseGenerationQuality:
    """
    Feature: gramsathi-ai, Property 5: Response Generation Quality
    **Validates: Requirements 5.1, 5.3, 5.4, 5.5, 5.6**
    
    For any generated response, the text should use simple non-technical language,
    maintain a polite conversational tone, and end with an offer to provide additional help.
    """
    
    @pytest.fixture(autouse=True)
    def setup_mocks(self):
        """Set up common mocks for all tests."""
        self.mock_openai_responses = {
            LanguageCode.TELUGU: [
                "ప్రధానమంత్రి కిసాన్ సమ్మాన్ నిధి పథకం రైతులకు ఆర్థిక సహాయం అందిస్తుంది. ఈ పథకం కింద సంవత్సరానికి ₹6000 మూడు విడతలుగా నేరుగా రైతుల బ్యాంక్ ఖాతాలోకి జమ చేయబడుతుంది. మీకు మరింత సమాచారం కావాలా?",
                "ఉద్యోగ అవకాశాల కోసం మీరు ప్రభుత్వ ఉద్యోగ వెబ్‌సైట్‌లను చూడవచ్చు. మీ అర్హత ఆధారంగా వివిధ పోస్టులకు దరఖాస్తు చేసుకోవచ్చు. మరేదైనా సహాయం కావాలా?",
                "విద్యార్థులకు అనేక స్కాలర్‌షిప్‌లు అందుబాటులో ఉన్నాయి. మీ విద్యా స్థాయి మరియు కుటుంబ ఆదాయం ఆధారంగా మీరు దరఖాస్తు చేసుకోవచ్చు. మీకు ఇంకా ఏదైనా తెలుసుకోవాలా?"
            ],
            LanguageCode.HINDI: [
                "प्रधानमंत्री किसान सम्मान निधि योजना किसानों को वित्तीय सहायता प्रदान करती है। इस योजना के तहत प्रति वर्ष ₹6000 तीन किस्तों में सीधे किसानों के बैंक खाते में जमा किए जाते हैं। क्या आपको और जानकारी चाहिए?",
                "नौकरी के अवसरों के लिए आप सरकारी नौकरी वेबसाइटों को देख सकते हैं। अपनी योग्यता के आधार पर विभिन्न पदों के लिए आवेदन कर सकते हैं। क्या आपको और कोई सहायता चाहिए?",
                "छात्रों के लिए कई छात्रवृत्तियां उपलब्ध हैं। अपनी शिक्षा स्तर और पारिवारिक आय के आधार पर आप आवेदन कर सकते हैं। क्या आपको कुछ और जानना है?"
            ]
        }
        yield
    
    @given(processed_query_strategy())
    @settings(max_examples=3, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_response_uses_simple_language(self, query):
        """
        Property: Generated responses should use simple, non-technical language
        appropriate for users with limited technical knowledge.
        **Validates: Requirement 5.1**
        """
        assume(len(query.transcribed_text.strip()) > 5)
        
        with patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_config, \
             patch('gramsathi_ai.services.ai_reasoning.AsyncOpenAI') as mock_openai_class, \
             patch('gramsathi_ai.services.knowledge_base.get_knowledge_base_service') as mock_kb:
            
            # Setup config
            mock_config_obj = self._create_mock_config()
            mock_config.return_value = mock_config_obj
            
            # Setup OpenAI mock
            mock_client = self._create_mock_openai_client(query.detected_language)
            mock_openai_class.return_value = mock_client
            
            # Setup knowledge base mock
            mock_kb_service = self._create_mock_knowledge_base()
            mock_kb.return_value = mock_kb_service
            
            # Create AI reasoning service
            ai_service = AIReasoningService()
            
            # Generate response
            response = await ai_service.generate_response(query)
            
            # Verify response exists and has content
            assert response is not None
            assert len(response.response_text) > 0
            
            # Check for simple language (no complex technical terms)
            technical_terms = self._get_technical_terms(query.detected_language)
            response_lower = response.response_text.lower()
            
            found_technical_terms = [term for term in technical_terms if term in response_lower]
            
            # Allow some technical terms but not excessive
            assert len(found_technical_terms) <= 2, \
                f"Response contains too many technical terms: {found_technical_terms}"
    
    @given(processed_query_strategy())
    @settings(max_examples=3, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_response_maintains_polite_tone(self, query):
        """
        Property: Generated responses should maintain a polite and respectful tone.
        **Validates: Requirement 5.6**
        """
        assume(len(query.transcribed_text.strip()) > 5)
        
        with patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_config, \
             patch('gramsathi_ai.services.ai_reasoning.AsyncOpenAI') as mock_openai_class, \
             patch('gramsathi_ai.services.knowledge_base.get_knowledge_base_service') as mock_kb:
            
            # Setup mocks
            mock_config_obj = self._create_mock_config()
            mock_config.return_value = mock_config_obj
            
            mock_client = self._create_mock_openai_client(query.detected_language)
            mock_openai_class.return_value = mock_client
            
            mock_kb_service = self._create_mock_knowledge_base()
            mock_kb.return_value = mock_kb_service
            
            # Create AI reasoning service
            ai_service = AIReasoningService()
            
            # Generate response
            response = await ai_service.generate_response(query)
            
            # Verify polite tone indicators
            polite_indicators = self._get_polite_indicators(query.detected_language)
            response_text = response.response_text
            
            # Check for at least one polite indicator
            has_polite_tone = any(indicator in response_text for indicator in polite_indicators)
            
            assert has_polite_tone, \
                f"Response lacks polite tone indicators for language {query.detected_language}"
    
    @given(processed_query_strategy())
    @settings(max_examples=3, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_response_ends_with_help_offer(self, query):
        """
        Property: Generated responses should end with an offer to provide additional help.
        **Validates: Requirement 5.5**
        """
        assume(len(query.transcribed_text.strip()) > 5)
        
        with patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_config, \
             patch('gramsathi_ai.services.ai_reasoning.AsyncOpenAI') as mock_openai_class, \
             patch('gramsathi_ai.services.knowledge_base.get_knowledge_base_service') as mock_kb:
            
            # Setup mocks
            mock_config_obj = self._create_mock_config()
            mock_config.return_value = mock_config_obj
            
            mock_client = self._create_mock_openai_client(query.detected_language)
            mock_openai_class.return_value = mock_client
            
            mock_kb_service = self._create_mock_knowledge_base()
            mock_kb.return_value = mock_kb_service
            
            # Create AI reasoning service
            ai_service = AIReasoningService()
            
            # Generate response
            response = await ai_service.generate_response(query, include_follow_ups=True)
            
            # Check for help offer in response text or follow-up questions
            help_offer_patterns = self._get_help_offer_patterns(query.detected_language)
            response_text = response.response_text
            
            # Check if response ends with help offer
            has_help_offer = any(
                pattern in response_text[-100:]  # Check last 100 characters
                for pattern in help_offer_patterns
            )
            
            # Or has follow-up questions
            has_follow_ups = len(response.follow_up_questions) > 0
            
            assert has_help_offer or has_follow_ups, \
                f"Response does not end with help offer or follow-up questions for language {query.detected_language}"
    
    @given(processed_query_strategy())
    @settings(max_examples=3, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_response_is_conversational(self, query):
        """
        Property: Generated responses should be conversational and brief,
        suitable for voice delivery.
        **Validates: Requirement 5.4**
        """
        assume(len(query.transcribed_text.strip()) > 5)
        
        with patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_config, \
             patch('gramsathi_ai.services.ai_reasoning.AsyncOpenAI') as mock_openai_class, \
             patch('gramsathi_ai.services.knowledge_base.get_knowledge_base_service') as mock_kb:
            
            # Setup mocks
            mock_config_obj = self._create_mock_config()
            mock_config.return_value = mock_config_obj
            
            mock_client = self._create_mock_openai_client(query.detected_language)
            mock_openai_class.return_value = mock_client
            
            mock_kb_service = self._create_mock_knowledge_base()
            mock_kb.return_value = mock_kb_service
            
            # Create AI reasoning service
            ai_service = AIReasoningService()
            
            # Generate response
            response = await ai_service.generate_response(query)
            
            # Check response length (should be brief for voice)
            word_count = len(response.response_text.split())
            assert word_count <= 300, \
                f"Response too long for voice delivery: {word_count} words (max 300)"
            
            # Check for conversational elements (questions, direct address)
            conversational_indicators = ['?', '।', '।', 'మీ', 'మీరు', 'आप', 'आपको']
            has_conversational_elements = any(
                indicator in response.response_text 
                for indicator in conversational_indicators
            )
            
            # Response should be reasonably sized and conversational
            assert word_count >= 10, "Response too short to be helpful"
            assert has_conversational_elements or word_count <= 100, \
                "Long response should have conversational elements"
    
    @given(processed_query_strategy())
    @settings(max_examples=3, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_response_avoids_bureaucratic_language(self, query):
        """
        Property: Generated responses should avoid legal or bureaucratic terminology.
        **Validates: Requirement 5.3**
        """
        assume(len(query.transcribed_text.strip()) > 5)
        
        with patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_config, \
             patch('gramsathi_ai.services.ai_reasoning.AsyncOpenAI') as mock_openai_class, \
             patch('gramsathi_ai.services.knowledge_base.get_knowledge_base_service') as mock_kb:
            
            # Setup mocks
            mock_config_obj = self._create_mock_config()
            mock_config.return_value = mock_config_obj
            
            mock_client = self._create_mock_openai_client(query.detected_language)
            mock_openai_class.return_value = mock_client
            
            mock_kb_service = self._create_mock_knowledge_base()
            mock_kb.return_value = mock_kb_service
            
            # Create AI reasoning service
            ai_service = AIReasoningService()
            
            # Generate response
            response = await ai_service.generate_response(query)
            
            # Check for bureaucratic terms
            bureaucratic_terms = self._get_bureaucratic_terms(query.detected_language)
            response_lower = response.response_text.lower()
            
            found_bureaucratic_terms = [
                term for term in bureaucratic_terms 
                if term in response_lower
            ]
            
            # Should avoid bureaucratic language
            assert len(found_bureaucratic_terms) <= 1, \
                f"Response contains bureaucratic terms: {found_bureaucratic_terms}"
    
    def _create_mock_config(self):
        """Create mock configuration object."""
        mock_config = Mock()
        mock_config.ai.openai_api_key = "test_key"
        mock_config.ai.openai_model = "gpt-4"
        mock_config.ai.openai_max_tokens = 500
        mock_config.ai.openai_temperature = 0.7
        mock_config.ai.max_response_length = 300
        mock_config.ai.response_timeout = 30
        mock_config.ai.max_follow_up_questions = 3
        return mock_config
    
    def _create_mock_openai_client(self, language: LanguageCode):
        """Create mock OpenAI client."""
        mock_client = Mock()
        
        # Get appropriate response for language
        responses = self.mock_openai_responses[language]
        import random
        response_text = random.choice(responses)
        
        # Create mock completion
        mock_message = Mock()
        mock_message.content = response_text
        
        mock_choice = Mock()
        mock_choice.message = mock_message
        
        mock_completion = Mock()
        mock_completion.choices = [mock_choice]
        
        # Setup async method
        mock_client.chat.completions.create = AsyncMock(return_value=mock_completion)
        
        return mock_client
    
    def _create_mock_knowledge_base(self):
        """Create mock knowledge base service."""
        mock_kb = Mock()
        
        # Mock search methods to return empty lists (no knowledge items)
        mock_kb.search_schemes = AsyncMock(return_value=[])
        mock_kb.search_jobs = AsyncMock(return_value=[])
        mock_kb.search_education_programs = AsyncMock(return_value=[])
        mock_kb.search_skill_programs = AsyncMock(return_value=[])
        
        return mock_kb
    
    def _get_technical_terms(self, language: LanguageCode) -> List[str]:
        """Get list of technical terms to avoid."""
        if language == LanguageCode.TELUGU:
            return [
                'టెక్నికల్', 'సిస్టమ్', 'ప్రోసెస్', 'ఫంక్షన్',
                'ఇంటర్ఫేస్', 'డేటాబేస్', 'అల్గోరిథం'
            ]
        else:  # Hindi
            return [
                'तकनीकी', 'सिस्टम', 'प्रोसेस', 'फंक्शन',
                'इंटरफेस', 'डेटाबेस', 'एल्गोरिथम'
            ]
    
    def _get_polite_indicators(self, language: LanguageCode) -> List[str]:
        """Get polite language indicators."""
        if language == LanguageCode.TELUGU:
            return [
                'దయచేసి', 'మీరు', 'మీకు', 'మీ', 'సహాయం',
                'నమస్కారం', 'ధన్యవాదాలు'
            ]
        else:  # Hindi
            return [
                'कृपया', 'आप', 'आपको', 'आपका', 'सहायता',
                'नमस्ते', 'धन्यवाद'
            ]
    
    def _get_help_offer_patterns(self, language: LanguageCode) -> List[str]:
        """Get help offer patterns."""
        if language == LanguageCode.TELUGU:
            return [
                'సహాయం కావాలా', 'మరింత సమాచారం', 'ఇంకా ఏదైనా',
                'మరేదైనా', 'తెలుసుకోవాలా', 'అడగండి'
            ]
        else:  # Hindi
            return [
                'सहायता चाहिए', 'और जानकारी', 'कुछ और',
                'और कोई', 'जानना है', 'पूछिए'
            ]
    
    def _get_bureaucratic_terms(self, language: LanguageCode) -> List[str]:
        """Get bureaucratic terms to avoid."""
        if language == LanguageCode.TELUGU:
            return [
                'నిబంధనలు', 'చట్టబద్ధ', 'అధికారిక', 'విధానం',
                'నియమావళి', 'ప్రక్రియ', 'అధికారం'
            ]
        else:  # Hindi
            return [
                'नियम', 'कानूनी', 'आधिकारिक', 'नीति',
                'विनियम', 'प्रक्रिया', 'अधिकार'
            ]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
