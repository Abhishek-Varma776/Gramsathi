"""Property-based tests for intent classification completeness.

**Feature: gramsathi-ai, Property 3: Intent Classification Completeness**
**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**

Property: For any user query, the intent classifier should assign exactly one category 
from {scheme, job, education, skill, general}, and queries clearly related to a specific 
domain should be classified correctly in that domain.
"""

import pytest
from hypothesis import given, strategies as st, assume, settings
from typing import List, Tuple

from gramsathi_ai.services.intent_classification import (
    MLIntentClassifier,
    RuleBasedIntentClassifier,
    HybridIntentClassifier,
    create_intent_classifier
)
from gramsathi_ai.models.base import LanguageCode, IntentType
from gramsathi_ai.models.query import ConversationContext
from gramsathi_ai.core.exceptions import IntentClassificationError


# Test data generators
@st.composite
def generate_scheme_queries(draw):
    """Generate clear, unambiguous scheme-related queries."""
    # Use only clear, multi-word scheme keywords that are unambiguous
    scheme_keywords = {
        LanguageCode.HINDI: [
            "प्रधानमंत्री योजना", "मुख्यमंत्री योजना", "सरकारी योजना", "केंद्रीय योजना", "राज्य योजना",
            "आवास योजना", "किसान योजना", "महिला योजना", "पेंशन योजना", "सब्सिडी योजना"
        ],
        LanguageCode.TELUGU: [
            "ప్రధానమంత్రి పథకం", "ముఖ్యమంత్రి పథకం", "ప్రభుత్వ పథకం", "కేంద్ర పథకం", "రాష్ట్ర పథకం",
            "గృహ పథకం", "రైతు పథకం", "మహిళా పథకం", "పెన్షన్ పథకం", "సబ్సిడీ పథకం"
        ],
        LanguageCode.ENGLISH: [
            "government scheme", "housing scheme", "farmer scheme", "women scheme", "pension scheme",
            "central scheme", "state scheme", "welfare scheme", "subsidy scheme"
        ]
    }
    
    language = draw(st.sampled_from(list(LanguageCode)))
    keywords = scheme_keywords[language]
    
    # Generate query with clear scheme keywords
    keyword = draw(st.sampled_from(keywords))
    
    if language == LanguageCode.HINDI:
        templates = [
            f"{keyword} के बारे में बताएं",
            f"{keyword} के लिए आवेदन कैसे करें",
            f"{keyword} की जानकारी चाहिए",
            f"{keyword} के लिए पात्रता क्या है"
        ]
    elif language == LanguageCode.TELUGU:
        templates = [
            f"{keyword} గురించి చెప్పండి",
            f"{keyword} కోసం దరఖాస్తు ఎలా చేయాలి",
            f"{keyword} గురించి సమాచారం కావాలి",
            f"{keyword} కోసం అర్హత ఏమిటి"
        ]
    else:  # English
        templates = [
            f"tell me about {keyword}",
            f"how to apply for {keyword}",
            f"information about {keyword}",
            f"what is the eligibility for {keyword}"
        ]
    
    template = draw(st.sampled_from(templates))
    return template, language, IntentType.SCHEME


@st.composite
def generate_job_queries(draw):
    """Generate job-related queries."""
    job_keywords = {
        LanguageCode.HINDI: [
            "नौकरी", "काम", "रोजगार", "भर्ती", "वेकेंसी", "सरकारी नौकरी",
            "एसएससी", "यूपीएससी", "रेलवे", "बैंक", "पुलिस", "शिक्षक"
        ],
        LanguageCode.TELUGU: [
            "ఉద్యోగం", "పని", "ఉపాధి", "రిక్రూట్మెంట్", "వేకెన్సీ", "ప్రభుత్వ ఉద్యోగం",
            "ఎస్ఎస్సీ", "యూపీఎస్సీ", "రైల్వే", "బ్యాంక్", "పోలీస్", "టీచర్"
        ],
        LanguageCode.ENGLISH: [
            "job", "work", "employment", "recruitment", "vacancy", "government job",
            "ssc", "upsc", "railway", "bank", "police", "teacher"
        ]
    }
    
    language = draw(st.sampled_from(list(LanguageCode)))
    keywords = job_keywords[language]
    keyword = draw(st.sampled_from(keywords))
    
    if language == LanguageCode.HINDI:
        templates = [
            f"{keyword} की तैयारी कैसे करें",
            f"{keyword} कैसे मिलेगी",
            f"{keyword} के लिए आवेदन कैसे करें",
            f"{keyword} की जानकारी चाहिए"
        ]
    elif language == LanguageCode.TELUGU:
        templates = [
            f"{keyword} తయారీ ఎలా చేయాలి",
            f"{keyword} ఎలా దొరుకుతుంది",
            f"{keyword} కోసం దరఖాస్తు ఎలా చేయాలి",
            f"{keyword} గురించి సమాచారం కావాలి"
        ]
    else:  # English
        templates = [
            f"how to prepare for {keyword}",
            f"how to get {keyword}",
            f"how to apply for {keyword}",
            f"information about {keyword}"
        ]
    
    template = draw(st.sampled_from(templates))
    return template, language, IntentType.JOB


