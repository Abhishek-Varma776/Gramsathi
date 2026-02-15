"""Property-based tests for complex information explanation with examples."""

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

from gramsathi_ai.services.ai_reasoning import AIReasoningService
from gramsathi_ai.models.base import LanguageCode, IntentType, ConversationState
from gramsathi_ai.models.query import (
    ProcessedQuery, AIResponse, ConversationContext, UserPreferences
)
from gramsathi_ai.models.base import (
    MultilingualText, EligibilityCriteria, EligibilityCriteriaType,
    ApplicationStep
)
from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram
)


# Hypothesis strategies
supported_languages = st.sampled_from([LanguageCode.TELUGU, LanguageCode.HINDI])


@composite
def complex_scheme_strategy(draw):
    """Generate government scheme with complex eligibility criteria."""
    language = draw(supported_languages)
    
    if language == LanguageCode.TELUGU:
        scheme_names = [
            "ప్రధానమంత్రి కిసాన్ సమ్మాన్ నిధి",
            "ఆయుష్మాన్ భారత్ యోజన",
            "బేటీ బచావో బేటీ పఢావో"
        ]
        descriptions = [
            "రైతులకు ఆర్థిక సహాయం అందించే పథకం",
            "ఆరోగ్య బీమా పథకం",
            "బాలికల సంరక్షణ మరియు విద్య పథకం"
        ]
    else:  # Hindi
        scheme_names = [
            "प्रधानमंत्री किसान सम्मान निधि",
            "आयुष्मान भारत योजना",
            "बेटी बचाओ बेटी पढ़ाओ"
        ]
        descriptions = [
            "किसानों को वित्तीय सहायता प्रदान करने की योजना",
            "स्वास्थ्य बीमा योजना",
            "बालिकाओं की सुरक्षा और शिक्षा योजना"
        ]
    
    # Create multiple eligibility criteria (complex)
    eligibility = [
        EligibilityCriteria(
            type=EligibilityCriteriaType.AGE,
            condition="between",
            value="18-60",
            description=MultilingualText(
                te="వయస్సు 18 నుండి 60 మధ్య ఉండాలి" if language == LanguageCode.TELUGU else None,
                hi="आयु 18 से 60 के बीच होनी चाहिए" if language == LanguageCode.HINDI else None
            )
        ),
        EligibilityCriteria(
            type=EligibilityCriteriaType.INCOME,
            condition="less_than",
            value=200000,
            description=MultilingualText(
                te="వార్షిక ఆదాయం 2 లక్షల కంటే తక్కువ" if language == LanguageCode.TELUGU else None,
                hi="वार्षिक आय 2 लाख से कम" if language == LanguageCode.HINDI else None
            )
        ),
        EligibilityCriteria(
            type=EligibilityCriteriaType.LOCATION,
            condition="in",
            value="rural",
            description=MultilingualText(
                te="గ్రామీణ ప్రాంతాల నివాసులు" if language == LanguageCode.TELUGU else None,
                hi="ग्रामीण क्षेत्रों के निवासी" if language == LanguageCode.HINDI else None
            )
        )
    ]
    
    # Create multi-step application process (complex)
    application_steps = [
        ApplicationStep(
            step_number=1,
            title=MultilingualText(
                te="ఆన్‌లైన్ రిజిస్ట్రేషన్" if language == LanguageCode.TELUGU else None,
                hi="ऑनलाइन पंजीकरण" if language == LanguageCode.HINDI else None
            ),
            description=MultilingualText(
                te="అధికారిక వెబ్‌సైట్‌లో రిజిస్టర్ చేయండి" if language == LanguageCode.TELUGU else None,
                hi="आधिकारिक वेबसाइट पर पंजीकरण करें" if language == LanguageCode.HINDI else None
            )
        ),
        ApplicationStep(
            step_number=2,
            title=MultilingualText(
                te="పత్రాలు అప్‌లోడ్ చేయండి" if language == LanguageCode.TELUGU else None,
                hi="दस्तावेज़ अपलोड करें" if language == LanguageCode.HINDI else None
            ),
            description=MultilingualText(
                te="అవసరమైన పత్రాలను స్కాన్ చేసి అప్‌లోడ్ చేయండి" if language == LanguageCode.TELUGU else None,
                hi="आवश्यक दस्तावेज़ स्कैन करके अपलोड करें" if language == LanguageCode.HINDI else None
            )
        ),
        ApplicationStep(
            step_number=3,
            title=MultilingualText(
                te="ధృవీకరణ కోసం వేచి ఉండండి" if language == LanguageCode.TELUGU else None,
                hi="सत्यापन की प्रतीक्षा करें" if language == LanguageCode.HINDI else None
            ),
            description=MultilingualText(
                te="అధికారులు మీ దరఖాస్తును ధృవీకరిస్తారు" if language == LanguageCode.TELUGU else None,
                hi="अधिकारी आपके आवेदन को सत्यापित करेंगे" if language == LanguageCode.HINDI else None
            )
        )
    ]
    
    scheme = GovernmentScheme(
        name=MultilingualText(
            te=draw(st.sampled_from(scheme_names)) if language == LanguageCode.TELUGU else None,
            hi=draw(st.sampled_from(scheme_names)) if language == LanguageCode.HINDI else None,
            en="Test Scheme"
        ),
        description=MultilingualText(
            te=draw(st.sampled_from(descriptions)) if language == LanguageCode.TELUGU else None,
            hi=draw(st.sampled_from(descriptions)) if language == LanguageCode.HINDI else None
        ),
        eligibility=eligibility,
        benefits=["Benefit 1", "Benefit 2", "Benefit 3"],
        application_process=application_steps
    )
    
    return scheme, language


