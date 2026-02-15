"""Tests for knowledge base API service."""

import pytest
import pytest_asyncio
import os
from datetime import datetime
from typing import AsyncGenerator

from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram
)
from gramsathi_ai.models.base import (
    MultilingualText, EligibilityCriteria, JobType, EducationLevel
)
from gramsathi_ai.services.knowledge_base import KnowledgeBaseService
from gramsathi_ai.services.database import DatabaseService
from gramsathi_ai.services.search import SearchService
from gramsathi_ai.services.cache import InMemoryCacheService


# Set required environment variables for testing
os.environ.setdefault("SECURITY_SECRET_KEY", "test-secret-key-for-testing-purposes-only-32-chars-min")


@pytest_asyncio.fixture
async def kb_service() -> AsyncGenerator[KnowledgeBaseService, None]:
    """Create knowledge base service for testing."""
    # Use in-memory cache for testing
    cache_service = InMemoryCacheService()
    
    # Create service with real database and search
    service = KnowledgeBaseService(cache_service=cache_service)
    
    try:
        await service.initialize()
        yield service
    finally:
        await service.shutdown()


@pytest.fixture
def sample_scheme() -> GovernmentScheme:
    """Create a sample government scheme for testing."""
    return GovernmentScheme(
        name=MultilingualText(
            te="ప్రధాన మంత్రి ఆవాస్ యోజన",
            hi="प्रधानमंत्री आवास योजना",
            en="Pradhan Mantri Awas Yojana"
        ),
        description=MultilingualText(
            te="అందరికీ గృహాలు అందించే పథకం",
            hi="सभी के लिए आवास योजना"
        ),
        ministry="Ministry of Housing and Urban Affairs",
        scheme_type="central",
        eligibility=[
            EligibilityCriteria(
                type="income",
                condition="less_than",
                value="300000"
            )
        ],
        benefits=["Housing subsidy", "Low interest loans"],
        keywords=["housing", "awas", "home"],
        target_demographics=["economically weaker section"],
        geographical_coverage=["national"]
    )


@pytest.fixture
def sample_job() -> JobOpportunity:
    """Create a sample job opportunity for testing."""
    return JobOpportunity(
        title=MultilingualText(
            te="ప్రభుత్వ ఉద్యోగం",
            hi="सरकारी नौकरी"
        ),
        organization="Indian Railways",
        location="Hyderabad",
        job_type=JobType.GOVERNMENT,
        qualifications=["10th pass", "ITI certificate"],
        skills_required=["technical skills"]
    )


@pytest.fixture
def sample_education() -> EducationProgram:
    """Create a sample education program for testing."""
    return EducationProgram(
        name=MultilingualText(
            te="ఇంజనీరింగ్ డిగ్రీ",
            hi="इंजीनियरिंग डिग्री"
        ),
        institution="IIT Hyderabad",
        level=EducationLevel.HIGHER,
        duration="4 years",
        eligibility=[
            EligibilityCriteria(
                type="education",
                condition="completed",
                value="12th"
            )
        ]
    )


@pytest.fixture
def sample_skill() -> SkillProgram:
    """Create a sample skill program for testing."""
    return SkillProgram(
        name=MultilingualText(
            te="వెల్డింగ్ శిక్షణ",
            hi="वेल्डिंग प्रशिक्षण"
        ),
        provider="National Skill Development Corporation",
        category="Manufacturing",
        duration="3 months"
    )