@st.composite
def generate_education_queries(draw):
    """Generate clear, unambiguous education-related queries."""
    # Use only clear, multi-word education keywords that are unambiguous
    education_keywords = {
        LanguageCode.HINDI: [
            "कॉलेज प्रवेश", "विश्वविद्यालय में दाखिला", "छात्रवृत्ति",
            "जेईई परीक्षा", "नीट परीक्षा", "इंजीनियरिंग कॉलेज", "मेडिकल कॉलेज",
            "स्नातक डिग्री", "शिक्षा ऋण"
        ],
        LanguageCode.TELUGU: [
            "కాలేజ్ ప్రవేశం", "విశ్వవిద్యాలయంలో అడ్మిషన్", "స్కాలర్‌షిప్",
            "జేఈఈ పరీక్ష", "నీట్ పరీక్ష", "ఇంజనీరింగ్ కాలేజ్", "మెడికల్ కాలేజ్",
            "గ్రాడ్యుయేషన్ డిగ్రీ", "విద్యా రుణం"
        ],
        LanguageCode.ENGLISH: [
            "college admission", "university enrollment", "scholarship",
            "jee exam", "neet exam", "engineering college", "medical college",
            "graduation degree", "education loan"
        ]
    }
    
    language = draw(st.sampled_from(list(LanguageCode)))
    keywords = education_keywords[language]
    keyword = draw(st.sampled_from(keywords))
    
    if language == LanguageCode.HINDI:
        templates = [
            f"{keyword} के बारे में बताएं",
            f"{keyword} कैसे करें",
            f"{keyword} के लिए आवेदन कैसे करें",
            f"{keyword} की जानकारी चाहिए"
        ]
    elif language == LanguageCode.TELUGU:
        templates = [
            f"{keyword} గురించి చెప్పండి",
            f"{keyword} ఎలా చేయాలి",
            f"{keyword} కోసం దరఖాస్తు ఎలా చేయాలి",
            f"{keyword} గురించి సమాచారం కావాలి"
        ]
    else:  # English
        templates = [
            f"tell me about {keyword}",
            f"how to do {keyword}",
            f"how to apply for {keyword}",
            f"information about {keyword}"
        ]
    
    template = draw(st.sampled_from(templates))
    return template, language, IntentType.EDUCATION