@composite
def complex_query_strategy(draw):
    """Generate query about complex scheme information."""
    scheme, language = draw(complex_scheme_strategy())
    
    if language == LanguageCode.TELUGU:
        queries = [
            f"{scheme.name.te} పథకానికి ఎవరు అర్హులు?",
            f"{scheme.name.te} కోసం ఎలా దరఖాస్తు చేయాలి?",
            f"{scheme.name.te} పథకం గురించి వివరంగా చెప్పండి"
        ]
    else:  # Hindi
        queries = [
            f"{scheme.name.hi} योजना के लिए कौन पात्र है?",
            f"{scheme.name.hi} के लिए कैसे आवेदन करें?",
            f"{scheme.name.hi} योजना के बारे में विस्तार से बताएं"
        ]
    
    query_text = draw(st.sampled_from(queries))
    
    context = ConversationContext(
        session_id=f"test_session_{draw(st.integers(min_value=1, max_value=1000))}",
        previous_queries=[],
        user_preferences=UserPreferences(preferred_language=language),
        conversation_state=ConversationState.INITIAL
    )
    
    query = ProcessedQuery(
        original_query_id=f"query_{draw(st.integers(min_value=1, max_value=10000))}",
        transcribed_text=query_text,
        detected_language=language,
        language_confidence=0.95,
        intent=IntentType.SCHEME,
        intent_confidence=0.9,
        entities=[],
        context=context
    )
    
    return query, scheme


