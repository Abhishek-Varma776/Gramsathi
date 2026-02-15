"""Conversation context management for multi-turn interactions."""

import logging
from typing import Dict, Optional, List, Any
from datetime import datetime, timedelta
from collections import defaultdict

from gramsathi_ai.models.query import ConversationContext, UserPreferences
from gramsathi_ai.models.base import LanguageCode, ConversationState
from gramsathi_ai.services.cache import create_cache_service, CacheService

logger = logging.getLogger(__name__)


class ConversationManager:
    """
    Manages conversation context for multi-turn interactions.
    
    Features:
    - Session management with automatic expiration
    - Context preservation across queries
    - Conversation length monitoring and summarization
    - Follow-up question generation
    """
    
    def __init__(
        self,
        cache_service: Optional[CacheService] = None,
        session_ttl: int = 1800,  # 30 minutes
        max_history_length: int = 10,
        summarization_threshold: int = 8
    ):
        """
        Initialize conversation manager.
        
        Args:
            cache_service: Cache service for storing session data
            session_ttl: Session time-to-live in seconds
            max_history_length: Maximum number of queries to keep in history
            summarization_threshold: Number of turns before summarization
        """
        self.cache = cache_service or create_cache_service()
        self.session_ttl = session_ttl
        self.max_history_length = max_history_length
        self.summarization_threshold = summarization_threshold
        
        # In-memory fallback for sessions
        self._sessions: Dict[str, ConversationContext] = {}
        self._session_timestamps: Dict[str, datetime] = {}
        
        logger.info("Conversation manager initialized")
    
    def _get_cache_key(self, session_id: str) -> str:
        """Generate cache key for session."""
        return f"conversation:session:{session_id}"
    
    async def create_session(
        self,
        session_id: str,
        user_preferences: Optional[UserPreferences] = None
    ) -> ConversationContext:
        """
        Create a new conversation session.
        
        Args:
            session_id: Unique session identifier
            user_preferences: Optional user preferences
        
        Returns:
            New conversation context
        """
        context = ConversationContext(
            session_id=session_id,
            previous_queries=[],
            current_topic=None,
            user_preferences=user_preferences or UserPreferences(),
            conversation_state=ConversationState.INITIAL,
            context_data={}
        )
        
        # Store in cache
        try:
            cache_key = self._get_cache_key(session_id)
            await self.cache.set(
                cache_key,
                context.model_dump(mode='json'),
                ttl=self.session_ttl
            )
        except Exception as e:
            logger.warning(f"Failed to cache session {session_id}: {e}")
        
        # Store in memory as fallback
        self._sessions[session_id] = context
        self._session_timestamps[session_id] = datetime.utcnow()
        
        logger.info(f"Created conversation session: {session_id}")
        return context
    
    async def get_session(self, session_id: str) -> Optional[ConversationContext]:
        """
        Retrieve conversation session.
        
        Args:
            session_id: Session identifier
        
        Returns:
            Conversation context if found, None otherwise
        """
        # Try cache first
        try:
            cache_key = self._get_cache_key(session_id)
            cached_data = await self.cache.get(cache_key)
            if cached_data:
                logger.debug(f"Cache hit for session: {session_id}")
                return ConversationContext(**cached_data)
        except Exception as e:
            logger.warning(f"Failed to retrieve session from cache: {e}")
        
        # Fallback to in-memory storage
        if session_id in self._sessions:
            # Check if session has expired
            timestamp = self._session_timestamps.get(session_id)
            if timestamp and (datetime.utcnow() - timestamp).total_seconds() < self.session_ttl:
                logger.debug(f"Memory hit for session: {session_id}")
                return self._sessions[session_id]
            else:
                # Session expired, clean up
                del self._sessions[session_id]
                del self._session_timestamps[session_id]
        
        logger.debug(f"Session not found: {session_id}")
        return None
    
    async def update_session(
        self,
        session_id: str,
        query: str,
        response: Optional[str] = None,
        topic: Optional[str] = None
    ) -> ConversationContext:
        """
        Update conversation session with new query and response.
        
        Args:
            session_id: Session identifier
            query: User query text
            response: AI response text (optional)
            topic: Current conversation topic (optional)
        
        Returns:
            Updated conversation context
        """
        # Get existing session or create new one
        context = await self.get_session(session_id)
        if context is None:
            context = await self.create_session(session_id)
        
        # Add query to history
        context.add_query(query, max_history=self.max_history_length)
        
        # Update topic if provided
        if topic:
            context.current_topic = topic
        
        # Update conversation state
        if len(context.previous_queries) == 1:
            context.conversation_state = ConversationState.INITIAL
        else:
            context.conversation_state = ConversationState.FOLLOWUP
        
        # Store response in context data if provided
        if response:
            if 'responses' not in context.context_data:
                context.context_data['responses'] = []
            context.context_data['responses'].append(response)
            # Keep only recent responses
            if len(context.context_data['responses']) > self.max_history_length:
                context.context_data['responses'] = context.context_data['responses'][-self.max_history_length:]
        
        # Check if summarization is needed
        if len(context.previous_queries) >= self.summarization_threshold:
            context.context_data['needs_summarization'] = True
        
        # Update in cache
        try:
            cache_key = self._get_cache_key(session_id)
            await self.cache.set(
                cache_key,
                context.model_dump(mode='json'),
                ttl=self.session_ttl
            )
        except Exception as e:
            logger.warning(f"Failed to update session in cache: {e}")
        
        # Update in memory
        self._sessions[session_id] = context
        self._session_timestamps[session_id] = datetime.utcnow()
        
        logger.debug(f"Updated session: {session_id}")
        return context
    
    async def delete_session(self, session_id: str) -> bool:
        """
        Delete conversation session.
        
        Args:
            session_id: Session identifier
        
        Returns:
            True if session was deleted, False otherwise
        """
        deleted = False
        
        # Delete from cache
        try:
            cache_key = self._get_cache_key(session_id)
            await self.cache.delete(cache_key)
            deleted = True
        except Exception as e:
            logger.warning(f"Failed to delete session from cache: {e}")
        
        # Delete from memory
        if session_id in self._sessions:
            del self._sessions[session_id]
            del self._session_timestamps[session_id]
            deleted = True
        
        if deleted:
            logger.info(f"Deleted session: {session_id}")
        
        return deleted
    
    def needs_summarization(self, context: ConversationContext) -> bool:
        """
        Check if conversation needs summarization.
        
        Args:
            context: Conversation context
        
        Returns:
            True if summarization is needed
        """
        return (
            len(context.previous_queries) >= self.summarization_threshold or
            context.context_data.get('needs_summarization', False)
        )
    
    def generate_summary_prompt(self, context: ConversationContext, language: LanguageCode) -> str:
        """
        Generate prompt for conversation summarization.
        
        Args:
            context: Conversation context
            language: Language for summary
        
        Returns:
            Summary prompt text
        """
        queries = context.previous_queries
        responses = context.context_data.get('responses', [])
        
        conversation_text = []
        for i, query in enumerate(queries):
            conversation_text.append(f"User: {query}")
            if i < len(responses):
                conversation_text.append(f"Assistant: {responses[i]}")
        
        conversation_str = "\n".join(conversation_text)
        
        if language == LanguageCode.TELUGU:
            prompt = f"""ఈ సంభాషణను సంక్షిప్తంగా చెప్పండి:

{conversation_str}

ముఖ్య అంశాలు మరియు చర్చించిన అంశాలను 2-3 వాక్యాలలో సంగ్రహించండి."""
        else:  # Hindi
            prompt = f"""इस बातचीत को संक्षेप में बताएं:

{conversation_str}

मुख्य बिंदुओं और चर्चा किए गए विषयों को 2-3 वाक्यों में सारांशित करें।"""
        
        return prompt
    
    def should_ask_clarification(self, context: ConversationContext) -> bool:
        """
        Determine if clarification should be requested.
        
        Args:
            context: Conversation context
        
        Returns:
            True if clarification is recommended
        """
        # Ask for clarification if:
        # 1. User has asked multiple similar queries
        # 2. Conversation state is already in clarification mode
        # 3. No clear topic has been established after 2+ queries
        
        if context.conversation_state == ConversationState.CLARIFICATION:
            return False  # Already in clarification mode
        
        if len(context.previous_queries) >= 2 and not context.current_topic:
            return True
        
        # Check for repeated similar queries (simple heuristic)
        if len(context.previous_queries) >= 3:
            recent_queries = context.previous_queries[-3:]
            # If queries are very similar, might need clarification
            unique_words = set()
            for query in recent_queries:
                unique_words.update(query.lower().split())
            
            # If very few unique words across queries, might be confusion
            if len(unique_words) < 10:
                return True
        
        return False
    
    async def cleanup_expired_sessions(self) -> int:
        """
        Clean up expired sessions from memory.
        
        Returns:
            Number of sessions cleaned up
        """
        now = datetime.utcnow()
        expired_sessions = []
        
        for session_id, timestamp in self._session_timestamps.items():
            if (now - timestamp).total_seconds() >= self.session_ttl:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self._sessions[session_id]
            del self._session_timestamps[session_id]
        
        if expired_sessions:
            logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
        
        return len(expired_sessions)
    
    def get_session_stats(self) -> Dict[str, Any]:
        """
        Get statistics about active sessions.
        
        Returns:
            Dictionary with session statistics
        """
        total_sessions = len(self._sessions)
        total_queries = sum(len(ctx.previous_queries) for ctx in self._sessions.values())
        
        avg_queries = total_queries / total_sessions if total_sessions > 0 else 0
        
        # Count sessions by state
        state_counts = defaultdict(int)
        for ctx in self._sessions.values():
            state_counts[ctx.conversation_state] += 1
        
        return {
            "total_sessions": total_sessions,
            "total_queries": total_queries,
            "average_queries_per_session": avg_queries,
            "sessions_by_state": dict(state_counts)
        }


# Singleton instance
_conversation_manager: Optional[ConversationManager] = None


def get_conversation_manager() -> ConversationManager:
    """Get or create conversation manager singleton."""
    global _conversation_manager
    if _conversation_manager is None:
        _conversation_manager = ConversationManager()
    return _conversation_manager