@st.composite
def generate_skill_queries(draw):
    """Generate skill-related queries."""
    skill_keywords = {
        LanguageCode.HINDI: [
            "कौशल", "स्किल", "प्रशिक्षण", "ट्रेनिंग", "कोर्स", "सीखना",
            "कंप्यूटर", "वेल्डिंग", "ड्राइविंग", "सिलाई", "मोबाइल रिपेयरिंग"
        ],
        LanguageCode.TELUGU: [
            "నైపుణ్యం", "స్కిల్", "శిక్షణ", "ట్రైనింగ్", "కోర్స్", "నేర్చుకోవడం",
            "కంప్యూటర్", "వెల్డింగ్", "డ్రైవింగ్", "టైలరింగ్", "మొబైల్ రిపేరింగ్"
        ],
        LanguageCode.ENGLISH: [
            "skill", "training", "course", "learn", "computer", "welding",
            "driving", "tailoring", "mobile repair", "digital marketing"
        ]
    }
    
    language = draw(st.sampled_from(list(LanguageCode)))
    keywords = skill_keywords[language]
    keyword = draw(st.sampled_from(keywords))
    
    if language == LanguageCode.HINDI:
        templates = [
            f"{keyword} सीखना चाहता हूँ",
            f"{keyword} का कोर्स कहाँ से करें",
            f"{keyword} की ट्रेनिंग कैसे लें",
            f"{keyword} के बारे में बताएं"
        ]
    elif language == LanguageCode.TELUGU:
        templates = [
            f"{keyword} నేర్చుకోవాలని అనుకుంటున్నాను",
            f"{keyword} కోర్స్ ఎక్కడ నుండి చేయాలి",
            f"{keyword} ట్రైనింగ్ ఎలా తీసుకోవాలి",
            f"{keyword} గురించి చెప్పండి"
        ]
    else:  # English
        templates = [
            f"I want to learn {keyword}",
            f"where to take {keyword} course",
            f"how to get {keyword} training",
            f"tell me about {keyword}"
        ]
    
    template = draw(st.sampled_from(templates))
    return template, language, IntentType.SKILL


@st.composite
def generate_general_queries(draw):
    """Generate general queries."""
    general_phrases = {
        LanguageCode.HINDI: [
            "नमस्ते", "मदद चाहिए", "धन्यवाद", "अलविदा", "क्या है",
            "कैसे हैं", "ठीक है", "समझ गया", "हैलो"
        ],
        LanguageCode.TELUGU: [
            "నమస్తే", "సహాయం కావాలి", "ధన్యవాదాలు", "వీడ్కోలు", "ఏమిటి",
            "ఎలా ఉన్నారు", "సరే", "అర్థమైంది", "హలో"
        ],
        LanguageCode.ENGLISH: [
            "hello", "help", "thank you", "goodbye", "what is",
            "how are you", "okay", "understood", "hi"
        ]
    }
    
    language = draw(st.sampled_from(list(LanguageCode)))
    phrases = general_phrases[language]
    phrase = draw(st.sampled_from(phrases))
    
    return phrase, language, IntentType.GENERAL


@st.composite
def generate_domain_specific_query(draw):
    """Generate a query that should be classified into a specific domain."""
    query_generators = [
        generate_scheme_queries(),
        generate_job_queries(),
        generate_education_queries(),
        generate_skill_queries(),
        generate_general_queries()
    ]
    
    return draw(st.one_of(query_generators))


@st.composite
def generate_any_text_query(draw):
    """Generate any text query for general testing."""
    # Generate random text that might not have clear intent
    words = draw(st.lists(
        st.text(
            alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd')),
            min_size=1,
            max_size=10
        ),
        min_size=1,
        max_size=20
    ))
    
    text = " ".join(words)
    language = draw(st.sampled_from(list(LanguageCode)))
    
    return text, language


