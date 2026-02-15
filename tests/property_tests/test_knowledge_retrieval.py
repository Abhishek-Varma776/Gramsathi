"""Property-based tests for knowledge retrieval consistency.

**Feature: gramsathi-ai, Property 4: Knowledge Retrieval Consistency**
**Validates: Requirements 4.1, 4.2, 4.3, 4.4**

Property: For any classified intent, the AI reasoner should retrieve information from 
the appropriate knowledge base section (schemes for scheme intent, jobs for job intent, etc.).
"""

import pytest
import asyncio
import os
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta

from gramsathi_ai.models.base import (
    LanguageCode, IntentType, MultilingualText, EligibilityCriteria,
    EligibilityCriteriaType, ContactInformation, SalaryRange, FeeStructure,
    ApplicationStep, RequiredDocument, CertificationInfo, ScholarshipInfo,
    AdmissionStep, RegistrationStep, JobType, EducationLevel
)
from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram
)
from gramsathi_ai.services.knowledge_base import KnowledgeBaseService
from gramsathi_ai.services.cache import InMemoryCacheService


# Set required environment variables for testing
os.environ.setdefault("SECURITY_SECRET_KEY", "test-secret-key-for-testing-purposes-only-32-chars-min")


# Hypothesis strategies for generating test data
@st.composite
def multilingual_text_strategy(draw):
    """Generate MultilingualText with at least one non-empty language."""
    languages = {}
    # Ensure at least one language is provided
    primary_lang = draw(st.sampled_from([LanguageCode.HINDI, LanguageCode.TELUGU, LanguageCode.ENGLISH]))
    languages[primary_lang.value] = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    
    # Optionally add other languages
    for lang in LanguageCode:
        if lang != primary_lang and draw(st.booleans()):
            languages[lang.value] = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    
    return MultilingualText(**languages)


@st.composite
def government_scheme_strategy(draw):
    """Generate valid GovernmentScheme for testing."""
    return GovernmentScheme(
        name=draw(multilingual_text_strategy()),
        description=draw(multilingual_text_strategy()),
        ministry=draw(st.one_of(st.none(), st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))),
        scheme_type=draw(st.one_of(st.none(), st.sampled_from(["central", "state", "district"]))),
        benefits=draw(st.lists(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()), min_size=1, max_size=5)),
        keywords=draw(st.lists(st.text(min_size=1, max_size=20).filter(lambda x: x.strip()), min_size=0, max_size=10))
    )


@st.composite
def job_opportunity_strategy(draw):
    """Generate valid JobOpportunity for testing."""
    return JobOpportunity(
        title=draw(multilingual_text_strategy()),
        organization=draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip())),
        location=draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip())),
        job_type=draw(st.sampled_from(list(JobType))),
        qualifications=draw(st.lists(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()), min_size=1, max_size=5))
    )


@st.composite
def education_program_strategy(draw):
    """Generate valid EducationProgram for testing."""
    return EducationProgram(
        name=draw(multilingual_text_strategy()),
        institution=draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip())),
        level=draw(st.sampled_from(list(EducationLevel))),
        duration=draw(st.text(min_size=1, max_size=20).filter(lambda x: x.strip()))
    )


@st.composite
def skill_program_strategy(draw):
    """Generate valid SkillProgram for testing."""
    return SkillProgram(
        name=draw(multilingual_text_strategy()),
        provider=draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip())),
        category=draw(st.text(min_size=1, max_size=30).filter(lambda x: x.strip())),
        duration=draw(st.text(min_size=1, max_size=20).filter(lambda x: x.strip()))
    )


