"""Property-based tests for conversation context preservation and management."""

import pytest
import asyncio
import os
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from hypothesis.strategies import composite
from unittest.mock import Mock, patch, AsyncMock
from typing import List, Tuple
from datetime import datetime

# Set up test environment variables
os.environ['SECURITY_SECRET_KEY'] = 'test_secret_key_32_characters_long_minimum'
os.environ['APP_ENVIRONMENT'] = 'development'

from gramsathi_ai.services.conversation import ConversationManager, get_conversation_manager
from gramsathi_ai.services.cache import InMemoryCacheService
from gramsathi_ai.models.base import LanguageCode, ConversationState
from gramsathi_ai.models.query import ConversationContext, UserPreferences


# Hypothesis strategies
supported_languages = st.sampled_from([LanguageCode.TELUGU, LanguageCode.HINDI])


@composite
def telugu_query_sequence_strategy(draw):
    """Generate sequence of related Telugu queries."""
    query_sequences = [
        [
            "ప్రధానమంత్రి కిసాన్ సమ్మాన్ నిధి పథకం గురించి చెప్పండి",
            "ఈ పథకానికి ఎవరు అర్హులు?",
            "దరఖాస్తు ఎలా చేయాలి?",
            "ఏ పత్రాలు అవసరం?"
        ],
        [
            "నాకు ఉద్యోగ అవకాశాలు కావాలి",
            "ప్రభుత్వ ఉద్యోగాలు ఎక్కడ చూడాలి?",
            "దరఖాస్తు ఫీజు ఎంత?",
            "ఎంపిక ప్రక్రియ ఎలా ఉంటుంది?"
        ],
        [
            "విద్యార్థులకు స్కాలర్‌షిప్‌లు ఉన్నాయా?",
            "ఏ స్కాలర్‌షిప్‌లు అందుబాటులో ఉన్నాయి?",
            "దరఖాస్తు గడువు ఎప్పుడు?",
            "ఎంత మొత్తం లభిస్తుంది?"
        ]
    ]
    return draw(st.sampled_from(query_sequences))


@composite
def hindi_query_sequence_strategy(draw):
    """Generate sequence of related Hindi queries."""
    query_sequences = [
        [
            "प्रधानमंत्री किसान सम्मान निधि योजना के बारे में बताएं",
            "इस योजना के लिए कौन पात्र है?",
            "आवेदन कैसे करें?",
            "कौन से दस्तावेज़ आवश्यक हैं?"
        ],
        [
            "मुझे नौकरी के अवसर चाहिए",
            "सरकारी नौकरियां कहां देखें?",
            "आवेदन शुल्क कितना है?",
            "चयन प्रक्रिया क्या है?"
        ],
        [
            "छात्रों के लिए छात्रवृत्ति है?",
            "कौन सी छात्रवृत्तियां उपलब्ध हैं?",
            "आवेदन की अंतिम तिथि कब है?",
            "कितनी राशि मिलेगी?"
        ]
    ]
    return draw(st.sampled_from(query_sequences))


@composite
def query_sequence_strategy(draw):
    """Generate query sequence in either Telugu or Hindi."""
    language = draw(supported_languages)
    
    if language == LanguageCode.TELUGU:
        queries = draw(telugu_query_sequence_strategy())
    else:
        queries = draw(hindi_query_sequence_strategy())
    
    # Return 2-5 queries from the sequence
    num_queries = draw(st.integers(min_value=2, max_value=min(5, len(queries))))
    return queries[:num_queries], language


@composite
def session_id_strategy(draw):
    """Generate session ID."""
    return f"session_{draw(st.integers(min_value=1, max_value=10000))}"


