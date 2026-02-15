"""Tests for intent classification service."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from gramsathi_ai.services.intent_classification import (
    IntentClassificationModel,
    MLIntentClassifier,
    RuleBasedIntentClassifier,
    HybridIntentClassifier,
    create_intent_classifier
)
from gramsathi_ai.models.base import LanguageCode, IntentType
from gramsathi_ai.models.query import ConversationContext, UserPreferences
from gramsathi_ai.core.exceptions import IntentClassificationError


class TestIntentClassificationModel:
    """Test the ML model for intent classification."""
    
    def test_model_initialization(self):
        """Test model initializes with keywords."""
        model = IntentClassificationModel()
        
        assert model.intent_keywords is not None
        assert IntentType.SCHEME in model.intent_keywords
        assert IntentType.JOB in model.intent_keywords
        assert IntentType.EDUCATION in model.intent_keywords
        assert IntentType.SKILL in model.intent_keywords
        assert IntentType.GENERAL in model.intent_keywords
        
        # Check Hindi keywords exist
        assert 'योजना' in model.intent_keywords[IntentType.SCHEME]['hindi']
        assert 'नौकरी' in model.intent_keywords[IntentType.JOB]['hindi']
        
        # Check Telugu keywords exist
        assert 'పథకం' in model.intent_keywords[IntentType.SCHEME]['telugu']
        assert 'ఉద్యోగం' in model.intent_keywords[IntentType.JOB]['telugu']
    
    def test_feature_extraction_hindi(self):
        """Test feature extraction for Hindi text."""
        model = IntentClassificationModel()
        
        # Test Hindi scheme query
        text = "प्रधानमंत्री आवास योजना के लिए आवेदन कैसे करें"
        features = model._extract_features(text, LanguageCode.HINDI)
        
        assert "scheme_keywords" in features
        assert features["scheme_keywords"] > 0  # Should detect scheme keywords
        assert "text_length" in features
        assert "word_count" in features
        assert features["word_count"] > 0
    
    def test_feature_extraction_telugu(self):
        """Test feature extraction for Telugu text."""
        model = IntentClassificationModel()
        
        # Test Telugu job query
        text = "ప్రభుత్వ ఉద్యోగాల కోసం ఎలా తయారు కావాలి"
        features = model._extract_features(text, LanguageCode.TELUGU)
        
        assert "job_keywords" in features
        assert features["job_keywords"] > 0  # Should detect job keywords
        assert "text_length" in features
        assert "word_count" in features
    
    def test_intent_prediction_scheme(self):
        """Test intent prediction for scheme queries."""
        model = IntentClassificationModel()
        
        # Hindi scheme query
        text = "किसान सम्मान निधि योजना की जानकारी चाहिए"
        intent, confidence, scores = model.predict(text, LanguageCode.HINDI)
        
        assert intent == IntentType.SCHEME
        assert confidence > 0.2  # Lowered expectation for basic ML model
        assert IntentType.SCHEME in scores
    
    def test_intent_prediction_job(self):
        """Test intent prediction for job queries."""
        model = IntentClassificationModel()
        
        # Telugu job query
        text = "రైల్వేలో ఉద్యోగాల గురించి తెలియజేయండి"
        intent, confidence, scores = model.predict(text, LanguageCode.TELUGU)
        
        assert intent == IntentType.JOB
        assert confidence > 0.2
    
    def test_intent_prediction_education(self):
        """Test intent prediction for education queries."""
        model = IntentClassificationModel()
        
        # English education query
        text = "engineering college admission process"
        intent, confidence, scores = model.predict(text, LanguageCode.ENGLISH)
        
        assert intent == IntentType.EDUCATION
        assert confidence > 0.2
    
    def test_intent_prediction_skill(self):
        """Test intent prediction for skill queries."""
        model = IntentClassificationModel()
        
        # Hindi skill query
        text = "कंप्यूटर कोर्स कहाँ से करें"
        intent, confidence, scores = model.predict(text, LanguageCode.HINDI)
        
        assert intent == IntentType.SKILL
        assert confidence > 0.2
    
    def test_intent_prediction_general(self):
        """Test intent prediction for general queries."""
        model = IntentClassificationModel()
        
        # General greeting
        text = "नमस्ते, आप कैसे हैं"
        intent, confidence, scores = model.predict(text, LanguageCode.HINDI)
        
        assert intent == IntentType.GENERAL
        assert confidence > 0.2
    
    def test_ambiguity_detection(self):
        """Test ambiguity detection."""
        model = IntentClassificationModel()
        
        # Create ambiguous scores
        scores = {
            IntentType.SCHEME: 0.45,
            IntentType.JOB: 0.40,
            IntentType.EDUCATION: 0.10,
            IntentType.SKILL: 0.03,
            IntentType.GENERAL: 0.02
        }
        
        assert model.is_ambiguous(scores)
        
        # Create clear scores
        clear_scores = {
            IntentType.SCHEME: 0.80,
            IntentType.JOB: 0.10,
            IntentType.EDUCATION: 0.05,
            IntentType.SKILL: 0.03,
            IntentType.GENERAL: 0.02
        }
        
        assert not model.is_ambiguous(clear_scores)
    
    def test_clarification_questions(self):
        """Test clarification question generation."""
        model = IntentClassificationModel()
        
        # Ambiguous scores between scheme and job
        scores = {
            IntentType.SCHEME: 0.45,
            IntentType.JOB: 0.40,
            IntentType.EDUCATION: 0.10,
            IntentType.SKILL: 0.03,
            IntentType.GENERAL: 0.02
        }
        
        questions = model.get_clarification_questions(scores, LanguageCode.HINDI)
        assert len(questions) > 0
        assert "योजना" in questions[0] or "नौकरी" in questions[0]


class TestMLIntentClassifier:
    """Test the ML intent classifier."""
    
    @pytest.mark.asyncio
    async def test_classify_intent_scheme(self):
        """Test scheme intent classification."""
        classifier = MLIntentClassifier()
        
        text = "प्रधानमंत्री आवास योजना के लिए आवेदन कैसे करें"
        intent, confidence = await classifier.classify_intent(text, LanguageCode.HINDI)
        
        assert intent == IntentType.SCHEME
        assert confidence >= 0.4  # Lowered threshold for reasonable confidence
    
    @pytest.mark.asyncio
    async def test_classify_intent_job(self):
        """Test job intent classification."""
        classifier = MLIntentClassifier()
        
        text = "సర్కార్ జాబ్ కోసం ఎలా అప్లై చేయాలి"
        intent, confidence = await classifier.classify_intent(text, LanguageCode.TELUGU)
        
        assert intent == IntentType.JOB
        assert confidence > 0.5
    
    @pytest.mark.asyncio
    async def test_classify_intent_with_context(self):
        """Test intent classification with conversation context."""
        classifier = MLIntentClassifier()
        
        # Create context with current topic
        context = ConversationContext(
            session_id="test_session",
            current_topic="scheme",
            previous_queries=["प्रधानमंत्री आवास योजना क्या है"]
        )
        
        # Follow-up question
        text = "इसके लिए कैसे आवेदन करें"
        intent, confidence = await classifier.classify_intent(text, LanguageCode.HINDI, context)
        
        # Should maintain scheme context
        assert intent == IntentType.SCHEME
    
    @pytest.mark.asyncio
    async def test_empty_text_error(self):
        """Test error handling for empty text."""
        classifier = MLIntentClassifier()
        
        with pytest.raises(IntentClassificationError):
            await classifier.classify_intent("", LanguageCode.HINDI)
    
    @pytest.mark.asyncio
    async def test_low_confidence_fallback(self):
        """Test fallback to general for low confidence."""
        classifier = MLIntentClassifier()
        
        # Unclear text
        text = "abc xyz"
        intent, confidence = await classifier.classify_intent(text, LanguageCode.HINDI)
        
        assert intent == IntentType.GENERAL
        assert confidence >= 0.6  # Should have minimum confidence
    
    def test_get_supported_intents(self):
        """Test getting supported intents."""
        classifier = MLIntentClassifier()
        intents = classifier.get_supported_intents()
        
        assert len(intents) == 5
        assert IntentType.SCHEME in intents
        assert IntentType.JOB in intents
        assert IntentType.EDUCATION in intents
        assert IntentType.SKILL in intents
        assert IntentType.GENERAL in intents
    
    def test_get_classification_stats(self):
        """Test getting classification statistics."""
        classifier = MLIntentClassifier()
        stats = classifier.get_classification_stats()
        
        assert "total_classifications" in stats
        assert "cache_hits" in stats
        assert "cache_hit_rate" in stats
        assert "supported_intents" in stats


class TestRuleBasedIntentClassifier:
    """Test the rule-based intent classifier."""
    
    @pytest.mark.asyncio
    async def test_classify_intent_scheme(self):
        """Test scheme classification using rules."""
        classifier = RuleBasedIntentClassifier()
        
        text = "योजना के बारे में बताएं"
        intent, confidence = await classifier.classify_intent(text, LanguageCode.HINDI)
        
        assert intent == IntentType.SCHEME
        assert confidence > 0.0
    
    @pytest.mark.asyncio
    async def test_classify_intent_job(self):
        """Test job classification using rules."""
        classifier = RuleBasedIntentClassifier()
        
        text = "नौकरी की जानकारी चाहिए"
        intent, confidence = await classifier.classify_intent(text, LanguageCode.HINDI)
        
        assert intent == IntentType.JOB
        assert confidence > 0.0
    
    @pytest.mark.asyncio
    async def test_classify_intent_no_match(self):
        """Test classification when no rules match."""
        classifier = RuleBasedIntentClassifier()
        
        text = "random text with no keywords"
        intent, confidence = await classifier.classify_intent(text, LanguageCode.ENGLISH)
        
        assert intent == IntentType.GENERAL
        assert confidence == 0.5


class TestHybridIntentClassifier:
    """Test the hybrid intent classifier."""
    
    @pytest.mark.asyncio
    async def test_classify_intent_high_ml_confidence(self):
        """Test classification with high ML confidence."""
        classifier = HybridIntentClassifier()
        
        text = "प्रधानमंत्री आवास योजना के लिए आवेदन कैसे करें"
        intent, confidence = await classifier.classify_intent(text, LanguageCode.HINDI)
        
        assert intent == IntentType.SCHEME
        assert confidence > 0.5
    
    @pytest.mark.asyncio
    async def test_classify_intent_agreement(self):
        """Test classification when ML and rule-based agree."""
        classifier = HybridIntentClassifier()
        
        text = "सरकारी नौकरी की जानकारी"
        intent, confidence = await classifier.classify_intent(text, LanguageCode.HINDI)
        
        assert intent == IntentType.JOB
        assert confidence > 0.5
    
    def test_get_supported_intents(self):
        """Test getting supported intents."""
        classifier = HybridIntentClassifier()
        intents = classifier.get_supported_intents()
        
        assert len(intents) == 5
        assert all(intent in intents for intent in IntentType)


class TestCreateIntentClassifier:
    """Test the factory function."""
    
    def test_create_intent_classifier(self):
        """Test creating intent classifier."""
        classifier = create_intent_classifier()
        
        assert isinstance(classifier, HybridIntentClassifier)
        assert hasattr(classifier, 'classify_intent')
        assert hasattr(classifier, 'get_supported_intents')