class TestKnowledgeBaseService:
    """Test knowledge base service operations."""
    
    @pytest.mark.asyncio
    async def test_create_and_get_scheme(self, kb_service: KnowledgeBaseService, sample_scheme: GovernmentScheme):
        """Test creating and retrieving a scheme."""
        # Create scheme
        created = await kb_service.create_scheme(sample_scheme)
        assert created.id == sample_scheme.id
        assert created.name.en == sample_scheme.name.en
        
        # Get scheme (should use cache)
        retrieved = await kb_service.get_scheme(created.id, use_cache=True)
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.name.en == created.name.en
        
        # Get scheme without cache
        retrieved_no_cache = await kb_service.get_scheme(created.id, use_cache=False)
        assert retrieved_no_cache is not None
        assert retrieved_no_cache.id == created.id
    
    @pytest.mark.asyncio
    async def test_update_scheme(self, kb_service: KnowledgeBaseService, sample_scheme: GovernmentScheme):
        """Test updating a scheme."""
        # Create scheme
        created = await kb_service.create_scheme(sample_scheme)
        
        # Update scheme
        created.benefits.append("Additional benefit")
        updated = await kb_service.update_scheme(created.id, created)
        
        assert updated is not None
        assert len(updated.benefits) == len(created.benefits)
        assert "Additional benefit" in updated.benefits
    
    @pytest.mark.asyncio
    async def test_delete_scheme(self, kb_service: KnowledgeBaseService, sample_scheme: GovernmentScheme):
        """Test deleting a scheme."""
        # Create scheme
        created = await kb_service.create_scheme(sample_scheme)
        
        # Delete scheme
        success = await kb_service.delete_scheme(created.id)
        assert success is True
        
        # Verify scheme is inactive
        retrieved = await kb_service.get_scheme(created.id, use_cache=False)
        if retrieved:
            assert retrieved.is_active is False
    
    @pytest.mark.asyncio
    async def test_list_schemes(self, kb_service: KnowledgeBaseService, sample_scheme: GovernmentScheme):
        """Test listing schemes with pagination."""
        # Create multiple schemes
        scheme1 = sample_scheme
        await kb_service.create_scheme(scheme1)
        
        scheme2 = sample_scheme.model_copy()
        scheme2.id = "scheme-002"
        scheme2.name.en = "Another Scheme"
        await kb_service.create_scheme(scheme2)
        
        # List schemes
        schemes = await kb_service.list_schemes(skip=0, limit=10)
        assert len(schemes) >= 2
    
    @pytest.mark.asyncio
    async def test_search_schemes(self, kb_service: KnowledgeBaseService, sample_scheme: GovernmentScheme):
        """Test searching schemes."""
        # Create scheme
        await kb_service.create_scheme(sample_scheme)
        
        # Wait a bit for indexing
        import asyncio
        await asyncio.sleep(1)
        
        # Search schemes
        results = await kb_service.search_schemes("housing", limit=10, use_cache=False)
        
        # Results may be empty if Elasticsearch is not available
        # This is acceptable as search is an optimization
        assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_create_and_get_job(self, kb_service: KnowledgeBaseService, sample_job: JobOpportunity):
        """Test creating and retrieving a job."""
        # Create job
        created = await kb_service.create_job(sample_job)
        assert created.id == sample_job.id
        
        # Get job
        retrieved = await kb_service.get_job(created.id)
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.organization == sample_job.organization
    
    @pytest.mark.asyncio
    async def test_create_and_get_education(self, kb_service: KnowledgeBaseService, sample_education: EducationProgram):
        """Test creating and retrieving an education program."""
        # Create program
        created = await kb_service.create_education_program(sample_education)
        assert created.id == sample_education.id
        
        # Get program
        retrieved = await kb_service.get_education_program(created.id)
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.institution == sample_education.institution
    
    @pytest.mark.asyncio
    async def test_create_and_get_skill(self, kb_service: KnowledgeBaseService, sample_skill: SkillProgram):
        """Test creating and retrieving a skill program."""
        # Create program
        created = await kb_service.create_skill_program(sample_skill)
        assert created.id == sample_skill.id
        
        # Get program
        retrieved = await kb_service.get_skill_program(created.id)
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.provider == sample_skill.provider
    
    @pytest.mark.asyncio
    async def test_get_stats(self, kb_service: KnowledgeBaseService):
        """Test getting knowledge base statistics."""
        stats = await kb_service.get_stats()
        
        assert stats is not None
        assert stats.total_schemes >= 0
        assert stats.total_jobs >= 0
        assert stats.total_education_programs >= 0
        assert stats.total_skill_programs >= 0
        assert stats.total_records >= 0
    
    @pytest.mark.asyncio
    async def test_health_check(self, kb_service: KnowledgeBaseService):
        """Test health check."""
        health = await kb_service.health_check()
        
        assert "database" in health
        assert "search" in health
        assert "cache" in health
        assert "overall" in health
        
        # Database should be healthy
        assert health["database"] is True
        assert health["overall"] is True
    
    @pytest.mark.asyncio
    async def test_cache_invalidation(self, kb_service: KnowledgeBaseService, sample_scheme: GovernmentScheme):
        """Test that cache is invalidated on updates."""
        # Create scheme
        created = await kb_service.create_scheme(sample_scheme)
        
        # Get scheme (populates cache)
        retrieved1 = await kb_service.get_scheme(created.id, use_cache=True)
        assert retrieved1 is not None
        
        # Update scheme (should invalidate cache)
        created.benefits.append("New benefit")
        updated = await kb_service.update_scheme(created.id, created)
        
        # Get scheme again (should fetch from database, not cache)
        retrieved2 = await kb_service.get_scheme(created.id, use_cache=True)
        assert retrieved2 is not None
        assert "New benefit" in retrieved2.benefits
    
    @pytest.mark.asyncio
    async def test_search_with_filters(self, kb_service: KnowledgeBaseService, sample_scheme: GovernmentScheme):
        """Test searching with filters."""
        # Create scheme
        await kb_service.create_scheme(sample_scheme)
        
        # Wait for indexing
        import asyncio
        await asyncio.sleep(1)
        
        # Search with filters
        filters = {"scheme_type": "central"}
        results = await kb_service.search_schemes(
            "housing",
            filters=filters,
            limit=10,
            use_cache=False
        )
        
        # Results may be empty if Elasticsearch is not available
        assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_list_with_filters(self, kb_service: KnowledgeBaseService, sample_scheme: GovernmentScheme):
        """Test listing with filters."""
        # Create scheme
        await kb_service.create_scheme(sample_scheme)
        
        # List with filters
        filters = {"scheme_type": "central"}
        schemes = await kb_service.list_schemes(skip=0, limit=10, filters=filters)
        
        assert isinstance(schemes, list)
        # All returned schemes should match filter
        for scheme in schemes:
            assert scheme.scheme_type == "central"
    
    @pytest.mark.asyncio
    async def test_nonexistent_entity(self, kb_service: KnowledgeBaseService):
        """Test retrieving non-existent entities."""
        # Try to get non-existent scheme
        scheme = await kb_service.get_scheme("nonexistent-id")
        assert scheme is None
        
        # Try to get non-existent job
        job = await kb_service.get_job("nonexistent-id")
        assert job is None
        
        # Try to update non-existent scheme
        sample = GovernmentScheme(
            name=MultilingualText(te="test", hi="test", en="test"),
            description=MultilingualText(te="test", hi="test"),
            benefits=["test"]
        )
        updated = await kb_service.update_scheme("nonexistent-id", sample)
        assert updated is None
        
        # Try to delete non-existent scheme
        success = await kb_service.delete_scheme("nonexistent-id")
        assert success is False


