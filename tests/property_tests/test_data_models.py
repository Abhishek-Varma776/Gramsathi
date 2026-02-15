"""Property-based tests for data models."""

import pytest
from hypothesis import given, strategies as st, assume, HealthCheck, settings
from pydantic import ValidationError

from gramsathi_ai.models.base import (
    LanguageCode, IntentType, MultilingualText, EligibilityCriteria,
    EligibilityCriteriaType
)
from gramsathi_ai.models.query import UserQuery, ConversationContext
from gramsathi_ai.models.knowledge import GovernmentScheme


# Hypothesis strategies for generating test data
language_codes = st.sampled_from([LanguageCode.HINDI, LanguageCode.TELUGU, LanguageCode.ENGLISH])
intent_types = st.sampled_from(list(IntentType))
non_empty_text = st.text(min_size=1, max_size=100)
session_ids = st.text(min_size=1, max_size=50)


@st.composite
def multilingual_text_strategy(draw):
    """Generate MultilingualText with at least one non-empty language."""
    languages = {}
    # Ensure at least one language is provided with non-empty content
    primary_lang = draw(language_codes)
    languages[primary_lang.value] = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    
    # Optionally add other languages (reduced probability to speed up generation)
    if draw(st.booleans()):
        for lang in LanguageCode:
            if lang != primary_lang and draw(st.booleans()):
                text = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
                languages[lang.value] = text
    
    return MultilingualText(**languages)


@st.composite
def user_query_strategy(draw):
    """Generate valid UserQuery instances."""
    has_text = draw(st.booleans())
    has_audio = draw(st.booleans())
    
    # Ensure at least one input type
    if not has_text and not has_audio:
        has_text = True
    
    query_data = {}
    if has_text:
        query_data['text_input'] = draw(non_empty_text)
    if has_audio:
        query_data['audio_data'] = draw(st.binary(min_size=1, max_size=1000))
    
    query_data['session_id'] = draw(session_ids)
    
    if draw(st.booleans()):
        query_data['language'] = draw(language_codes)
    
    return UserQuery(**query_data)


class TestMultilingualTextProperties:
    """Property-based tests for MultilingualText."""
    
    @given(multilingual_text_strategy())
    @settings(suppress_health_check=[HealthCheck.too_slow])
    def test_multilingual_text_always_has_content(self, text: MultilingualText):
        """Property: MultilingualText should always have at least one non-empty language."""
        has_content = any([
            text.hi and text.hi.strip(),
            text.te and text.te.strip(), 
            text.en and text.en.strip()
        ])
        assert has_content, "MultilingualText must have at least one non-empty language"
    
    @given(multilingual_text_strategy(), language_codes)
    def test_get_text_returns_string_or_none(self, text: MultilingualText, lang: LanguageCode):
        """Property: get_text should always return a string or None."""
        result = text.get_text(lang)
        assert result is None or isinstance(result, str)
    
    @given(multilingual_text_strategy())
    def test_get_text_fallback_consistency(self, text: MultilingualText):
        """Property: get_text should provide consistent fallback behavior."""
        # If a language is available, it should be returned
        if text.hi:
            assert text.get_text(LanguageCode.HINDI) == text.hi
        if text.te:
            assert text.get_text(LanguageCode.TELUGU) == text.te
        if text.en:
            assert text.get_text(LanguageCode.ENGLISH) == text.en
        
        # Should always return some text if any language is available
        result = text.get_text(LanguageCode.HINDI)
        assert result is not None, "Should return some text when languages are available"


class TestUserQueryProperties:
    """Property-based tests for UserQuery."""
    
    @given(user_query_strategy())
    def test_user_query_has_input(self, query: UserQuery):
        """Property: UserQuery should always have either text or audio input."""
        has_input = query.text_input is not None or query.audio_data is not None
        assert has_input, "UserQuery must have either text_input or audio_data"
    
    @given(user_query_strategy())
    def test_user_query_has_session_id(self, query: UserQuery):
        """Property: UserQuery should always have a session_id."""
        assert query.session_id is not None
        assert len(query.session_id) > 0
    
    @given(user_query_strategy())
    def test_user_query_timestamps_are_valid(self, query: UserQuery):
        """Property: UserQuery timestamps should be valid."""
        assert query.created_at is not None
        assert query.updated_at is not None
        assert query.created_at <= query.updated_at


class TestConversationContextProperties:
    """Property-based tests for ConversationContext."""
    
    @given(session_ids, st.lists(non_empty_text, min_size=0, max_size=20))
    def test_conversation_context_query_history_limit(self, session_id: str, queries: list[str]):
        """Property: ConversationContext should limit query history to maximum size."""
        context = ConversationContext(session_id=session_id)
        
        for query in queries:
            context.add_query(query)
        
        # Should never exceed the maximum history limit
        assert len(context.previous_queries) <= 5
        
        # If we added more than 5 queries, should contain the last 5
        if len(queries) > 5:
            expected_queries = queries[-5:]
            assert context.previous_queries == expected_queries
    
    @given(session_ids, st.lists(non_empty_text, min_size=1, max_size=10))
    def test_conversation_context_preserves_order(self, session_id: str, queries: list[str]):
        """Property: ConversationContext should preserve query order."""
        context = ConversationContext(session_id=session_id)
        
        for query in queries:
            context.add_query(query)
        
        # The order should be preserved (last queries first)
        expected_count = min(len(queries), 5)
        expected_queries = queries[-expected_count:]
        assert context.previous_queries == expected_queries


class TestGovernmentSchemeProperties:
    """Property-based tests for GovernmentScheme."""
    
    @given(
        multilingual_text_strategy(),
        multilingual_text_strategy(), 
        st.lists(non_empty_text, min_size=1, max_size=10)
    )
    def test_government_scheme_has_required_fields(self, name: MultilingualText, 
                                                  description: MultilingualText, 
                                                  benefits: list[str]):
        """Property: GovernmentScheme should always have required fields."""
        scheme = GovernmentScheme(
            name=name,
            description=description,
            benefits=benefits
        )
        
        assert scheme.name is not None
        assert scheme.description is not None
        assert len(scheme.benefits) > 0
        assert scheme.is_active is True  # Default value
    
    @given(multilingual_text_strategy(), multilingual_text_strategy())
    def test_government_scheme_requires_benefits(self, name: MultilingualText, 
                                               description: MultilingualText):
        """Property: GovernmentScheme should require at least one benefit."""
        with pytest.raises(ValidationError):
            GovernmentScheme(
                name=name,
                description=description,
                benefits=[]  # Empty benefits should fail
            )


# Feature-level property test
@pytest.mark.property
class TestDataModelIntegrity:
    """Feature: gramsathi-ai, Property 1: Data Model Validation Consistency"""
    
    @given(
        st.one_of(
            user_query_strategy(),
            st.builds(GovernmentScheme, 
                     name=multilingual_text_strategy(),
                     description=multilingual_text_strategy(),
                     benefits=st.lists(non_empty_text, min_size=1, max_size=5))
        )
    )
    def test_all_models_maintain_data_integrity(self, model_instance):
        """
        Property: All data models should maintain integrity after creation.
        **Validates: Requirements 9.5, 9.6** - Data integrity and consistency
        """
        # Models that inherit from BaseEntity should have valid IDs
        if hasattr(model_instance, 'id'):
            assert model_instance.id is not None
        
        # All models should be serializable to dict and back
        model_dict = model_instance.model_dump()
        assert isinstance(model_dict, dict)
        
        # Should be able to recreate from dict
        recreated = type(model_instance)(**model_dict)
        if hasattr(model_instance, 'id'):
            assert recreated.id == model_instance.id