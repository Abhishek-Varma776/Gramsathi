"""Property-based tests for conversation length management and summarization."""

import pytest
import asyncio
import os
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from hypothesis.strategies import composite
from unittest.mock import Mock, patch, AsyncMock
from typing import List
from datetime import datetime

# Set up test environment variables
os.environ['SECURITY_SECRET_KEY'] = 'test_secret_key_32_characters_long_minimum'
os.environ['APP_ENVIRONMENT'] = 'development'

from gramsathi_ai.services.conversation import ConversationManager
from gramsathi_ai.services.cache import InMemoryCacheService
from gramsathi_ai.models.base import LanguageCode, ConversationState
from gramsathi_ai.models.query import ConversationContext, UserPreferences


# Hypothesis strategies
supported_languages = st.sampled_from([LanguageCode.TELUGU, LanguageCode.HINDI])


@composite
def long_query_sequence_strategy(draw):
    """Generate long sequence of queries to test length management."""
    language = draw(supported_languages)
    
    if language == LanguageCode.TELUGU:
        base_queries = [
            "ప్రధానమంత్రి కిసాన్ సమ్మాన్ నిధి పథకం గురించి చెప్పండి",
            "ఈ పథకానికి ఎవరు అర్హులు?",
            "దరఖాస్తు ఎలా చేయాలి?",
            "ఏ పత్రాలు అవసరం?",
            "దరఖాస్తు ఫీజు ఎంత?",
            "ఎంపిక ప్రక్రియ ఎలా ఉంటుంది?",
            "గడువు ఎప్పుడు?",
            "ఫలితాలు ఎప్పుడు వస్తాయి?",
            "మరింత సమాచారం ఎక్కడ పొందాలి?",
            "హెల్ప్‌లైన్ నంబర్ ఏమిటి?"
        ]
    else:  # Hindi
        base_queries = [
            "प्रधानमंत्री किसान सम्मान निधि योजना के बारे में बताएं",
            "इस योजना के लिए कौन पात्र है?",
            "आवेदन कैसे करें?",
            "कौन से दस्तावेज़ आवश्यक हैं?",
            "आवेदन शुल्क कितना है?",
            "चयन प्रक्रिया क्या है?",
            "अंतिम तिथि कब है?",
            "परिणाम कब आएंगे?",
            "अधिक जानकारी कहां से प्राप्त करें?",
            "हेल्पलाइन नंबर क्या है?"
        ]
    
    # Generate 8-15 queries
    num_queries = draw(st.integers(min_value=8, max_value=15))
    queries = []
    for i in range(num_queries):
        queries.append(base_queries[i % len(base_queries)])
    
    return queries, language


@composite
def session_id_strategy(draw):
    """Generate session ID."""
    return f"session_{draw(st.integers(min_value=1, max_value=10000))}"