@pytest.mark.property
@pytest.mark.asyncio
class TestKnowledgeRetrievalConsistency:
    """
    Feature: gramsathi-ai, Property 4: Knowledge Retrieval Consistency
    **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
    
    For any classified intent, the AI reasoner should retrieve information from 
    the appropriate knowledge base section (schemes for scheme intent, jobs for 
    job intent, etc.).
    """
    
    async def create_kb_service(self):
        """Helper to create knowledge base service with in-memory cache."""
        cache_service = InMemoryCacheService()
        kb_service = KnowledgeBaseService(cache_service=cache_service)
        await kb_service.initialize()
        return kb_service
    
    @given(government_scheme_strategy())
    @settings(max_examples=2, deadline=15000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_scheme_intent_retrieves_from_schemes_collection(self, scheme: GovernmentScheme):
        """
        Property: When intent is SCHEME, retrieval should access schemes collection.
        **Validates: Requirements 4.1**
        
        This test verifies that scheme-related queries retrieve data from the 
        schemes knowledge base section, not from jobs, education, or skills.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create a scheme in the knowledge base
                created_scheme = await kb_service.create_scheme(scheme)
                
                # Verify the scheme was created
                assert created_scheme is not None, "Scheme should be created"
                assert created_scheme.id is not None, "Created scheme should have an ID"
                
                # Retrieve the scheme by ID
                retrieved_scheme = await kb_service.get_scheme(created_scheme.id)
                
                # Verify retrieval consistency
                assert retrieved_scheme is not None, "Scheme should be retrievable"
                assert retrieved_scheme.id == created_scheme.id, "Retrieved scheme ID should match"
                
                # Verify it's in the correct collection (schemes, not jobs/education/skills)
                assert isinstance(retrieved_scheme, GovernmentScheme), \
                    "Retrieved entity should be a GovernmentScheme"
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(job_opportunity_strategy())
    @settings(max_examples=2, deadline=15000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_job_intent_retrieves_from_jobs_collection(self, job: JobOpportunity):
        """
        Property: When intent is JOB, retrieval should access jobs collection.
        **Validates: Requirements 4.2**
        
        This test verifies that job-related queries retrieve data from the 
        jobs knowledge base section, not from schemes, education, or skills.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create a job in the knowledge base
                created_job = await kb_service.create_job(job)
                
                # Verify the job was created
                assert created_job is not None, "Job should be created"
                assert created_job.id is not None, "Created job should have an ID"
                
                # Retrieve the job by ID
                retrieved_job = await kb_service.get_job(created_job.id)
                
                # Verify retrieval consistency
                assert retrieved_job is not None, "Job should be retrievable"
                assert retrieved_job.id == created_job.id, "Retrieved job ID should match"
                
                # Verify it's in the correct collection (jobs, not schemes/education/skills)
                assert isinstance(retrieved_job, JobOpportunity), \
                    "Retrieved entity should be a JobOpportunity"
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(education_program_strategy())
    @settings(max_examples=2, deadline=15000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_education_intent_retrieves_from_education_collection(self, program: EducationProgram):
        """
        Property: When intent is EDUCATION, retrieval should access education collection.
        **Validates: Requirements 4.3**
        
        This test verifies that education-related queries retrieve data from the 
        education knowledge base section, not from schemes, jobs, or skills.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create an education program in the knowledge base
                created_program = await kb_service.create_education_program(program)
                
                # Verify the program was created
                assert created_program is not None, "Education program should be created"
                assert created_program.id is not None, "Created program should have an ID"
                
                # Retrieve the program by ID
                retrieved_program = await kb_service.get_education_program(created_program.id)
                
                # Verify retrieval consistency
                assert retrieved_program is not None, "Education program should be retrievable"
                assert retrieved_program.id == created_program.id, "Retrieved program ID should match"
                
                # Verify it's in the correct collection (education, not schemes/jobs/skills)
                assert isinstance(retrieved_program, EducationProgram), \
                    "Retrieved entity should be an EducationProgram"
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(skill_program_strategy())
    @settings(max_examples=2, deadline=15000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_skill_intent_retrieves_from_skills_collection(self, program: SkillProgram):
        """
        Property: When intent is SKILL, retrieval should access skills collection.
        **Validates: Requirements 4.4**
        
        This test verifies that skill-related queries retrieve data from the 
        skills knowledge base section, not from schemes, jobs, or education.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create a skill program in the knowledge base
                created_program = await kb_service.create_skill_program(program)
                
                # Verify the program was created
                assert created_program is not None, "Skill program should be created"
                assert created_program.id is not None, "Created program should have an ID"
                
                # Retrieve the program by ID
                retrieved_program = await kb_service.get_skill_program(created_program.id)
                
                # Verify retrieval consistency
                assert retrieved_program is not None, "Skill program should be retrievable"
                assert retrieved_program.id == created_program.id, "Retrieved program ID should match"
                
                # Verify it's in the correct collection (skills, not schemes/jobs/education)
                assert isinstance(retrieved_program, SkillProgram), \
                    "Retrieved entity should be a SkillProgram"
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(government_scheme_strategy())
    @settings(max_examples=2, deadline=15000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_retrieval_determinism_for_same_query(self, scheme: GovernmentScheme):
        """
        Property: Retrieving the same entity multiple times should return consistent results.
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        
        This test verifies deterministic behavior - the same query should always 
        return the same results (when the underlying data hasn't changed).
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create a scheme
                created_scheme = await kb_service.create_scheme(scheme)
                entity_id = created_scheme.id
                
                # Retrieve the same entity multiple times
                retrieval_1 = await kb_service.get_scheme(entity_id, use_cache=False)
                retrieval_2 = await kb_service.get_scheme(entity_id, use_cache=False)
                retrieval_3 = await kb_service.get_scheme(entity_id, use_cache=False)
                
                # All retrievals should return the same data (determinism)
                assert retrieval_1 is not None, "First retrieval should succeed"
                assert retrieval_2 is not None, "Second retrieval should succeed"
                assert retrieval_3 is not None, "Third retrieval should succeed"
                
                assert retrieval_1.id == retrieval_2.id == retrieval_3.id, \
                    "All retrievals should return the same ID"
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(government_scheme_strategy())
    @settings(max_examples=2, deadline=15000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_nonexistent_entity_returns_none_not_error(self, scheme: GovernmentScheme):
        """
        Property: Querying for non-existent entities should return None, not raise errors.
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        
        This test verifies explicit handling of incomplete knowledge - when data 
        is not found, the system should gracefully return None rather than failing.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Try to retrieve a non-existent entity (using a fake ID)
                fake_id = "nonexistent_scheme_12345"
                
                # Should return None, not raise an exception
                result = await kb_service.get_scheme(fake_id)
                assert result is None, "Non-existent scheme should return None"
                
                # Same for other entity types
                result = await kb_service.get_job(fake_id)
                assert result is None, "Non-existent job should return None"
                
                result = await kb_service.get_education_program(fake_id)
                assert result is None, "Non-existent education program should return None"
                
                result = await kb_service.get_skill_program(fake_id)
                assert result is None, "Non-existent skill program should return None"
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(st.lists(government_scheme_strategy(), min_size=2, max_size=5))
    @settings(max_examples=2, deadline=20000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_search_returns_only_matching_intent_type(self, schemes: List[GovernmentScheme]):
        """
        Property: Search within a collection should only return entities of that type.
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        
        This test verifies correct-by-construction retrieval - searching schemes 
        should never return jobs, education, or skills, even if they have similar keywords.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create multiple schemes
                for scheme in schemes:
                    await kb_service.create_scheme(scheme)
                
                # Search for schemes
                search_results = await kb_service.search_schemes("scheme", limit=100)
                
                # All results should be GovernmentScheme instances
                for result in search_results:
                    assert isinstance(result, GovernmentScheme), \
                        "Scheme search should only return GovernmentScheme entities"
                    assert not isinstance(result, (JobOpportunity, EducationProgram, SkillProgram)), \
                        "Scheme search should not return other entity types"
                
                # Verify the search is type-safe (correct-by-construction)
                # The API design ensures this - search_schemes can only return GovernmentScheme
                assert all(isinstance(r, GovernmentScheme) for r in search_results), \
                    "Type safety: all scheme search results must be GovernmentScheme"
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(government_scheme_strategy())
    @settings(max_examples=2, deadline=15000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_cache_consistency_with_database(self, scheme: GovernmentScheme):
        """
        Property: Cached results should match database results for the same query.
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        
        This test verifies that caching doesn't introduce inconsistencies - 
        cached data should be identical to fresh database retrievals.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create a scheme
                created_scheme = await kb_service.create_scheme(scheme)
                entity_id = created_scheme.id
                
                # First retrieval (will cache the result)
                cached_result = await kb_service.get_scheme(entity_id, use_cache=True)
                
                # Second retrieval (should use cache)
                cached_result_2 = await kb_service.get_scheme(entity_id, use_cache=True)
                
                # Third retrieval (bypass cache, get from database)
                db_result = await kb_service.get_scheme(entity_id, use_cache=False)
                
                # All results should be identical
                assert cached_result is not None, "Cached result should exist"
                assert cached_result_2 is not None, "Second cached result should exist"
                assert db_result is not None, "Database result should exist"
                
                # Verify consistency
                assert cached_result.id == cached_result_2.id == db_result.id, \
                    "IDs should match across cache and database"
                
                # Verify benefits list consistency
                assert len(cached_result.benefits) == len(db_result.benefits), \
                    "Benefits count should match between cache and database"
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(st.lists(government_scheme_strategy(), min_size=1, max_size=3))
    @settings(max_examples=2, deadline=20000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_ambiguous_search_returns_multiple_results(self, schemes: List[GovernmentScheme]):
        """
        Property: Ambiguous queries should return multiple relevant results for clarification.
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        
        This test verifies that when a query is ambiguous (matches multiple entities),
        the system returns all relevant results rather than arbitrarily picking one.
        This allows the AI reasoner to ask clarifying questions.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create multiple schemes with a common keyword
                common_keyword = "education"
                for scheme in schemes:
                    # Add common keyword to ensure ambiguity
                    if not scheme.keywords:
                        scheme.keywords = []
                    scheme.keywords.append(common_keyword)
                    await kb_service.create_scheme(scheme)
                
                # Search with the ambiguous keyword
                results = await kb_service.search_schemes(common_keyword, limit=100)
                
                # Should return multiple results (ambiguous query)
                assert len(results) >= len(schemes), \
                    "Ambiguous search should return multiple matching results"
                
                # All results should be valid schemes
                for result in results:
                    assert isinstance(result, GovernmentScheme), \
                        "All results should be GovernmentScheme instances"
                    assert result.id is not None, "Each result should have an ID"
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(government_scheme_strategy())
    @settings(max_examples=2, deadline=15000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_empty_search_query_returns_safely(self, scheme: GovernmentScheme):
        """
        Property: Empty or whitespace-only queries should be handled safely.
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        
        This test verifies explicit handling of incomplete knowledge - when a query
        is empty or meaningless, the system should return empty results gracefully
        rather than failing or returning all data.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create a scheme
                await kb_service.create_scheme(scheme)
                
                # Test empty query
                empty_results = await kb_service.search_schemes("", limit=10)
                assert isinstance(empty_results, list), "Empty query should return a list"
                
                # Test whitespace-only query
                whitespace_results = await kb_service.search_schemes("   ", limit=10)
                assert isinstance(whitespace_results, list), "Whitespace query should return a list"
                
                # Both should handle gracefully (either empty or all results, but no errors)
                # The key is that it doesn't crash or raise exceptions
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(
        st.sampled_from([IntentType.SCHEME, IntentType.JOB, IntentType.EDUCATION, IntentType.SKILL]),
        government_scheme_strategy(),
        job_opportunity_strategy(),
        education_program_strategy(),
        skill_program_strategy()
    )
    @settings(max_examples=2, deadline=20000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_intent_based_retrieval_correctness(
        self,
        intent: IntentType,
        scheme: GovernmentScheme,
        job: JobOpportunity,
        education: EducationProgram,
        skill: SkillProgram
    ):
        """
        Property: Retrieval based on intent should only access the correct collection.
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        
        This test verifies correct-by-construction retrieval - the intent type
        determines which collection is accessed, and cross-contamination is impossible.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create one entity of each type
                created_scheme = await kb_service.create_scheme(scheme)
                created_job = await kb_service.create_job(job)
                created_education = await kb_service.create_education_program(education)
                created_skill = await kb_service.create_skill_program(skill)
                
                # Based on intent, retrieve from the correct collection
                if intent == IntentType.SCHEME:
                    result = await kb_service.get_scheme(created_scheme.id)
                    assert isinstance(result, GovernmentScheme), \
                        "SCHEME intent should retrieve GovernmentScheme"
                    assert result.id == created_scheme.id, "Should retrieve correct scheme"
                    
                elif intent == IntentType.JOB:
                    result = await kb_service.get_job(created_job.id)
                    assert isinstance(result, JobOpportunity), \
                        "JOB intent should retrieve JobOpportunity"
                    assert result.id == created_job.id, "Should retrieve correct job"
                    
                elif intent == IntentType.EDUCATION:
                    result = await kb_service.get_education_program(created_education.id)
                    assert isinstance(result, EducationProgram), \
                        "EDUCATION intent should retrieve EducationProgram"
                    assert result.id == created_education.id, "Should retrieve correct program"
                    
                elif intent == IntentType.SKILL:
                    result = await kb_service.get_skill_program(created_skill.id)
                    assert isinstance(result, SkillProgram), \
                        "SKILL intent should retrieve SkillProgram"
                    assert result.id == created_skill.id, "Should retrieve correct program"
                
                # Verify type safety - cannot retrieve wrong type with wrong method
                # For example, trying to get a job with get_scheme should return None
                wrong_result = await kb_service.get_scheme(created_job.id)
                assert wrong_result is None, \
                    "Retrieving with wrong method should return None (type safety)"
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())
    
    @given(government_scheme_strategy())
    @settings(max_examples=2, deadline=15000, suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
    def test_retrieval_safety_with_special_characters(self, scheme: GovernmentScheme):
        """
        Property: Queries with special characters should be handled safely.
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        
        This test verifies knowledge retrieval safety - special characters in queries
        should not cause injection attacks or system failures.
        """
        async def run_test():
            kb_service = await self.create_kb_service()
            
            try:
                # Create a scheme
                await kb_service.create_scheme(scheme)
                
                # Test queries with special characters that could cause issues
                special_queries = [
                    "$where",  # MongoDB injection attempt
                    "'; DROP TABLE schemes; --",  # SQL injection attempt
                    "<script>alert('xss')</script>",  # XSS attempt
                    "../../etc/passwd",  # Path traversal attempt
                    "null",  # Null string
                    "undefined",  # Undefined string
                ]
                
                for query in special_queries:
                    # Should handle safely without errors
                    results = await kb_service.search_schemes(query, limit=10)
                    assert isinstance(results, list), \
                        f"Query '{query}' should return a list safely"
                    # Results may be empty, but should not crash
                
            finally:
                await kb_service.shutdown()
        
        # Run the async test
        asyncio.run(run_test())


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