@pytest.mark.property
class TestConversationContextPreservation:
    """
    Feature: gramsathi-ai, Property 12: Conversation Context Preservation
    **Validates: Requirements 12.1, 12.2, 12.4**
    
    For any multi-turn conversation, follow-up questions should maintain context from
    previous interactions, and the system should provide relevant follow-up questions
    to gather additional context.
    """
    
    @given(query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=3, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_conversation_context_preserved_across_turns(self, query_data, session_id):
        """
        Property: Conversation context should be preserved across multiple turns,
        maintaining query history and session state.
        **Validates: Requirements 12.1, 12.2**
        """
        queries, language = query_data
        assume(len(queries) >= 2)
        
        # Create conversation manager
        cache_service = InMemoryCacheService()
        conv_manager = ConversationManager(cache_service=cache_service)
        
        # Create initial session
        context = await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=language)
        )
        
        assert context.session_id == session_id
        assert len(context.previous_queries) == 0
        assert context.conversation_state == ConversationState.INITIAL
        
        # Process each query in sequence
        for i, query in enumerate(queries):
            # Update session with new query
            context = await conv_manager.update_session(
                session_id,
                query,
                response=f"Response to: {query}",
                topic="test_topic" if i == 0 else None
            )
            
            # Verify context preservation
            assert len(context.previous_queries) == i + 1
            assert context.previous_queries[-1] == query
            
            # Verify conversation state progression
            if i == 0:
                assert context.conversation_state == ConversationState.INITIAL
            else:
                assert context.conversation_state == ConversationState.FOLLOWUP
            
            # Verify topic is preserved
            if i == 0:
                assert context.current_topic == "test_topic"
            else:
                assert context.current_topic == "test_topic"  # Should be preserved
        
        # Retrieve session and verify all context is preserved
        retrieved_context = await conv_manager.get_session(session_id)
        assert retrieved_context is not None
        assert len(retrieved_context.previous_queries) == len(queries)
        assert retrieved_context.previous_queries == queries
    
    @given(query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=3, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_follow_up_questions_maintain_context(self, query_data, session_id):
        """
        Property: Follow-up questions in a conversation should have access to
        previous query context.
        **Validates: Requirement 12.2**
        """
        queries, language = query_data
        assume(len(queries) >= 2)
        
        cache_service = InMemoryCacheService()
        conv_manager = ConversationManager(cache_service=cache_service)
        
        # Create session
        await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=language)
        )
        
        # Add first query
        context = await conv_manager.update_session(
            session_id,
            queries[0],
            response="Initial response"
        )
        
        # Add follow-up queries
        for follow_up_query in queries[1:]:
            context = await conv_manager.update_session(
                session_id,
                follow_up_query,
                response=f"Follow-up response to: {follow_up_query}"
            )
            
            # Verify follow-up has access to previous queries
            assert len(context.previous_queries) >= 2
            assert queries[0] in context.previous_queries
            assert follow_up_query in context.previous_queries
            
            # Verify conversation state indicates follow-up
            assert context.conversation_state == ConversationState.FOLLOWUP
    
    @given(query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=3, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_conversation_topic_tracking(self, query_data, session_id):
        """
        Property: Conversation should track and maintain the current topic
        across related queries.
        **Validates: Requirement 12.4**
        """
        queries, language = query_data
        assume(len(queries) >= 2)
        
        cache_service = InMemoryCacheService()
        conv_manager = ConversationManager(cache_service=cache_service)
        
        # Create session
        await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=language)
        )
        
        # Set initial topic
        topic = "government_schemes"
        context = await conv_manager.update_session(
            session_id,
            queries[0],
            response="Response",
            topic=topic
        )
        
        assert context.current_topic == topic
        
        # Continue conversation without changing topic
        for query in queries[1:]:
            context = await conv_manager.update_session(
                session_id,
                query,
                response="Response"
            )
            
            # Topic should be preserved
            assert context.current_topic == topic
        
        # Change topic
        new_topic = "job_opportunities"
        context = await conv_manager.update_session(
            session_id,
            "New topic query",
            response="Response",
            topic=new_topic
        )
        
        # Verify topic changed
        assert context.current_topic == new_topic
    
    @given(query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_conversation_history_limits(self, query_data, session_id):
        """
        Property: Conversation history should be limited to prevent unbounded growth,
        keeping only recent queries.
        **Validates: Requirement 12.2**
        """
        queries, language = query_data
        
        cache_service = InMemoryCacheService()
        max_history = 5
        conv_manager = ConversationManager(
            cache_service=cache_service,
            max_history_length=max_history
        )
        
        # Create session
        await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=language)
        )
        
        # Add more queries than max history
        all_queries = queries + [f"Extra query {i}" for i in range(10)]
        
        for query in all_queries:
            context = await conv_manager.update_session(
                session_id,
                query,
                response="Response"
            )
        
        # Verify history is limited
        assert len(context.previous_queries) <= max_history
        
        # Verify most recent queries are kept
        expected_recent = all_queries[-max_history:]
        assert context.previous_queries == expected_recent
    
    @given(query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_session_isolation(self, query_data, session_id):
        """
        Property: Different conversation sessions should maintain isolated contexts
        without interference.
        **Validates: Requirement 12.1**
        """
        queries, language = query_data
        assume(len(queries) >= 2)
        
        cache_service = InMemoryCacheService()
        conv_manager = ConversationManager(cache_service=cache_service)
        
        # Create two separate sessions
        session_id_1 = f"{session_id}_1"
        session_id_2 = f"{session_id}_2"
        
        await conv_manager.create_session(session_id_1, UserPreferences(preferred_language=language))
        await conv_manager.create_session(session_id_2, UserPreferences(preferred_language=language))
        
        # Add different queries to each session
        context_1 = await conv_manager.update_session(
            session_id_1,
            queries[0],
            response="Response 1"
        )
        
        context_2 = await conv_manager.update_session(
            session_id_2,
            queries[1] if len(queries) > 1 else "Different query",
            response="Response 2"
        )
        
        # Verify sessions are isolated
        assert context_1.session_id != context_2.session_id
        assert context_1.previous_queries != context_2.previous_queries
        assert context_1.previous_queries[0] == queries[0]
        assert context_2.previous_queries[0] != queries[0]
    
    @given(query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_conversation_state_transitions(self, query_data, session_id):
        """
        Property: Conversation state should transition correctly from INITIAL
        to FOLLOWUP as conversation progresses.
        **Validates: Requirement 12.2**
        """
        queries, language = query_data
        assume(len(queries) >= 2)
        
        cache_service = InMemoryCacheService()
        conv_manager = ConversationManager(cache_service=cache_service)
        
        # Create session
        await conv_manager.create_session(
            session_id,
            UserPreferences(preferred_language=language)
        )
        
        # First query should be INITIAL state
        context = await conv_manager.update_session(
            session_id,
            queries[0],
            response="Response"
        )
        
        assert context.conversation_state == ConversationState.INITIAL
        
        # Subsequent queries should be FOLLOWUP state
        for query in queries[1:]:
            context = await conv_manager.update_session(
                session_id,
                query,
                response="Response"
            )
            
            assert context.conversation_state == ConversationState.FOLLOWUP
    
    @given(query_sequence_strategy(), session_id_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_user_preferences_preserved(self, query_data, session_id):
        """
        Property: User preferences (like language) should be preserved
        throughout the conversation.
        **Validates: Requirement 12.1**
        """
        queries, language = query_data
        
        cache_service = InMemoryCacheService()
        conv_manager = ConversationManager(cache_service=cache_service)
        
        # Create session with user preferences
        user_prefs = UserPreferences(
            preferred_language=language,
            location="Test Location",
            interests=["schemes", "jobs"]
        )
        
        context = await conv_manager.create_session(session_id, user_prefs)
        
        # Verify initial preferences
        assert context.user_preferences.preferred_language == language
        assert context.user_preferences.location == "Test Location"
        assert "schemes" in context.user_preferences.interests
        
        # Add queries
        for query in queries:
            context = await conv_manager.update_session(
                session_id,
                query,
                response="Response"
            )
        
        # Verify preferences are still preserved
        assert context.user_preferences.preferred_language == language
        assert context.user_preferences.location == "Test Location"
        assert "schemes" in context.user_preferences.interests


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
