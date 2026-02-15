"""Data models and Pydantic schemas for GramSathi AI."""

from .base import (
    LanguageCode,
    IntentType,
    ConversationState,
    JobType,
    EducationLevel,
    EligibilityCriteriaType,
    BaseEntity,
    MultilingualText,
    EligibilityCriteria,
    ContactInformation,
    SalaryRange,
    FeeStructure,
    ApplicationStep,
    RequiredDocument,
    CertificationInfo,
    ScholarshipInfo,
    AdmissionStep,
    RegistrationStep
)

from .knowledge import (
    GovernmentScheme,
    JobOpportunity,
    EducationProgram,
    SkillProgram,
    KnowledgeBaseStats
)

from .query import (
    UserQuery,
    ProcessedQuery,
    ConversationContext,
    AIResponse,
    Entity,
    UserPreferences,
    KnowledgeSource,
    ErrorResponse,
    QueryAnalytics
)

__all__ = [
    # Base types
    'LanguageCode',
    'IntentType',
    'ConversationState',
    'JobType',
    'EducationLevel',
    'EligibilityCriteriaType',
    'BaseEntity',
    'MultilingualText',
    'EligibilityCriteria',
    'ContactInformation',
    'SalaryRange',
    'FeeStructure',
    'ApplicationStep',
    'RequiredDocument',
    'CertificationInfo',
    'ScholarshipInfo',
    'AdmissionStep',
    'RegistrationStep',
    # Knowledge base models
    'GovernmentScheme',
    'JobOpportunity',
    'EducationProgram',
    'SkillProgram',
    'KnowledgeBaseStats',
    # Query models
    'UserQuery',
    'ProcessedQuery',
    'ConversationContext',
    'AIResponse',
    'Entity',
    'UserPreferences',
    'KnowledgeSource',
    'ErrorResponse',
    'QueryAnalytics'
]