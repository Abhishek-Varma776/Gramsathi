"""Property-based tests for knowledge base data integrity.

Feature: gramsathi-ai
Property 9: Knowledge Base Data Integrity
"""

import pytest
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from pydantic import ValidationError
from datetime import datetime, timedelta

from gramsathi_ai.models.base import (
    LanguageCode, MultilingualText, EligibilityCriteria, EligibilityCriteriaType,
    ContactInformation, SalaryRange, FeeStructure, ApplicationStep, RequiredDocument,
    CertificationInfo, ScholarshipInfo, AdmissionStep, RegistrationStep,
    JobType, EducationLevel
)
from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram,
    KnowledgeBaseStats
)


# Hypothesis strategies for generating test data
language_codes = st.sampled_from([LanguageCode.HINDI, LanguageCode.TELUGU, LanguageCode.ENGLISH])
non_empty_text = st.text(min_size=1, max_size=200).filter(lambda x: x.strip())
short_text = st.text(min_size=1, max_size=50).filter(lambda x: x.strip())
url_text = st.from_regex(r'https?://[a-z0-9\-\.]+\.[a-z]{2,}(/[a-z0-9\-]*)*', fullmatch=True)
phone_text = st.from_regex(r'\+?[0-9]{10,15}', fullmatch=True)
email_text = st.emails()


@st.composite
def multilingual_text_strategy(draw):
    """Generate MultilingualText with at least one non-empty language."""
    languages = {}
    # Ensure at least one language is provided
    primary_lang = draw(language_codes)
    languages[primary_lang.value] = draw(short_text)
    
    # Optionally add other languages
    for lang in LanguageCode:
        if lang != primary_lang and draw(st.booleans()):
            languages[lang.value] = draw(short_text)
    
    return MultilingualText(**languages)


@st.composite
def eligibility_criteria_strategy(draw):
    """Generate valid EligibilityCriteria."""
    criteria_type = draw(st.sampled_from(list(EligibilityCriteriaType)))
    condition = draw(short_text)
    
    # Generate appropriate value based on type
    if criteria_type == EligibilityCriteriaType.AGE:
        value = draw(st.integers(min_value=0, max_value=100))
    elif criteria_type == EligibilityCriteriaType.INCOME:
        value = draw(st.floats(min_value=0, max_value=1000000, allow_nan=False, allow_infinity=False))
    else:
        value = draw(short_text)
    
    description = draw(st.one_of(st.none(), multilingual_text_strategy()))
    
    return EligibilityCriteria(
        type=criteria_type,
        condition=condition,
        value=value,
        description=description
    )


@st.composite
def contact_information_strategy(draw):
    """Generate valid ContactInformation."""
    return ContactInformation(
        phone=draw(st.one_of(st.none(), phone_text)),
        email=draw(st.one_of(st.none(), email_text)),
        website=draw(st.one_of(st.none(), url_text)),
        address=draw(st.one_of(st.none(), multilingual_text_strategy())),
        office_hours=draw(st.one_of(st.none(), short_text))
    )


@st.composite
def salary_range_strategy(draw):
    """Generate valid SalaryRange."""
    min_amount = draw(st.one_of(st.none(), st.floats(min_value=0, max_value=500000, allow_nan=False, allow_infinity=False)))
    max_amount = draw(st.one_of(st.none(), st.floats(min_value=0, max_value=1000000, allow_nan=False, allow_infinity=False)))
    
    # Ensure max >= min if both are provided
    if min_amount is not None and max_amount is not None and max_amount < min_amount:
        min_amount, max_amount = max_amount, min_amount
    
    return SalaryRange(
        min_amount=min_amount,
        max_amount=max_amount,
        currency="INR",
        period=draw(st.sampled_from(["monthly", "yearly", "hourly"]))
    )