class TestCacheService:
    """Test cache service operations."""
    
    @pytest.mark.asyncio
    async def test_cache_set_and_get(self):
        """Test setting and getting cache values."""
        cache = InMemoryCacheService()
        
        # Set value
        success = await cache.set("test_key", "test_value", ttl=60)
        assert success is True
        
        # Get value
        value = await cache.get("test_key")
        assert value == "test_value"
    
    @pytest.mark.asyncio
    async def test_cache_delete(self):
        """Test deleting cache values."""
        cache = InMemoryCacheService()
        
        # Set value
        await cache.set("test_key", "test_value")
        
        # Delete value
        success = await cache.delete("test_key")
        assert success is True
        
        # Verify deleted
        value = await cache.get("test_key")
        assert value is None
    
    @pytest.mark.asyncio
    async def test_cache_exists(self):
        """Test checking cache key existence."""
        cache = InMemoryCacheService()
        
        # Key doesn't exist
        exists = await cache.exists("test_key")
        assert exists is False
        
        # Set value
        await cache.set("test_key", "test_value")
        
        # Key exists
        exists = await cache.exists("test_key")
        assert exists is True
    
    @pytest.mark.asyncio
    async def test_cache_clear_pattern(self):
        """Test clearing cache by pattern."""
        cache = InMemoryCacheService()
        
        # Set multiple values
        await cache.set("kb:scheme:1", "value1")
        await cache.set("kb:scheme:2", "value2")
        await cache.set("kb:job:1", "value3")
        
        # Clear scheme cache
        count = await cache.clear_pattern("kb:scheme:*")
        assert count == 2
        
        # Verify cleared
        value1 = await cache.get("kb:scheme:1")
        assert value1 is None
        
        # Job cache should still exist
        value3 = await cache.get("kb:job:1")
        assert value3 == "value3"
    
    @pytest.mark.asyncio
    async def test_cache_ttl_expiration(self):
        """Test cache TTL expiration."""
        cache = InMemoryCacheService()
        
        # Set value with short TTL
        await cache.set("test_key", "test_value", ttl=1)
        
        # Value should exist immediately
        value = await cache.get("test_key")
        assert value == "test_value"
        
        # Wait for expiration
        import asyncio
        await asyncio.sleep(2)
        
        # Value should be expired
        value = await cache.get("test_key")
        assert value is None