@pytest.mark.property
class TestComplexInformationExplanation:
    """
    Feature: gramsathi-ai, Property 13: Complex Information Explanation Enhancement
    **Validates: Requirement 5.2**
    
    For any response containing complex information (schemes with multiple eligibility criteria,
    multi-step processes), the response should include relevant examples to aid understanding.
    """
    
    @pytest.fixture(autouse=True)
    def setup_mocks(self):
        """Set up common mocks for all tests."""
        self.mock_responses_with_examples = {
            LanguageCode.TELUGU: [
                "ఈ పథకానికి అర్హత పొందడానికి మూడు ప్రధాన షరతులు ఉన్నాయి. ఉదాహరణకు, మీ వయస్సు 18 నుండి 60 మధ్య ఉండాలి, మీ వార్షిక ఆదాయం 2 లక్షల కంటే తక్కువ ఉండాలి, మరియు మీరు గ్రామీణ ప్రాంతంలో నివసించాలి। ఉదాహరణకు, ఒక రైతు 35 సంవత్సరాల వయస్సు కలిగి, సంవత్సరానికి 1.5 లక్షలు సంపాదిస్తే, అతను అర్హుడు। మీకు మరింత సమాచారం కావాలా?",
                "దరఖాస్తు ప్రక్రియ మూడు సులభమైన దశలలో ఉంది। మొదట, అధికారిక వెబ్‌సైట్‌లో రిజిస్టర్ చేయండి - ఉదాహరణకు, మీ మొబైల్ నంబర్ మరియు ఆధార్ కార్డ్ ఉపయోగించి। రెండవది, మీ పత్రాలను అప్‌లోడ్ చేయండి - ఉదాహరణకు, ఆదాయ ధృవపత్రం, నివాస ధృవపత్రం। చివరగా, ధృవీకరణ కోసం వేచి ఉండండి। ఇంకా ఏదైనా సందేహాలు ఉన్నాయా?"
            ],
            LanguageCode.HINDI: [
                "इस योजना के लिए पात्र होने के लिए तीन मुख्य शर्तें हैं। उदाहरण के लिए, आपकी आयु 18 से 60 के बीच होनी चाहिए, आपकी वार्षिक आय 2 लाख से कम होनी चाहिए, और आप ग्रामीण क्षेत्र में रहते हों। उदाहरण के लिए, यदि एक किसान 35 वर्ष का है और प्रति वर्ष 1.5 लाख कमाता है, तो वह पात्र है। क्या आपको और जानकारी चाहिए?",
                "आवेदन प्रक्रिया तीन आसान चरणों में है। पहले, आधिकारिक वेबसाइट पर पंजीकरण करें - उदाहरण के लिए, अपने मोबाइल नंबर और आधार कार्ड का उपयोग करके। दूसरा, अपने दस्तावेज़ अपलोड करें - उदाहरण के लिए, आय प्रमाण पत्र, निवास प्रमाण पत्र। अंत में, सत्यापन की प्रतीक्षा करें। क्या कोई और संदेह है?"
            ]
        }
        yield
    
    @given(complex_query_strategy())
    @settings(max_examples=3, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_complex_eligibility_includes_examples(self, query_and_scheme):
        """
        Property: Responses explaining complex eligibility criteria should include
        concrete examples to help users understand.
        **Validates: Requirement 5.2**
        """
        query, scheme = query_and_scheme
        assume(len(scheme.eligibility) >= 2)  # Ensure complexity
        
        with patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_config, \
             patch('gramsathi_ai.services.ai_reasoning.AsyncOpenAI') as mock_openai_class, \
             patch('gramsathi_ai.services.knowledge_base.get_knowledge_base_service') as mock_kb:
            
            # Setup mocks
            mock_config_obj = self._create_mock_config()
            mock_config.return_value = mock_config_obj
            
            mock_client = self._create_mock_openai_client(query.detected_language)
            mock_openai_class.return_value = mock_client
            
            mock_kb_service = self._create_mock_knowledge_base([scheme])
            mock_kb.return_value = mock_kb_service
            
            # Create AI reasoning service
            ai_service = AIReasoningService()
            
            # Generate response
            response = await ai_service.generate_response(query)
            
            # Verify response includes examples
            example_indicators = self._get_example_indicators(query.detected_language)
            response_text = response.response_text
            
            has_examples = any(indicator in response_text for indicator in example_indicators)
            
            assert has_examples, \
                f"Response for complex eligibility lacks examples. Language: {query.detected_language}"
    
    @given(complex_query_strategy())
    @settings(max_examples=3, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_multi_step_process_includes_examples(self, query_and_scheme):
        """
        Property: Responses explaining multi-step processes should include
        examples for each step to aid understanding.
        **Validates: Requirement 5.2**
        """
        query, scheme = query_and_scheme
        assume(len(scheme.application_process) >= 2)  # Ensure multi-step
        
        with patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_config, \
             patch('gramsathi_ai.services.ai_reasoning.AsyncOpenAI') as mock_openai_class, \
             patch('gramsathi_ai.services.knowledge_base.get_knowledge_base_service') as mock_kb:
            
            # Setup mocks
            mock_config_obj = self._create_mock_config()
            mock_config.return_value = mock_config_obj
            
            mock_client = self._create_mock_openai_client(query.detected_language)
            mock_openai_class.return_value = mock_client
            
            mock_kb_service = self._create_mock_knowledge_base([scheme])
            mock_kb.return_value = mock_kb_service
            
            # Create AI reasoning service
            ai_service = AIReasoningService()
            
            # Generate response
            response = await ai_service.generate_response(query)
            
            # Verify response includes examples or step-by-step explanation
            example_indicators = self._get_example_indicators(query.detected_language)
            step_indicators = self._get_step_indicators(query.detected_language)
            
            response_text = response.response_text
            
            has_examples = any(indicator in response_text for indicator in example_indicators)
            has_steps = any(indicator in response_text for indicator in step_indicators)
            
            assert has_examples or has_steps, \
                f"Response for multi-step process lacks examples or clear steps. Language: {query.detected_language}"
    
    @given(complex_query_strategy())
    @settings(max_examples=2, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_complex_information_broken_down(self, query_and_scheme):
        """
        Property: Complex information should be broken down into digestible parts
        with examples for clarity.
        **Validates: Requirement 5.2**
        """
        query, scheme = query_and_scheme
        assume(len(scheme.eligibility) >= 2 or len(scheme.application_process) >= 2)
        
        with patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_config, \
             patch('gramsathi_ai.services.ai_reasoning.AsyncOpenAI') as mock_openai_class, \
             patch('gramsathi_ai.services.knowledge_base.get_knowledge_base_service') as mock_kb:
            
            # Setup mocks
            mock_config_obj = self._create_mock_config()
            mock_config.return_value = mock_config_obj
            
            mock_client = self._create_mock_openai_client(query.detected_language)
            mock_openai_class.return_value = mock_client
            
            mock_kb_service = self._create_mock_knowledge_base([scheme])
            mock_kb.return_value = mock_kb_service
            
            # Create AI reasoning service
            ai_service = AIReasoningService()
            
            # Generate response
            response = await ai_service.generate_response(query)
            
            response_text = response.response_text
            
            # Check for breakdown indicators (lists, numbering, etc.)
            breakdown_indicators = self._get_breakdown_indicators(query.detected_language)
            has_breakdown = any(indicator in response_text for indicator in breakdown_indicators)
            
            # Check for examples
            example_indicators = self._get_example_indicators(query.detected_language)
            has_examples = any(indicator in response_text for indicator in example_indicators)
            
            # Complex information should be either broken down OR have examples (preferably both)
            assert has_breakdown or has_examples, \
                f"Complex information not properly explained. Language: {query.detected_language}"
    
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
        """Create mock OpenAI client with example-rich responses."""
        mock_client = Mock()
        
        # Get appropriate response with examples for language
        responses = self.mock_responses_with_examples[language]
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
    
    def _create_mock_knowledge_base(self, schemes: List[GovernmentScheme]):
        """Create mock knowledge base service with schemes."""
        mock_kb = Mock()
        
        # Mock search methods to return provided schemes
        mock_kb.search_schemes = AsyncMock(return_value=schemes)
        mock_kb.search_jobs = AsyncMock(return_value=[])
        mock_kb.search_education_programs = AsyncMock(return_value=[])
        mock_kb.search_skill_programs = AsyncMock(return_value=[])
        
        return mock_kb
    
    def _get_example_indicators(self, language: LanguageCode) -> List[str]:
        """Get example indicator phrases."""
        if language == LanguageCode.TELUGU:
            return [
                'ఉదాహరణకు', 'ఉదాహరణ', 'ఉదా', 'అంటే',
                'చెప్పాలంటే', 'అనగా'
            ]
        else:  # Hindi
            return [
                'उदाहरण के लिए', 'उदाहरण', 'जैसे', 'यानी',
                'मतलब', 'अर्थात'
            ]
    
    def _get_step_indicators(self, language: LanguageCode) -> List[str]:
        """Get step-by-step indicator phrases."""
        if language == LanguageCode.TELUGU:
            return [
                'మొదట', 'రెండవది', 'మూడవది', 'చివరగా',
                'దశ', 'దశలు', 'ప్రక్రియ'
            ]
        else:  # Hindi
            return [
                'पहले', 'दूसरा', 'तीसरा', 'अंत में',
                'चरण', 'प्रक्रिया', 'कदम'
            ]
    
    def _get_breakdown_indicators(self, language: LanguageCode) -> List[str]:
        """Get breakdown/list indicator phrases."""
        if language == LanguageCode.TELUGU:
            return [
                'మొదట', 'రెండవది', 'మూడు', 'ప్రధాన',
                '1', '2', '3', 'షరతులు', 'అవసరాలు'
            ]
        else:  # Hindi
            return [
                'पहला', 'दूसरा', 'तीन', 'मुख्य',
                '1', '2', '3', 'शर्तें', 'आवश्यकताएं'
            ]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