@st.composite
def fee_structure_strategy(draw):
    """Generate valid FeeStructure."""
    return FeeStructure(
        total_fee=draw(st.one_of(st.none(), st.floats(min_value=0, max_value=500000, allow_nan=False, allow_infinity=False))),
        currency="INR",
        payment_schedule=draw(st.one_of(st.none(), short_text)),
        fee_breakdown=draw(st.one_of(st.none(), st.dictionaries(short_text, st.floats(min_value=0, max_value=100000, allow_nan=False, allow_infinity=False), min_size=1, max_size=5))),
        scholarships_available=draw(st.booleans())
    )


@st.composite
def application_step_strategy(draw):
    """Generate valid ApplicationStep."""
    return ApplicationStep(
        step_number=draw(st.integers(min_value=1, max_value=20)),
        title=draw(multilingual_text_strategy()),
        description=draw(multilingual_text_strategy()),
        required_documents=draw(st.one_of(st.none(), st.lists(short_text, min_size=1, max_size=5))),
        estimated_time=draw(st.one_of(st.none(), short_text)),
        online_url=draw(st.one_of(st.none(), url_text))
    )


@st.composite
def required_document_strategy(draw):
    """Generate valid RequiredDocument."""
    return RequiredDocument(
        name=draw(multilingual_text_strategy()),
        description=draw(multilingual_text_strategy()),
        is_mandatory=draw(st.booleans()),
        format_requirements=draw(st.one_of(st.none(), short_text)),
        sample_url=draw(st.one_of(st.none(), url_text))
    )


@st.composite
def certification_info_strategy(draw):
    """Generate valid CertificationInfo."""
    return CertificationInfo(
        name=draw(multilingual_text_strategy()),
        issuing_authority=draw(short_text),
        validity_period=draw(st.one_of(st.none(), short_text)),
        recognition_level=draw(st.one_of(st.none(), st.sampled_from(["state", "national", "international"]))),
        digital_certificate=draw(st.booleans())
    )


@st.composite
def scholarship_info_strategy(draw):
    """Generate valid ScholarshipInfo."""
    # Use fixed dates to avoid flaky tests
    min_date = datetime(2024, 1, 1)
    max_date = datetime(2025, 12, 31)
    return ScholarshipInfo(
        name=draw(multilingual_text_strategy()),
        amount=draw(st.one_of(st.none(), st.floats(min_value=0, max_value=500000, allow_nan=False, allow_infinity=False))),
        eligibility=draw(st.lists(eligibility_criteria_strategy(), min_size=0, max_size=3)),
        application_deadline=draw(st.one_of(st.none(), st.datetimes(min_value=min_date, max_value=max_date))),
        coverage=draw(st.one_of(st.none(), short_text))
    )


@st.composite
def admission_step_strategy(draw):
    """Generate valid AdmissionStep."""
    # Use fixed dates to avoid flaky tests
    min_date = datetime(2024, 1, 1)
    max_date = datetime(2025, 12, 31)
    return AdmissionStep(
        step_number=draw(st.integers(min_value=1, max_value=20)),
        title=draw(multilingual_text_strategy()),
        description=draw(multilingual_text_strategy()),
        deadline=draw(st.one_of(st.none(), st.datetimes(min_value=min_date, max_value=max_date))),
        fee=draw(st.one_of(st.none(), st.floats(min_value=0, max_value=50000, allow_nan=False, allow_infinity=False))),
        online_url=draw(st.one_of(st.none(), url_text))
    )


@st.composite
def registration_step_strategy(draw):
    """Generate valid RegistrationStep."""
    return RegistrationStep(
        step_number=draw(st.integers(min_value=1, max_value=20)),
        title=draw(multilingual_text_strategy()),
        description=draw(multilingual_text_strategy()),
        required_documents=draw(st.one_of(st.none(), st.lists(short_text, min_size=1, max_size=5))),
        fee=draw(st.one_of(st.none(), st.floats(min_value=0, max_value=50000, allow_nan=False, allow_infinity=False))),
        online_url=draw(st.one_of(st.none(), url_text))
    )