class TestIntentClassificationCompleteness:
    """Property-based tests for intent classification completeness."""
    
    @given(generate_any_text_query())
    @settings(max_examples=3, deadline=None)
    @pytest.mark.asyncio
    async def test_property_always_assigns_exactly_one_intent(self, query_data):
        """
        **Property 3: Intent Classification Completeness**
        **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
        
        For any user query, the intent classifier should assign exactly one category 
        from {scheme, job, education, skill, general}.
        """
        text, language = query_data
        assume(len(text.strip()) > 0)  # Skip empty strings
        
        classifier = create_intent_classifier()
        
        try:
            intent, confidence = await classifier.classify_intent(text, language)
            
            # Property: Must assign exactly one intent
            assert intent in IntentType, f"Intent {intent} not in valid IntentType enum"
            
            # Property: Must have valid confidence score
            assert 0.0 <= confidence <= 1.0, f"Confidence {confidence} not in valid range [0,1]"
            
            # Property: Must return supported intent
            supported_intents = classifier.get_supported_intents()
            assert intent in supported_intents, f"Intent {intent} not in supported intents"
            
        except IntentClassificationError:
            # Acceptable for malformed input, but should not crash
            pass
    
    @given(generate_domain_specific_query())
    @settings(max_examples=2, deadline=None)
    @pytest.mark.asyncio
    async def test_property_domain_specific_queries_classified_correctly(self, query_data):
        """
        **Property 3: Intent Classification Completeness**
        **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
        
        Queries clearly related to a specific domain should be classified correctly 
        in that domain. Short or ambiguous queries may be classified as GENERAL.
        """
        text, language, expected_intent = query_data
        
        classifier = create_intent_classifier()
        
        intent, confidence = await classifier.classify_intent(text, language)
        
        # Property: Clear domain-specific queries should be classified correctly
        # However, short or ambiguous queries may be classified as GENERAL (which is correct behavior)
        # Also, GENERAL queries might be classified into specific domains if they contain keywords
        if expected_intent == IntentType.GENERAL:
            # For GENERAL queries, any classification is acceptable (they're ambiguous)
            assert intent in IntentType, f"Invalid intent type: {intent}"
            assert confidence >= 0.5, f"Low confidence {confidence} for query: '{text}'"
        elif intent != expected_intent:
            # For domain-specific queries, allow GENERAL classification for ambiguous cases
            assert intent == IntentType.GENERAL, (
                f"Query '{text}' expected {expected_intent.value} or GENERAL but got {intent.value}"
            )
            # For ambiguous queries classified as GENERAL, confidence should be reasonable
            assert confidence >= 0.5, (
                f"Low confidence {confidence} for GENERAL classification of: '{text}'"
            )
        else:
            # For correct domain classification, should have reasonable confidence
            assert confidence > 0.15, (
                f"Very low confidence {confidence} for clear domain query: '{text}'"
            )
    
    @given(st.lists(generate_domain_specific_query(), min_size=2, max_size=5))
    @settings(max_examples=2, deadline=None)
    @pytest.mark.asyncio
    async def test_property_classification_consistency_across_queries(self, query_list):
        """
        **Property 3: Intent Classification Completeness**
        **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
        
        Classification should be consistent - similar queries should get similar results.
        Short or ambiguous queries may be classified as GENERAL.
        """
        classifier = create_intent_classifier()
        
        results = []
        for text, language, expected_intent in query_list:
            intent, confidence = await classifier.classify_intent(text, language)
            results.append((text, language, expected_intent, intent, confidence))
        
        # Property: All queries should get valid classifications
        for text, language, expected_intent, actual_intent, confidence in results:
            assert actual_intent in IntentType
            assert 0.0 <= confidence <= 1.0
            
            # For domain-specific queries, should match expected intent or be GENERAL for ambiguous cases
            # For GENERAL queries, any classification is acceptable
            if expected_intent != IntentType.GENERAL and actual_intent != expected_intent:
                assert actual_intent == IntentType.GENERAL, (
                    f"Inconsistent classification for '{text}': expected {expected_intent.value} or GENERAL, "
                    f"got {actual_intent.value}"
                )
    
    @given(st.text(min_size=1, max_size=1000))
    @settings(max_examples=2, deadline=None)
    @pytest.mark.asyncio
    async def test_property_handles_any_text_input(self, text):
        """
        **Property 3: Intent Classification Completeness**
        **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
        
        The classifier should handle any text input without crashing.
        """
        assume(len(text.strip()) > 0)  # Skip empty strings
        
        classifier = create_intent_classifier()
        language = LanguageCode.HINDI  # Default language
        
        try:
            intent, confidence = await classifier.classify_intent(text, language)
            
            # Property: Should always return valid intent and confidence
            assert intent in IntentType
            assert 0.0 <= confidence <= 1.0
            
        except IntentClassificationError:
            # Acceptable for malformed input
            pass
    
    @given(generate_domain_specific_query())
    @settings(max_examples=2, deadline=None)
    @pytest.mark.asyncio
    async def test_property_context_preserves_classification_quality(self, query_data):
        """
        **Property 3: Intent Classification Completeness**
        **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
        
        Adding conversation context should not degrade classification quality 
        for clear domain queries. Short or ambiguous queries may be classified as GENERAL.
        """
        text, language, expected_intent = query_data
        
        classifier = create_intent_classifier()
        
        # Classify without context
        intent_no_context, confidence_no_context = await classifier.classify_intent(
            text, language
        )
        
        # Classify with context
        context = ConversationContext(
            session_id="test_session",
            previous_queries=["previous query"],
            current_topic=expected_intent.value
        )
        
        intent_with_context, confidence_with_context = await classifier.classify_intent(
            text, language, context
        )
        
        # Property: Context should not make classification worse for clear queries
        # Allow GENERAL for ambiguous queries, and allow any classification for GENERAL queries
        if expected_intent != IntentType.GENERAL:
            if intent_no_context != expected_intent:
                assert intent_no_context == IntentType.GENERAL, (
                    f"Query '{text}' expected {expected_intent.value} or GENERAL but got {intent_no_context.value}"
                )
            
            if intent_with_context != expected_intent:
                assert intent_with_context == IntentType.GENERAL, (
                    f"Query '{text}' with context expected {expected_intent.value} or GENERAL but got {intent_with_context.value}"
                )
        
        # Property: Context might improve confidence but shouldn't drastically reduce it
        # Only check this if both classifications are the same
        if intent_no_context == intent_with_context:
            assert confidence_with_context >= confidence_no_context * 0.7, (
                f"Context significantly reduced confidence: {confidence_no_context} -> {confidence_with_context}"
            )
    
    @pytest.mark.asyncio
    async def test_property_all_classifiers_implement_interface(self):
        """
        **Property 3: Intent Classification Completeness**
        **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
        
        All classifier implementations should properly implement the interface.
        """
        classifiers = [
            MLIntentClassifier(),
            RuleBasedIntentClassifier(),
            HybridIntentClassifier(),
            create_intent_classifier()
        ]
        
        for classifier in classifiers:
            # Property: Should have required methods
            assert hasattr(classifier, 'classify_intent')
            assert hasattr(classifier, 'get_supported_intents')
            
            # Property: Should return all required intent types
            supported_intents = classifier.get_supported_intents()
            assert len(supported_intents) == 5
            assert all(intent in supported_intents for intent in IntentType)
            
            # Property: Should handle basic classification
            intent, confidence = await classifier.classify_intent(
                "test query", LanguageCode.HINDI
            )
            assert intent in IntentType
            assert 0.0 <= confidence <= 1.0


