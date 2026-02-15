"""Unit tests for data models."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from gramsathi_ai.models.base import (
    LanguageCode, IntentType, MultilingualText, EligibilityCriteria,
    EligibilityCriteriaType, ContactInformation
)
from gramsathi_ai.models.query import UserQuery, ProcessedQuery, ConversationContext
from gramsathi_ai.models.knowledge import GovernmentScheme, JobOpportunity


class TestMultilingualText:
    """Test MultilingualText model."""
    
    def test_valid_multilingual_text(self):
        """Test creating valid multilingual text."""
        text = MultilingualText(
            hi="नमस्ते",
            te="నమస్తే",
            en="Hello"
        )
        assert text.hi == "नमस्ते"
        assert text.te == "నమస్తే"
        assert text.en == "Hello"
    
    def test_get_text_with_preferred_language(self):
        """Test getting text in preferred language."""
        text = MultilingualText(hi="नमस्ते", te="నమస్తే")
        assert text.get_text(LanguageCode.HINDI) == "नमस्ते"
        assert text.get_text(LanguageCode.TELUGU) == "నమస్తే"
    
    def test_get_text_with_fallback(self):
        """Test fallback when preferred language not available."""
        text = MultilingualText(hi="नमस्ते")
        # Should fallback to Hindi when Telugu not available
        assert text.get_text(LanguageCode.TELUGU) == "नमस्ते"
    
    def test_empty_multilingual_text_validation(self):
        """Test validation fails when no language provided."""
        with pytest.raises(ValidationError):
            MultilingualText()


class TestUserQuery:
    """Test UserQuery model."""
    
    def test_valid_text_query(self):
        """Test creating valid text query."""
        query = UserQuery(text_input="Hello")
        assert query.text_input == "Hello"
        assert query.audio_data is None
        assert query.session_id is not None
    
    def test_valid_audio_query(self):
        """Test creating valid audio query."""
        query = UserQuery(audio_data=b"audio_data")
        assert query.audio_data == b"audio_data"
        assert query.text_input is None
    
    def test_query_requires_input(self):
        """Test that either text or audio input is required."""
        with pytest.raises(ValidationError):
            UserQuery()
    
    def test_query_with_language(self):
        """Test query with specified language."""
        query = UserQuery(
            text_input="नमस्ते",
            language=LanguageCode.HINDI
        )
        assert query.language == LanguageCode.HINDI


class TestProcessedQuery:
    """Test ProcessedQuery model."""
    
    def test_valid_processed_query(self, sample_conversation_context):
        """Test creating valid processed query."""
        query = ProcessedQuery(
            original_query_id="123",
            transcribed_text="Hello",
            detected_language=LanguageCode.HINDI,
            language_confidence=0.95,
            intent=IntentType.GENERAL,
            intent_confidence=0.8,
            context=sample_conversation_context
        )
        assert query.transcribed_text == "Hello"
        assert query.detected_language == LanguageCode.HINDI
        assert query.intent == IntentType.GENERAL


class TestConversationContext:
    """Test ConversationContext model."""
    
    def test_add_query_to_context(self):
        """Test adding query to conversation history."""
        context = ConversationContext(session_id="123")
        context.add_query("First query")
        context.add_query("Second query")
        
        assert len(context.previous_queries) == 2
        assert context.previous_queries[-1] == "Second query"
    
    def test_query_history_limit(self):
        """Test query history respects maximum limit."""
        context = ConversationContext(session_id="123")
        
        # Add more queries than the limit
        for i in range(10):
            context.add_query(f"Query {i}")
        
        # Should only keep the last 5 queries
        assert len(context.previous_queries) == 5
        assert context.previous_queries[0] == "Query 5"
        assert context.previous_queries[-1] == "Query 9"


class TestGovernmentScheme:
    """Test GovernmentScheme model."""
    
    def test_valid_scheme(self):
        """Test creating valid government scheme."""
        scheme = GovernmentScheme(
            name=MultilingualText(hi="प्रधानमंत्री आवास योजना"),
            description=MultilingualText(hi="आवास योजना का विवरण"),
            benefits=["Free housing", "Subsidized loans"]
        )
        assert scheme.name.hi == "प्रधानमंत्री आवास योजना"
        assert len(scheme.benefits) == 2
    
    def test_scheme_requires_benefits(self):
        """Test that scheme requires at least one benefit."""
        with pytest.raises(ValidationError):
            GovernmentScheme(
                name=MultilingualText(hi="योजना"),
                description=MultilingualText(hi="विवरण"),
                benefits=[]  # Empty benefits should fail validation
            )


class TestJobOpportunity:
    """Test JobOpportunity model."""
    
    def test_valid_job(self):
        """Test creating valid job opportunity."""
        job = JobOpportunity(
            title=MultilingualText(hi="सरकारी नौकरी"),
            organization="Government of India",
            location="Delhi",
            job_type="government",
            qualifications=["Graduate degree"]
        )
        assert job.title.hi == "सरकारी नौकरी"
        assert job.is_government_job is True
    
    def test_job_requires_qualifications(self):
        """Test that job requires at least one qualification."""
        with pytest.raises(ValidationError):
            JobOpportunity(
                title=MultilingualText(hi="नौकरी"),
                organization="Test Org",
                location="Delhi",
                job_type="government",
                qualifications=[]  # Empty qualifications should fail
            )



class TestEducationProgram:
    """Test EducationProgram model."""
    
    def test_valid_education_program(self):
        """Test creating valid education program."""
        from gramsathi_ai.models.knowledge import EducationProgram
        from gramsathi_ai.models.base import EducationLevel, FeeStructure
        
        program = EducationProgram(
            name=MultilingualText(hi="कंप्यूटर विज्ञान"),
            institution="Delhi University",
            level=EducationLevel.HIGHER,
            duration="3 years"
        )
        assert program.name.hi == "कंप्यूटर विज्ञान"
        assert program.level == EducationLevel.HIGHER
        assert program.duration == "3 years"
    
    def test_education_program_with_fees(self):
        """Test education program with fee structure."""
        from gramsathi_ai.models.knowledge import EducationProgram
        from gramsathi_ai.models.base import EducationLevel, FeeStructure
        
        program = EducationProgram(
            name=MultilingualText(hi="इंजीनियरिंग"),
            institution="IIT Delhi",
            level=EducationLevel.HIGHER,
            duration="4 years",
            fees=FeeStructure(
                total_fee=200000,
                currency="INR",
                scholarships_available=True
            )
        )
        assert program.fees.total_fee == 200000
        assert program.fees.scholarships_available is True
    
    def test_education_program_requires_duration(self):
        """Test that education program requires duration."""
        from gramsathi_ai.models.knowledge import EducationProgram
        from gramsathi_ai.models.base import EducationLevel
        
        with pytest.raises(ValidationError):
            EducationProgram(
                name=MultilingualText(hi="कार्यक्रम"),
                institution="Test University",
                level=EducationLevel.HIGHER,
                duration=""  # Empty duration should fail
            )


class TestSkillProgram:
    """Test SkillProgram model."""
    
    def test_valid_skill_program(self):
        """Test creating valid skill program."""
        from gramsathi_ai.models.knowledge import SkillProgram
        
        program = SkillProgram(
            name=MultilingualText(hi="डिजिटल मार्केटिंग"),
            provider="NSDC",
            category="Digital Marketing",
            duration="3 months"
        )
        assert program.name.hi == "डिजिटल मार्केटिंग"
        assert program.category == "Digital Marketing"
    
    def test_skill_program_with_certification(self):
        """Test skill program with certification info."""
        from gramsathi_ai.models.knowledge import SkillProgram
        from gramsathi_ai.models.base import CertificationInfo
        
        program = SkillProgram(
            name=MultilingualText(hi="वेब डेवलपमेंट"),
            provider="NSDC",
            category="IT",
            duration="6 months",
            certification=CertificationInfo(
                name=MultilingualText(hi="वेब डेवलपर प्रमाणपत्र"),
                issuing_authority="NSDC",
                recognition_level="national"
            )
        )
        assert program.certification is not None
        assert program.certification.recognition_level == "national"
    
    def test_skill_program_requires_category(self):
        """Test that skill program requires category."""
        from gramsathi_ai.models.knowledge import SkillProgram
        
        with pytest.raises(ValidationError):
            SkillProgram(
                name=MultilingualText(hi="कार्यक्रम"),
                provider="Test Provider",
                category="",  # Empty category should fail
                duration="3 months"
            )


class TestEligibilityCriteria:
    """Test EligibilityCriteria model."""
    
    def test_valid_eligibility_criteria(self):
        """Test creating valid eligibility criteria."""
        criteria = EligibilityCriteria(
            type=EligibilityCriteriaType.AGE,
            condition="between",
            value="18-35"
        )
        assert criteria.type == EligibilityCriteriaType.AGE
        assert criteria.value == "18-35"
    
    def test_eligibility_criteria_with_numeric_value(self):
        """Test eligibility criteria with numeric value."""
        criteria = EligibilityCriteria(
            type=EligibilityCriteriaType.INCOME,
            condition="less_than",
            value=300000
        )
        assert criteria.value == 300000
    
    def test_eligibility_criteria_with_description(self):
        """Test eligibility criteria with multilingual description."""
        criteria = EligibilityCriteria(
            type=EligibilityCriteriaType.EDUCATION,
            condition="minimum",
            value="10th grade",
            description=MultilingualText(
                hi="न्यूनतम 10वीं कक्षा उत्तीर्ण",
                te="కనీసం 10వ తరగతి ఉత్తీర్ణత"
            )
        )
        assert criteria.description.hi == "न्यूनतम 10वीं कक्षा उत्तीर्ण"


class TestContactInformation:
    """Test ContactInformation model."""
    
    def test_valid_contact_information(self):
        """Test creating valid contact information."""
        contact = ContactInformation(
            phone="+91-11-23456789",
            email="info@example.gov.in",
            website="https://example.gov.in"
        )
        assert contact.phone == "+91-11-23456789"
        assert contact.email == "info@example.gov.in"
    
    def test_contact_information_with_address(self):
        """Test contact information with multilingual address."""
        contact = ContactInformation(
            phone="+91-11-23456789",
            address=MultilingualText(
                hi="नई दिल्ली, भारत",
                te="న్యూ ఢిల్లీ, భారతదేశం"
            )
        )
        assert contact.address.hi == "नई दिल्ली, भारत"


class TestSalaryRange:
    """Test SalaryRange model."""
    
    def test_valid_salary_range(self):
        """Test creating valid salary range."""
        from gramsathi_ai.models.base import SalaryRange
        
        salary = SalaryRange(
            min_amount=30000,
            max_amount=50000,
            currency="INR",
            period="monthly"
        )
        assert salary.min_amount == 30000
        assert salary.max_amount == 50000
        assert salary.currency == "INR"
    
    def test_salary_range_defaults(self):
        """Test salary range with default values."""
        from gramsathi_ai.models.base import SalaryRange
        
        salary = SalaryRange()
        assert salary.currency == "INR"
        assert salary.period == "monthly"


class TestFeeStructure:
    """Test FeeStructure model."""
    
    def test_valid_fee_structure(self):
        """Test creating valid fee structure."""
        from gramsathi_ai.models.base import FeeStructure
        
        fees = FeeStructure(
            total_fee=150000,
            currency="INR",
            scholarships_available=True
        )
        assert fees.total_fee == 150000
        assert fees.scholarships_available is True
    
    def test_fee_structure_with_breakdown(self):
        """Test fee structure with breakdown."""
        from gramsathi_ai.models.base import FeeStructure
        
        fees = FeeStructure(
            total_fee=150000,
            fee_breakdown={
                "tuition": 100000,
                "hostel": 30000,
                "other": 20000
            }
        )
        assert fees.fee_breakdown["tuition"] == 100000


class TestApplicationStep:
    """Test ApplicationStep model."""
    
    def test_valid_application_step(self):
        """Test creating valid application step."""
        from gramsathi_ai.models.base import ApplicationStep
        
        step = ApplicationStep(
            step_number=1,
            title=MultilingualText(hi="ऑनलाइन पंजीकरण"),
            description=MultilingualText(hi="वेबसाइट पर जाएं और पंजीकरण करें")
        )
        assert step.step_number == 1
        assert step.title.hi == "ऑनलाइन पंजीकरण"
    
    def test_application_step_with_documents(self):
        """Test application step with required documents."""
        from gramsathi_ai.models.base import ApplicationStep
        
        step = ApplicationStep(
            step_number=2,
            title=MultilingualText(hi="दस्तावेज़ अपलोड करें"),
            description=MultilingualText(hi="आवश्यक दस्तावेज़ अपलोड करें"),
            required_documents=["Aadhaar Card", "Income Certificate"]
        )
        assert len(step.required_documents) == 2


class TestRequiredDocument:
    """Test RequiredDocument model."""
    
    def test_valid_required_document(self):
        """Test creating valid required document."""
        from gramsathi_ai.models.base import RequiredDocument
        
        doc = RequiredDocument(
            name=MultilingualText(hi="आधार कार्ड"),
            description=MultilingualText(hi="वैध आधार कार्ड की प्रति"),
            is_mandatory=True
        )
        assert doc.name.hi == "आधार कार्ड"
        assert doc.is_mandatory is True


class TestCertificationInfo:
    """Test CertificationInfo model."""
    
    def test_valid_certification_info(self):
        """Test creating valid certification info."""
        from gramsathi_ai.models.base import CertificationInfo
        
        cert = CertificationInfo(
            name=MultilingualText(hi="डिजिटल मार्केटिंग प्रमाणपत्र"),
            issuing_authority="NSDC",
            recognition_level="national"
        )
        assert cert.name.hi == "डिजिटल मार्केटिंग प्रमाणपत्र"
        assert cert.recognition_level == "national"


class TestScholarshipInfo:
    """Test ScholarshipInfo model."""
    
    def test_valid_scholarship_info(self):
        """Test creating valid scholarship info."""
        from gramsathi_ai.models.base import ScholarshipInfo
        
        scholarship = ScholarshipInfo(
            name=MultilingualText(hi="मेरिट छात्रवृत्ति"),
            amount=50000,
            coverage="full"
        )
        assert scholarship.name.hi == "मेरिट छात्रवृत्ति"
        assert scholarship.amount == 50000


class TestKnowledgeBaseStats:
    """Test KnowledgeBaseStats model."""
    
    def test_valid_knowledge_base_stats(self):
        """Test creating valid knowledge base stats."""
        from gramsathi_ai.models.knowledge import KnowledgeBaseStats
        
        stats = KnowledgeBaseStats(
            total_schemes=100,
            total_jobs=50,
            total_education_programs=75,
            total_skill_programs=60
        )
        assert stats.total_schemes == 100
        assert stats.total_records == 285
    
    def test_knowledge_base_stats_total_records(self):
        """Test total records calculation."""
        from gramsathi_ai.models.knowledge import KnowledgeBaseStats
        
        stats = KnowledgeBaseStats(
            total_schemes=10,
            total_jobs=20,
            total_education_programs=30,
            total_skill_programs=40
        )
        assert stats.total_records == 100


class TestBaseEntity:
    """Test BaseEntity model."""
    
    def test_base_entity_auto_fields(self):
        """Test that BaseEntity auto-generates required fields."""
        from gramsathi_ai.models.base import BaseEntity
        
        entity = BaseEntity()
        assert entity.id is not None
        assert entity.created_at is not None
        assert entity.updated_at is not None
        assert entity.is_active is True
    
    def test_base_entity_custom_id(self):
        """Test BaseEntity with custom ID."""
        from gramsathi_ai.models.base import BaseEntity
        
        entity = BaseEntity(id="custom_id_123")
        assert entity.id == "custom_id_123"
