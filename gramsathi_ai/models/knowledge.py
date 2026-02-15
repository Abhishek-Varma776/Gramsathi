"""Knowledge base models for schemes, jobs, education, and skills."""

from datetime import datetime
from typing import List, Optional
from pydantic import Field, field_validator

from .base import (
    BaseEntity, MultilingualText, EligibilityCriteria, ContactInformation,
    SalaryRange, FeeStructure, ApplicationStep, RequiredDocument,
    CertificationInfo, ScholarshipInfo, AdmissionStep, RegistrationStep,
    JobType, EducationLevel
)


class GovernmentScheme(BaseEntity):
    """Government scheme information."""
    name: MultilingualText
    description: MultilingualText
    ministry: Optional[str] = None
    scheme_type: Optional[str] = None  # central, state, district
    eligibility: List[EligibilityCriteria] = []
    benefits: List[str] = []
    application_process: List[ApplicationStep] = []
    required_documents: List[RequiredDocument] = []
    contact_info: Optional[ContactInformation] = None
    budget_allocation: Optional[float] = None
    beneficiaries_target: Optional[int] = None
    launch_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    website_url: Optional[str] = None
    helpline_number: Optional[str] = None
    
    # Search and categorization
    keywords: List[str] = []
    target_demographics: List[str] = []
    geographical_coverage: List[str] = []  # states, districts, or "national"
    
    @field_validator('benefits')
    @classmethod
    def validate_benefits_not_empty(cls, v):
        """Ensure at least one benefit is provided."""
        if not v:
            raise ValueError("At least one benefit must be provided")
        return v


class JobOpportunity(BaseEntity):
    """Job opportunity information."""
    title: MultilingualText
    organization: str
    department: Optional[str] = None
    location: str
    job_type: JobType
    employment_type: Optional[str] = None  # full-time, part-time, contract
    experience_required: Optional[str] = None
    qualifications: List[str] = []
    skills_required: List[str] = []
    job_description: Optional[MultilingualText] = None
    responsibilities: List[str] = []
    salary_range: Optional[SalaryRange] = None
    application_deadline: Optional[datetime] = None
    application_url: Optional[str] = None
    contact_info: Optional[ContactInformation] = None
    
    # Additional details
    vacancy_count: Optional[int] = None
    reservation_details: Optional[str] = None  # SC/ST/OBC reservations
    age_limit: Optional[str] = None
    selection_process: List[str] = []  # written test, interview, etc.
    
    @field_validator('qualifications')
    @classmethod
    def validate_qualifications_not_empty(cls, v):
        """Ensure at least one qualification is provided."""
        if not v:
            raise ValueError("At least one qualification must be provided")
        return v

    @property
    def is_government_job(self) -> bool:
        """Check if this is a government job."""
        return self.job_type == JobType.GOVERNMENT


class EducationProgram(BaseEntity):
    """Education program information."""
    name: MultilingualText
    institution: str
    institution_type: Optional[str] = None  # government, private, autonomous
    level: EducationLevel
    program_type: Optional[str] = None  # degree, diploma, certificate
    duration: str
    mode_of_study: Optional[str] = None  # full-time, part-time, distance
    description: Optional[MultilingualText] = None
    curriculum_highlights: List[str] = []
    eligibility: List[EligibilityCriteria] = []
    fees: Optional[FeeStructure] = None
    scholarships: List[ScholarshipInfo] = []
    admission_process: List[AdmissionStep] = []
    required_documents: List[RequiredDocument] = []
    contact_info: Optional[ContactInformation] = None
    
    # Additional details
    seats_available: Optional[int] = None
    accreditation: Optional[str] = None
    placement_statistics: Optional[str] = None
    career_prospects: List[str] = []
    
    @field_validator('duration')
    @classmethod
    def validate_duration_format(cls, v):
        """Validate duration format."""
        if not v.strip():
            raise ValueError("Duration cannot be empty")
        return v.strip()


class SkillProgram(BaseEntity):
    """Skill development program information."""
    name: MultilingualText
    provider: str
    provider_type: Optional[str] = None  # government, private, ngo
    category: str  # IT, healthcare, manufacturing, etc.
    skill_level: Optional[str] = None  # beginner, intermediate, advanced
    duration: str
    mode_of_training: Optional[str] = None  # classroom, online, hybrid
    description: Optional[MultilingualText] = None
    learning_outcomes: List[str] = []
    certification: Optional[CertificationInfo] = None
    eligibility: List[EligibilityCriteria] = []
    fees: Optional[FeeStructure] = None
    registration_process: List[RegistrationStep] = []
    required_documents: List[RequiredDocument] = []
    contact_info: Optional[ContactInformation] = None
    
    # Career and placement
    job_prospects: List[str] = []
    average_salary_post_training: Optional[SalaryRange] = None
    placement_assistance: bool = False
    industry_partnerships: List[str] = []
    
    # Training details
    batch_size: Optional[int] = None
    training_schedule: Optional[str] = None
    practical_training_hours: Optional[int] = None
    theory_training_hours: Optional[int] = None
    
    @field_validator('category')
    @classmethod
    def validate_category_not_empty(cls, v):
        """Ensure category is provided."""
        if not v.strip():
            raise ValueError("Category cannot be empty")
        return v.strip()


class KnowledgeBaseStats(BaseEntity):
    """Statistics about the knowledge base."""
    total_schemes: int = 0
    total_jobs: int = 0
    total_education_programs: int = 0
    total_skill_programs: int = 0
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    data_sources: List[str] = []
    coverage_states: List[str] = []
    languages_supported: List[str] = ["te", "hi", "en"]
    
    @property
    def total_records(self) -> int:
        """Get total number of records in knowledge base."""
        return (self.total_schemes + self.total_jobs + 
                self.total_education_programs + self.total_skill_programs)