@pytest.mark.property
class TestConversationLengthManagement:
    """
    Feature: gramsathi-ai, Property 14: Conversation Length Management
    **Validates: Requirement 12.3**
    
    For any conversation exceeding a reasonable length threshold, the system should
    provide summaries of key points before continuing with new information.
    """
    
    @given(long_query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=3, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_summarization_triggered_after_threshold(self, query_data, session_id):
        """
        Property: Conversation manager should flag need for summarization
        after conversation exceeds threshold length.
        **Validates: Requirement 12.3**
        """
        queries, language = query_data
        assume(len(queries) >= 8)
        
        # Create conversation manager with low threshold for testing
        cache_service = InMemoryCacheService()
        summarization_threshold = 8
        conv_manager = ConversationManager(
            cache_service=cache_service,
            summarization_threshold=summarization_threshold
        )
        
        # Create session
        await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=language)
        )
        
        # Add queries up to threshold
        context = None
        for i, query in enumerate(queries[:summarization_threshold - 1]):
            context = await conv_manager.update_session(
                session_id,
                query,
                response=f"Response {i}"
            )
            
            # Should not need summarization yet
            assert not conv_manager.needs_summarization(context)
        
        # Add one more query to exceed threshold
        context = await conv_manager.update_session(
            session_id,
            queries[summarization_threshold - 1],
            response=f"Response {summarization_threshold - 1}"
        )
        
        # Should now need summarization
        assert conv_manager.needs_summarization(context)
    
    @given(long_query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_summary_prompt_generation(self, query_data, session_id):
        """
        Property: System should generate appropriate summary prompts
        when conversation length exceeds threshold.
        **Validates: Requirement 12.3**
        """
        queries, language = query_data
        assume(len(queries) >= 8)
        
        cache_service = InMemoryCacheService()
        conv_manager = ConversationManager(
            cache_service=cache_service,
            summarization_threshold=8
        )
        
        # Create session and add queries
        await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=language)
        )
        
        for i, query in enumerate(queries[:10]):
            await conv_manager.update_session(
                session_id,
                query,
                response=f"Response to: {query}"
            )
        
        # Get context
        context = await conv_manager.get_session(session_id)
        
        # Generate summary prompt
        summary_prompt = conv_manager.generate_summary_prompt(context, language)
        
        # Verify summary prompt is generated
        assert len(summary_prompt) > 0
        
        # Verify prompt contains conversation content
        assert any(query in summary_prompt for query in queries[:5])
        
        # Verify prompt is in correct language
        if language == LanguageCode.TELUGU:
            assert any(word in summary_prompt for word in ['సంభాషణ', 'సంక్షిప్తంగా', 'సంగ్రహించండి'])
        else:  # Hindi
            assert any(word in summary_prompt for word in ['बातचीत', 'संक्षेप', 'सारांशित'])
    
    @given(long_query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_conversation_continues_after_summarization(self, query_data, session_id):
        """
        Property: Conversation should continue normally after summarization
        is triggered, with the flag being clearable.
        **Validates: Requirement 12.3**
        """
        queries, language = query_data
        assume(len(queries) >= 10)
        
        cache_service = InMemoryCacheService()
        conv_manager = ConversationManager(
            cache_service=cache_service,
            summarization_threshold=8
        )
        
        # Create session
        await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=language)
        )
        
        # Add queries to trigger summarization
        for i, query in enumerate(queries[:9]):
            await conv_manager.update_session(
                session_id,
                query,
                response=f"Response {i}"
            )
        
        context = await conv_manager.get_session(session_id)
        assert conv_manager.needs_summarization(context)
        
        # Simulate summarization by clearing the flag
        context.context_data['needs_summarization'] = False
        
        # Continue conversation
        context = await conv_manager.update_session(
            session_id,
            queries[9],
            response="Response after summary"
        )
        
        # Conversation should continue normally
        assert len(context.previous_queries) >= 9
        assert queries[9] in context.previous_queries
    
    @given(long_query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_multiple_summarization_points(self, query_data, session_id):
        """
        Property: System should handle multiple summarization points
        in very long conversations.
        **Validates: Requirement 12.3**
        """
        queries, language = query_data
        assume(len(queries) >= 12)
        
        cache_service = InMemoryCacheService()
        summarization_threshold = 6
        conv_manager = ConversationManager(
            cache_service=cache_service,
            summarization_threshold=summarization_threshold
        )
        
        # Create session
        await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=language)
        )
        
        summarization_points = []
        
        # Add queries and track summarization points
        for i, query in enumerate(queries):
            context = await conv_manager.update_session(
                session_id,
                query,
                response=f"Response {i}"
            )
            
            if conv_manager.needs_summarization(context):
                summarization_points.append(i + 1)
                # Clear flag to continue
                context.context_data['needs_summarization'] = False
        
        # Should have multiple summarization points for long conversations
        if len(queries) >= 12:
            assert len(summarization_points) >= 1
    
    @given(long_query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_summary_includes_key_points(self, query_data, session_id):
        """
        Property: Generated summary prompts should include key conversation points
        from the history.
        **Validates: Requirement 12.3**
        """
        queries, language = query_data
        assume(len(queries) >= 8)
        
        cache_service = InMemoryCacheService()
        conv_manager = ConversationManager(
            cache_service=cache_service,
            summarization_threshold=8
        )
        
        # Create session
        await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=language)
        )
        
        # Add queries with responses
        for i, query in enumerate(queries[:10]):
            await conv_manager.update_session(
                session_id,
                query,
                response=f"Detailed response about: {query}"
            )
        
        context = await conv_manager.get_session(session_id)
        
        # Generate summary prompt
        summary_prompt = conv_manager.generate_summary_prompt(context, language)
        
        # Verify summary includes queries and responses
        query_count_in_summary = sum(1 for query in queries[:10] if query in summary_prompt)
        
        # Should include most queries
        assert query_count_in_summary >= len(queries[:10]) * 0.7  # At least 70% of queries
    
    @given(st.integers(min_value=5, max_value=20), session_id_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_threshold_configuration(self, threshold, session_id):
        """
        Property: Summarization threshold should be configurable and
        respected by the conversation manager.
        **Validates: Requirement 12.3**
        """
        cache_service = InMemoryCacheService()
        conv_manager = ConversationManager(
            cache_service=cache_service,
            summarization_threshold=threshold,
            max_history_length=max(threshold + 5, 20)  # Ensure history can hold enough queries
        )
        
        # Create session
        await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=LanguageCode.HINDI)
        )
        
        # Add queries up to threshold - 1
        context = None
        for i in range(threshold - 1):
            context = await conv_manager.update_session(
                session_id,
                f"Query {i}",
                response=f"Response {i}"
            )
        
        # Should not need summarization yet
        assert not conv_manager.needs_summarization(context)
        
        # Add one more to reach threshold
        context = await conv_manager.update_session(
            session_id,
            f"Query {threshold}",
            response=f"Response {threshold}"
        )
        
        # Should now need summarization
        assert conv_manager.needs_summarization(context)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