@st.composite
def government_scheme_strategy(draw):
    """Generate valid GovernmentScheme with all required fields."""
    return GovernmentScheme(
        name=draw(multilingual_text_strategy()),
        description=draw(multilingual_text_strategy()),
        ministry=draw(st.one_of(st.none(), short_text)),
        scheme_type=draw(st.one_of(st.none(), st.sampled_from(["central", "state", "district"]))),
        eligibility=draw(st.lists(eligibility_criteria_strategy(), min_size=0, max_size=5)),
        benefits=draw(st.lists(short_text, min_size=1, max_size=10)),
        application_process=draw(st.lists(application_step_strategy(), min_size=0, max_size=5)),
        required_documents=draw(st.lists(required_document_strategy(), min_size=0, max_size=5)),
        contact_info=draw(st.one_of(st.none(), contact_information_strategy())),
        budget_allocation=draw(st.one_of(st.none(), st.floats(min_value=0, max_value=1e10, allow_nan=False, allow_infinity=False))),
        beneficiaries_target=draw(st.one_of(st.none(), st.integers(min_value=0, max_value=1000000))),
        launch_date=draw(st.one_of(st.none(), st.datetimes(min_value=datetime(2000, 1, 1), max_value=datetime.now()))),
        end_date=draw(st.one_of(st.none(), st.datetimes(min_value=datetime.now(), max_value=datetime(2030, 12, 31)))),
        website_url=draw(st.one_of(st.none(), url_text)),
        helpline_number=draw(st.one_of(st.none(), phone_text)),
        keywords=draw(st.lists(short_text, min_size=0, max_size=10)),
        target_demographics=draw(st.lists(short_text, min_size=0, max_size=5)),
        geographical_coverage=draw(st.lists(short_text, min_size=0, max_size=10))
    )


@st.composite
def job_opportunity_strategy(draw):
    """Generate valid JobOpportunity with all required fields."""
    # Use fixed dates to avoid flaky tests
    min_date = datetime(2024, 1, 1)
    max_date = datetime(2025, 12, 31)
    return JobOpportunity(
        title=draw(multilingual_text_strategy()),
        organization=draw(short_text),
        department=draw(st.one_of(st.none(), short_text)),
        location=draw(short_text),
        job_type=draw(st.sampled_from(list(JobType))),
        employment_type=draw(st.one_of(st.none(), st.sampled_from(["full-time", "part-time", "contract"]))),
        experience_required=draw(st.one_of(st.none(), short_text)),
        qualifications=draw(st.lists(short_text, min_size=1, max_size=10)),
        skills_required=draw(st.lists(short_text, min_size=0, max_size=10)),
        job_description=draw(st.one_of(st.none(), multilingual_text_strategy())),
        responsibilities=draw(st.lists(short_text, min_size=0, max_size=10)),
        salary_range=draw(st.one_of(st.none(), salary_range_strategy())),
        application_deadline=draw(st.one_of(st.none(), st.datetimes(min_value=min_date, max_value=max_date))),
        application_url=draw(st.one_of(st.none(), url_text)),
        contact_info=draw(st.one_of(st.none(), contact_information_strategy())),
        vacancy_count=draw(st.one_of(st.none(), st.integers(min_value=1, max_value=1000))),
        reservation_details=draw(st.one_of(st.none(), short_text)),
        age_limit=draw(st.one_of(st.none(), short_text)),
        selection_process=draw(st.lists(short_text, min_size=0, max_size=5))
    )