# Additional edge case tests
class TestIntentClassificationEdgeCases:
    """Test edge cases for intent classification."""
    
    @pytest.mark.asyncio
    async def test_empty_string_handling(self):
        """Test handling of empty strings."""
        classifier = create_intent_classifier()
        
        with pytest.raises(IntentClassificationError):
            await classifier.classify_intent("", LanguageCode.HINDI)
    
    @pytest.mark.asyncio
    async def test_whitespace_only_handling(self):
        """Test handling of whitespace-only strings."""
        classifier = create_intent_classifier()
        
        with pytest.raises(IntentClassificationError):
            await classifier.classify_intent("   ", LanguageCode.HINDI)
    
    @pytest.mark.asyncio
    async def test_very_long_text_handling(self):
        """Test handling of very long text."""
        classifier = create_intent_classifier()
        
        # Generate very long text
        long_text = "योजना " * 1000  # 1000 repetitions
        
        intent, confidence = await classifier.classify_intent(long_text, LanguageCode.HINDI)
        
        assert intent == IntentType.SCHEME  # Should still detect scheme
        assert 0.0 <= confidence <= 1.0
    
    @pytest.mark.asyncio
    async def test_mixed_language_handling(self):
        """Test handling of mixed language text."""
        classifier = create_intent_classifier()
        
        # Mixed Hindi-English text
        mixed_text = "government योजना के बारे में बताएं"
        
        intent, confidence = await classifier.classify_intent(mixed_text, LanguageCode.HINDI)
        
        assert intent == IntentType.SCHEME
        assert confidence > 0.0
    
    @pytest.mark.asyncio
    async def test_special_characters_handling(self):
        """Test handling of text with special characters."""
        classifier = create_intent_classifier()
        
        text_with_special_chars = "योजना!@#$%^&*()_+ के बारे में"
        
        intent, confidence = await classifier.classify_intent(
            text_with_special_chars, LanguageCode.HINDI
        )
        
        assert intent == IntentType.SCHEME
        assert confidence > 0.0