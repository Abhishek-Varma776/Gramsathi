"""Base models and common types for GramSathi AI."""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator, model_validator
import uuid


class LanguageCode(str, Enum):
    """Supported language codes."""
    TELUGU = "te"
    HINDI = "hi"
    ENGLISH = "en"


class IntentType(str, Enum):
    """Intent classification categories."""
    SCHEME = "scheme"
    JOB = "job"
    EDUCATION = "education"
    SKILL = "skill"
    GENERAL = "general"


class ConversationState(str, Enum):
    """Conversation flow states."""
    INITIAL = "initial"
    FOLLOWUP = "followup"
    CLARIFICATION = "clarification"


class JobType(str, Enum):
    """Job opportunity types."""
    GOVERNMENT = "government"
    PRIVATE = "private"
    CONTRACT = "contract"


class EducationLevel(str, Enum):
    """Education program levels."""
    PRIMARY = "primary"
    SECONDARY = "secondary"
    HIGHER = "higher"
    VOCATIONAL = "vocational"


class EligibilityCriteriaType(str, Enum):
    """Types of eligibility criteria."""
    AGE = "age"
    INCOME = "income"
    EDUCATION = "education"
    LOCATION = "location"
    CATEGORY = "category"


class BaseEntity(BaseModel):
    """Base entity with common fields."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True

    class Config:
        """Pydantic configuration."""
        use_enum_values = True
        validate_assignment = True
        arbitrary_types_allowed = True


class MultilingualText(BaseModel):
    """Text content in multiple languages."""
    te: Optional[str] = None  # Telugu
    hi: Optional[str] = None  # Hindi
    en: Optional[str] = None  # English

    @model_validator(mode='after')
    def validate_at_least_one_language(self):
        """Ensure at least one language is provided."""
        if not any([self.te, self.hi, self.en]):
            raise ValueError("At least one language must be provided")
        return self

    def get_text(self, language: LanguageCode) -> Optional[str]:
        """Get text for specified language with fallback."""
        text = getattr(self, language.value, None)
        if text:
            return text
        
        # Fallback order: Hindi -> Telugu -> English
        for fallback_lang in [LanguageCode.HINDI, LanguageCode.TELUGU, LanguageCode.ENGLISH]:
            fallback_text = getattr(self, fallback_lang.value, None)
            if fallback_text:
                return fallback_text
        
        return None


class EligibilityCriteria(BaseModel):
    """Eligibility criteria for schemes and programs."""
    type: EligibilityCriteriaType
    condition: str
    value: Union[str, int, float]
    description: Optional[MultilingualText] = None

    class Config:
        use_enum_values = True


class ContactInformation(BaseModel):
    """Contact information for schemes and programs."""
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    address: Optional[MultilingualText] = None
    office_hours: Optional[str] = None


class SalaryRange(BaseModel):
    """Salary range information."""
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    currency: str = "INR"
    period: str = "monthly"  # monthly, yearly, hourly


class FeeStructure(BaseModel):
    """Fee structure for education programs."""
    total_fee: Optional[float] = None
    currency: str = "INR"
    payment_schedule: Optional[str] = None
    fee_breakdown: Optional[Dict[str, float]] = None
    scholarships_available: bool = False


class ApplicationStep(BaseModel):
    """Application process step."""
    step_number: int
    title: MultilingualText
    description: MultilingualText
    required_documents: Optional[List[str]] = None
    estimated_time: Optional[str] = None
    online_url: Optional[str] = None


class RequiredDocument(BaseModel):
    """Required document information."""
    name: MultilingualText
    description: MultilingualText
    is_mandatory: bool = True
    format_requirements: Optional[str] = None
    sample_url: Optional[str] = None


class CertificationInfo(BaseModel):
    """Certification information for skill programs."""
    name: MultilingualText
    issuing_authority: str
    validity_period: Optional[str] = None
    recognition_level: Optional[str] = None  # state, national, international
    digital_certificate: bool = False


class ScholarshipInfo(BaseModel):
    """Scholarship information."""
    name: MultilingualText
    amount: Optional[float] = None
    eligibility: List[EligibilityCriteria] = []
    application_deadline: Optional[datetime] = None
    coverage: Optional[str] = None  # full, partial, specific components


class AdmissionStep(BaseModel):
    """Admission process step."""
    step_number: int
    title: MultilingualText
    description: MultilingualText
    deadline: Optional[datetime] = None
    fee: Optional[float] = None
    online_url: Optional[str] = None


class RegistrationStep(BaseModel):
    """Registration process step."""
    step_number: int
    title: MultilingualText
    description: MultilingualText
    required_documents: Optional[List[str]] = None
    fee: Optional[float] = None
    online_url: Optional[str] = None