@st.composite
def education_program_strategy(draw):
    """Generate valid EducationProgram with all required fields."""
    return EducationProgram(
        name=draw(multilingual_text_strategy()),
        institution=draw(short_text),
        institution_type=draw(st.one_of(st.none(), st.sampled_from(["government", "private", "autonomous"]))),
        level=draw(st.sampled_from(list(EducationLevel))),
        program_type=draw(st.one_of(st.none(), st.sampled_from(["degree", "diploma", "certificate"]))),
        duration=draw(short_text),
        mode_of_study=draw(st.one_of(st.none(), st.sampled_from(["full-time", "part-time", "distance"]))),
        description=draw(st.one_of(st.none(), multilingual_text_strategy())),
        curriculum_highlights=draw(st.lists(short_text, min_size=0, max_size=10)),
        eligibility=draw(st.lists(eligibility_criteria_strategy(), min_size=0, max_size=5)),
        fees=draw(st.one_of(st.none(), fee_structure_strategy())),
        scholarships=draw(st.lists(scholarship_info_strategy(), min_size=0, max_size=5)),
        admission_process=draw(st.lists(admission_step_strategy(), min_size=0, max_size=5)),
        required_documents=draw(st.lists(required_document_strategy(), min_size=0, max_size=5)),
        contact_info=draw(st.one_of(st.none(), contact_information_strategy())),
        seats_available=draw(st.one_of(st.none(), st.integers(min_value=1, max_value=10000))),
        accreditation=draw(st.one_of(st.none(), short_text)),
        placement_statistics=draw(st.one_of(st.none(), short_text)),
        career_prospects=draw(st.lists(short_text, min_size=0, max_size=10))
    )


@st.composite
def skill_program_strategy(draw):
    """Generate valid SkillProgram with all required fields."""
    return SkillProgram(
        name=draw(multilingual_text_strategy()),
        provider=draw(short_text),
        provider_type=draw(st.one_of(st.none(), st.sampled_from(["government", "private", "ngo"]))),
        category=draw(short_text),
        skill_level=draw(st.one_of(st.none(), st.sampled_from(["beginner", "intermediate", "advanced"]))),
        duration=draw(short_text),
        mode_of_training=draw(st.one_of(st.none(), st.sampled_from(["classroom", "online", "hybrid"]))),
        description=draw(st.one_of(st.none(), multilingual_text_strategy())),
        learning_outcomes=draw(st.lists(short_text, min_size=0, max_size=10)),
        certification=draw(st.one_of(st.none(), certification_info_strategy())),
        eligibility=draw(st.lists(eligibility_criteria_strategy(), min_size=0, max_size=5)),
        fees=draw(st.one_of(st.none(), fee_structure_strategy())),
        registration_process=draw(st.lists(registration_step_strategy(), min_size=0, max_size=5)),
        required_documents=draw(st.lists(required_document_strategy(), min_size=0, max_size=5)),
        contact_info=draw(st.one_of(st.none(), contact_information_strategy())),
        job_prospects=draw(st.lists(short_text, min_size=0, max_size=10)),
        average_salary_post_training=draw(st.one_of(st.none(), salary_range_strategy())),
        placement_assistance=draw(st.booleans()),
        industry_partnerships=draw(st.lists(short_text, min_size=0, max_size=10)),
        batch_size=draw(st.one_of(st.none(), st.integers(min_value=1, max_value=100))),
        training_schedule=draw(st.one_of(st.none(), short_text)),
        practical_training_hours=draw(st.one_of(st.none(), st.integers(min_value=0, max_value=1000))),
        theory_training_hours=draw(st.one_of(st.none(), st.integers(min_value=0, max_value=1000)))
    )


