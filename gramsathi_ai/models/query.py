"""Query and response models for user interactions."""

from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, field_validator, model_validator
import uuid

from .base import LanguageCode, IntentType, ConversationState, BaseEntity


class UserMetadata(BaseModel):
    """User request metadata."""
    user_agent: Optional[str] = None
    ip_address: Optional[str] = None
    device_type: Optional[str] = None
    session_id: Optional[str] = None


class UserQuery(BaseEntity):
    """User query with audio or text input."""
    audio_data: Optional[bytes] = None
    text_input: Optional[str] = None
    language: Optional[LanguageCode] = None
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    metadata: UserMetadata = Field(default_factory=UserMetadata)

    @model_validator(mode='after')
    def validate_input_provided(self):
        """Ensure either audio or text input is provided."""
        if not self.audio_data and not self.text_input:
            raise ValueError("Either audio_data or text_input must be provided")
        return self

    class Config:
        arbitrary_types_allowed = True


class Entity(BaseModel):
    """Named entity extracted from user query."""
    type: str
    value: str
    confidence: float = Field(ge=0.0, le=1.0)
    start_index: int = Field(ge=0)
    end_index: int = Field(ge=0)

    @field_validator('end_index')
    @classmethod
    def validate_end_after_start(cls, v, info):
        """Ensure end_index is after start_index."""
        if 'start_index' in info.data and v <= info.data['start_index']:
            raise ValueError("end_index must be greater than start_index")
        return v


class UserPreferences(BaseModel):
    """User preferences for personalization."""
    preferred_language: Optional[LanguageCode] = None
    location: Optional[str] = None
    age_group: Optional[str] = None
    education_level: Optional[str] = None
    interests: List[str] = []
    accessibility_needs: List[str] = []


class ConversationContext(BaseModel):
    """Context for multi-turn conversations."""
    session_id: str
    previous_queries: List[str] = []
    current_topic: Optional[str] = None
    user_preferences: UserPreferences = Field(default_factory=UserPreferences)
    conversation_state: ConversationState = ConversationState.INITIAL
    context_data: Dict[str, Any] = {}

    def add_query(self, query: str, max_history: int = 5):
        """Add query to conversation history."""
        self.previous_queries.append(query)
        if len(self.previous_queries) > max_history:
            self.previous_queries = self.previous_queries[-max_history:]


class ProcessedQuery(BaseEntity):
    """Query after processing through speech-to-text and NLP."""
    original_query_id: str
    transcribed_text: str
    detected_language: LanguageCode
    language_confidence: float = Field(ge=0.0, le=1.0)
    intent: IntentType
    intent_confidence: float = Field(ge=0.0, le=1.0)
    entities: List[Entity] = []
    context: ConversationContext


class KnowledgeSource(BaseModel):
    """Source of knowledge used in response generation."""
    type: IntentType
    id: str
    title: str
    relevance_score: float = Field(ge=0.0, le=1.0)
    last_verified: datetime
    url: Optional[str] = None


class AIResponse(BaseEntity):
    """AI-generated response to user query."""
    query_id: str
    response_text: str
    language: LanguageCode
    audio_url: Optional[str] = None
    audio_duration: Optional[float] = None  # in seconds
    follow_up_questions: List[str] = []
    sources: List[KnowledgeSource] = []
    confidence: float = Field(ge=0.0, le=1.0)
    processing_time: Optional[float] = None  # in seconds
    
    def has_audio(self) -> bool:
        """Check if response has audio component."""
        return self.audio_url is not None


class ErrorResponse(BaseModel):
    """Error response for failed requests."""
    error_code: str
    error_message: str
    user_message: Dict[LanguageCode, str]  # User-friendly messages in different languages
    suggested_actions: List[str] = []
    retry_after: Optional[int] = None  # seconds
    support_contact: Optional[str] = None


class QueryAnalytics(BaseModel):
    """Analytics data for query processing."""
    query_id: str
    processing_stages: Dict[str, float] = {}  # stage_name -> duration_seconds
    total_processing_time: float
    success: bool
    error_details: Optional[str] = None
    user_satisfaction: Optional[int] = Field(None, ge=1, le=5)  # 1-5 rating