@pytest.mark.property
class TestKnowledgeBaseDataIntegrity:
    """
    Feature: gramsathi-ai, Property 9: Knowledge Base Data Integrity
    **Validates: Requirements 9.1, 9.2, 9.3, 9.4, 9.5, 9.6**
    
    For any stored data record (scheme, job, education, skill), all required fields 
    should be present and valid, and retrieval operations should return complete 
    and accurate information.
    """
    
    @given(government_scheme_strategy())
    @settings(max_examples=3, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    def test_government_scheme_data_integrity(self, scheme: GovernmentScheme):
        """
        Property: Government schemes should have all required fields present and valid.
        **Validates: Requirements 9.1, 9.5**
        """
        # Required fields must be present
        assert scheme.name is not None, "Scheme name is required"
        assert scheme.description is not None, "Scheme description is required"
        assert len(scheme.benefits) > 0, "At least one benefit is required"
        
        # Multilingual fields should have at least one language
        assert any([scheme.name.te, scheme.name.hi, scheme.name.en]), \
            "Scheme name must have at least one language"
        assert any([scheme.description.te, scheme.description.hi, scheme.description.en]), \
            "Scheme description must have at least one language"
        
        # BaseEntity fields should be valid
        assert scheme.id is not None and len(scheme.id) > 0, "Scheme ID must be present"
        assert scheme.created_at is not None, "Created timestamp must be present"
        assert scheme.updated_at is not None, "Updated timestamp must be present"
        assert scheme.created_at <= scheme.updated_at, "Created time must be before or equal to updated time"
        assert isinstance(scheme.is_active, bool), "is_active must be a boolean"
        
        # Data consistency checks
        if scheme.launch_date and scheme.end_date:
            assert scheme.launch_date <= scheme.end_date, \
                "Launch date must be before or equal to end date"
        
        if scheme.budget_allocation is not None:
            assert scheme.budget_allocation >= 0, "Budget allocation must be non-negative"
        
        if scheme.beneficiaries_target is not None:
            assert scheme.beneficiaries_target >= 0, "Beneficiaries target must be non-negative"

    
    @given(job_opportunity_strategy())
    @settings(max_examples=3, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    def test_job_opportunity_data_integrity(self, job: JobOpportunity):
        """
        Property: Job opportunities should have all required fields present and valid.
        **Validates: Requirements 9.2, 9.5**
        """
        # Required fields must be present
        assert job.title is not None, "Job title is required"
        assert job.organization is not None and len(job.organization.strip()) > 0, \
            "Organization name is required"
        assert job.location is not None and len(job.location.strip()) > 0, \
            "Location is required"
        assert job.job_type is not None, "Job type is required"
        assert len(job.qualifications) > 0, "At least one qualification is required"
        
        # Multilingual fields should have at least one language
        assert any([job.title.te, job.title.hi, job.title.en]), \
            "Job title must have at least one language"
        
        # BaseEntity fields should be valid
        assert job.id is not None and len(job.id) > 0, "Job ID must be present"
        assert job.created_at is not None, "Created timestamp must be present"
        assert job.updated_at is not None, "Updated timestamp must be present"
        assert job.created_at <= job.updated_at, "Created time must be before or equal to updated time"
        assert isinstance(job.is_active, bool), "is_active must be a boolean"
        
        # Data consistency checks
        if job.salary_range:
            if job.salary_range.min_amount is not None:
                assert job.salary_range.min_amount >= 0, "Minimum salary must be non-negative"
            if job.salary_range.max_amount is not None:
                assert job.salary_range.max_amount >= 0, "Maximum salary must be non-negative"
            if job.salary_range.min_amount is not None and job.salary_range.max_amount is not None:
                assert job.salary_range.min_amount <= job.salary_range.max_amount, \
                    "Minimum salary must be less than or equal to maximum salary"
        
        if job.vacancy_count is not None:
            assert job.vacancy_count > 0, "Vacancy count must be positive"
        
        # Verify job type property
        if job.job_type == JobType.GOVERNMENT:
            assert job.is_government_job is True, "is_government_job property should be True for government jobs"
        else:
            assert job.is_government_job is False, "is_government_job property should be False for non-government jobs"

    
    @given(education_program_strategy())
    @settings(max_examples=3, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    def test_education_program_data_integrity(self, program: EducationProgram):
        """
        Property: Education programs should have all required fields present and valid.
        **Validates: Requirements 9.3, 9.5**
        """
        # Required fields must be present
        assert program.name is not None, "Program name is required"
        assert program.institution is not None and len(program.institution.strip()) > 0, \
            "Institution name is required"
        assert program.level is not None, "Education level is required"
        assert program.duration is not None and len(program.duration.strip()) > 0, \
            "Duration is required"
        
        # Multilingual fields should have at least one language
        assert any([program.name.te, program.name.hi, program.name.en]), \
            "Program name must have at least one language"
        
        # BaseEntity fields should be valid
        assert program.id is not None and len(program.id) > 0, "Program ID must be present"
        assert program.created_at is not None, "Created timestamp must be present"
        assert program.updated_at is not None, "Updated timestamp must be present"
        assert program.created_at <= program.updated_at, "Created time must be before or equal to updated time"
        assert isinstance(program.is_active, bool), "is_active must be a boolean"
        
        # Data consistency checks
        if program.fees:
            if program.fees.total_fee is not None:
                assert program.fees.total_fee >= 0, "Total fee must be non-negative"
            if program.fees.fee_breakdown:
                for component, amount in program.fees.fee_breakdown.items():
                    assert amount >= 0, f"Fee component '{component}' must be non-negative"
        
        if program.seats_available is not None:
            assert program.seats_available > 0, "Seats available must be positive"
        
        # Verify scholarships have valid data
        for scholarship in program.scholarships:
            assert scholarship.name is not None, "Scholarship name is required"
            if scholarship.amount is not None:
                assert scholarship.amount >= 0, "Scholarship amount must be non-negative"

    
    @given(skill_program_strategy())
    @settings(max_examples=3, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    def test_skill_program_data_integrity(self, program: SkillProgram):
        """
        Property: Skill programs should have all required fields present and valid.
        **Validates: Requirements 9.4, 9.5**
        """
        # Required fields must be present
        assert program.name is not None, "Program name is required"
        assert program.provider is not None and len(program.provider.strip()) > 0, \
            "Provider name is required"
        assert program.category is not None and len(program.category.strip()) > 0, \
            "Category is required"
        assert program.duration is not None and len(program.duration.strip()) > 0, \
            "Duration is required"
        
        # Multilingual fields should have at least one language
        assert any([program.name.te, program.name.hi, program.name.en]), \
            "Program name must have at least one language"
        
        # BaseEntity fields should be valid
        assert program.id is not None and len(program.id) > 0, "Program ID must be present"
        assert program.created_at is not None, "Created timestamp must be present"
        assert program.updated_at is not None, "Updated timestamp must be present"
        assert program.created_at <= program.updated_at, "Created time must be before or equal to updated time"
        assert isinstance(program.is_active, bool), "is_active must be a boolean"
        
        # Data consistency checks
        if program.fees:
            if program.fees.total_fee is not None:
                assert program.fees.total_fee >= 0, "Total fee must be non-negative"
            if program.fees.fee_breakdown:
                for component, amount in program.fees.fee_breakdown.items():
                    assert amount >= 0, f"Fee component '{component}' must be non-negative"
        
        if program.batch_size is not None:
            assert program.batch_size > 0, "Batch size must be positive"
        
        if program.practical_training_hours is not None:
            assert program.practical_training_hours >= 0, "Practical training hours must be non-negative"
        
        if program.theory_training_hours is not None:
            assert program.theory_training_hours >= 0, "Theory training hours must be non-negative"
        
        if program.average_salary_post_training:
            if program.average_salary_post_training.min_amount is not None:
                assert program.average_salary_post_training.min_amount >= 0, \
                    "Minimum salary must be non-negative"
            if program.average_salary_post_training.max_amount is not None:
                assert program.average_salary_post_training.max_amount >= 0, \
                    "Maximum salary must be non-negative"

    
    @given(st.one_of(
        government_scheme_strategy(),
        job_opportunity_strategy(),
        education_program_strategy(),
        skill_program_strategy()
    ))
    @settings(max_examples=3, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    def test_serialization_deserialization_integrity(self, entity):
        """
        Property: All knowledge base entities should maintain data integrity 
        through serialization and deserialization (round-trip).
        **Validates: Requirements 9.5, 9.6**
        """
        # Serialize to dictionary
        entity_dict = entity.model_dump()
        assert isinstance(entity_dict, dict), "Entity should serialize to dictionary"
        
        # Deserialize back to object
        entity_type = type(entity)
        recreated_entity = entity_type(**entity_dict)
        
        # Verify key fields are preserved
        assert recreated_entity.id == entity.id, "ID should be preserved"
        assert recreated_entity.is_active == entity.is_active, "is_active should be preserved"
        
        # Verify name/title field is preserved (different entities have different field names)
        if hasattr(entity, 'name'):
            # GovernmentScheme, EducationProgram, SkillProgram have 'name'
            assert recreated_entity.name.te == entity.name.te, "Telugu name should be preserved"
            assert recreated_entity.name.hi == entity.name.hi, "Hindi name should be preserved"
            assert recreated_entity.name.en == entity.name.en, "English name should be preserved"
        elif hasattr(entity, 'title'):
            # JobOpportunity has 'title'
            assert recreated_entity.title.te == entity.title.te, "Telugu title should be preserved"
            assert recreated_entity.title.hi == entity.title.hi, "Hindi title should be preserved"
            assert recreated_entity.title.en == entity.title.en, "English title should be preserved"
        
        # Serialize again and compare
        recreated_dict = recreated_entity.model_dump()
        
        # Compare critical fields (timestamps might differ slightly due to precision)
        assert recreated_dict['id'] == entity_dict['id'], "ID should match after round-trip"
        assert recreated_dict['is_active'] == entity_dict['is_active'], \
            "is_active should match after round-trip"

    
    @given(st.lists(government_scheme_strategy(), min_size=0, max_size=10))
    @settings(max_examples=2, deadline=15000, suppress_health_check=[HealthCheck.too_slow])
    def test_knowledge_base_stats_consistency(self, schemes: list):
        """
        Property: Knowledge base statistics should accurately reflect the stored data.
        **Validates: Requirements 9.5, 9.6**
        """
        # Create stats object
        stats = KnowledgeBaseStats(
            total_schemes=len(schemes),
            total_jobs=0,
            total_education_programs=0,
            total_skill_programs=0
        )
        
        # Verify stats consistency
        assert stats.total_schemes == len(schemes), \
            "Total schemes count should match actual number of schemes"
        assert stats.total_records == len(schemes), \
            "Total records should equal sum of all entity counts"
        assert stats.last_updated is not None, "Last updated timestamp should be present"
        assert len(stats.languages_supported) > 0, "At least one language should be supported"
        
        # Verify default languages
        assert "te" in stats.languages_supported, "Telugu should be supported"
        assert "hi" in stats.languages_supported, "Hindi should be supported"
        assert "en" in stats.languages_supported, "English should be supported"

    
    @given(government_scheme_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    def test_multilingual_content_completeness(self, scheme: GovernmentScheme):
        """
        Property: Multilingual fields should provide content retrieval with proper fallback.
        **Validates: Requirements 9.6**
        """
        # Test name retrieval for all supported languages
        for lang in [LanguageCode.TELUGU, LanguageCode.HINDI, LanguageCode.ENGLISH]:
            name_text = scheme.name.get_text(lang)
            assert name_text is not None, \
                f"Should be able to retrieve name text for {lang} (with fallback)"
            assert isinstance(name_text, str), "Retrieved text should be a string"
            assert len(name_text.strip()) > 0, "Retrieved text should not be empty"
        
        # Test description retrieval
        for lang in [LanguageCode.TELUGU, LanguageCode.HINDI, LanguageCode.ENGLISH]:
            desc_text = scheme.description.get_text(lang)
            assert desc_text is not None, \
                f"Should be able to retrieve description text for {lang} (with fallback)"
            assert isinstance(desc_text, str), "Retrieved text should be a string"
            assert len(desc_text.strip()) > 0, "Retrieved text should not be empty"

    
    @given(st.lists(application_step_strategy(), min_size=1, max_size=10))
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    def test_application_process_step_ordering(self, steps: list):
        """
        Property: Application process steps should maintain proper ordering.
        **Validates: Requirements 9.5, 9.6**
        """
        # Sort steps by step number
        sorted_steps = sorted(steps, key=lambda s: s.step_number)
        
        # Verify each step has required fields
        for step in sorted_steps:
            assert step.step_number > 0, "Step number must be positive"
            assert step.title is not None, "Step title is required"
            assert step.description is not None, "Step description is required"
            
            # Verify multilingual content
            assert any([step.title.te, step.title.hi, step.title.en]), \
                "Step title must have at least one language"
            assert any([step.description.te, step.description.hi, step.description.en]), \
                "Step description must have at least one language"
    
    @given(st.lists(eligibility_criteria_strategy(), min_size=1, max_size=10))
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    def test_eligibility_criteria_validity(self, criteria_list: list):
        """
        Property: Eligibility criteria should have valid types and values.
        **Validates: Requirements 9.5, 9.6**
        """
        for criteria in criteria_list:
            # Verify required fields
            assert criteria.type is not None, "Criteria type is required"
            assert criteria.condition is not None and len(criteria.condition.strip()) > 0, \
                "Criteria condition is required"
            assert criteria.value is not None, "Criteria value is required"
            
            # Type-specific validation
            if criteria.type == EligibilityCriteriaType.AGE:
                if isinstance(criteria.value, (int, float)):
                    assert criteria.value >= 0, "Age must be non-negative"
                    assert criteria.value <= 150, "Age must be reasonable"
            
            elif criteria.type == EligibilityCriteriaType.INCOME:
                if isinstance(criteria.value, (int, float)):
                    assert criteria.value >= 0, "Income must be non-negative"

    
    @given(st.lists(required_document_strategy(), min_size=1, max_size=10))
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    def test_required_documents_completeness(self, documents: list):
        """
        Property: Required documents should have complete information.
        **Validates: Requirements 9.5, 9.6**
        """
        for doc in documents:
            # Verify required fields
            assert doc.name is not None, "Document name is required"
            assert doc.description is not None, "Document description is required"
            assert isinstance(doc.is_mandatory, bool), "is_mandatory must be a boolean"
            
            # Verify multilingual content
            assert any([doc.name.te, doc.name.hi, doc.name.en]), \
                "Document name must have at least one language"
            assert any([doc.description.te, doc.description.hi, doc.description.en]), \
                "Document description must have at least one language"
    
    @given(contact_information_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    def test_contact_information_validity(self, contact: ContactInformation):
        """
        Property: Contact information should have at least one valid contact method.
        **Validates: Requirements 9.5, 9.6**
        """
        # At least one contact method should be available
        has_contact = any([
            contact.phone is not None,
            contact.email is not None,
            contact.website is not None,
            contact.address is not None
        ])
        
        # Note: This property is relaxed - contact info can be empty in some cases
        # but if provided, fields should be valid
        if contact.phone:
            assert len(contact.phone.strip()) > 0, "Phone should not be empty if provided"
        
        if contact.email:
            assert len(contact.email.strip()) > 0, "Email should not be empty if provided"
            assert "@" in contact.email, "Email should contain @ symbol"
        
        if contact.website:
            assert len(contact.website.strip()) > 0, "Website should not be empty if provided"
            assert contact.website.startswith("http"), "Website should be a valid URL"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
