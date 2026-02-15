"""Knowledge base service integrating database, search, and cache."""

import logging
from typing import List, Optional, Dict, Any, Union
from datetime import datetime

from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram,
    KnowledgeBaseStats
)
from gramsathi_ai.services.database import get_database_service, DatabaseService
from gramsathi_ai.services.search import get_search_service, SearchService
from gramsathi_ai.services.cache import create_cache_service, CacheService
from gramsathi_ai.core.config import get_config

logger = logging.getLogger(__name__)


class KnowledgeBaseService:
    """
    Knowledge base service providing unified access to schemes, jobs, education, and skills.
    
    Integrates:
    - MongoDB for persistent storage
    - Elasticsearch for full-text search
    - Redis for caching frequently accessed data
    """
    
    def __init__(
        self,
        db_service: Optional[DatabaseService] = None,
        search_service: Optional[SearchService] = None,
        cache_service: Optional[CacheService] = None
    ):
        """Initialize knowledge base service."""
        self.config = get_config()
        self.db = db_service or get_database_service()
        self.search = search_service or get_search_service()
        self.cache = cache_service or create_cache_service()
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize all services."""
        if self._initialized:
            logger.info("Knowledge base service already initialized")
            return
        
        try:
            # Connect to database
            await self.db.connect()
            
            # Connect to search service
            await self.search.connect()
            
            self._initialized = True
            logger.info("Knowledge base service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize knowledge base service: {e}")
            raise
    
    async def shutdown(self) -> None:
        """Shutdown all services."""
        try:
            await self.db.disconnect()
            await self.search.disconnect()
            if hasattr(self.cache, 'close'):
                await self.cache.close()
            
            self._initialized = False
            logger.info("Knowledge base service shut down")
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
    
    def _get_cache_key(self, entity_type: str, entity_id: str) -> str:
        """Generate cache key for entity."""
        return f"kb:{entity_type}:{entity_id}"
    
    def _get_search_cache_key(self, entity_type: str, query: str, filters: Optional[Dict] = None) -> str:
        """Generate cache key for search results."""
        filter_str = str(sorted(filters.items())) if filters else ""
        return f"kb:search:{entity_type}:{query}:{filter_str}"
    
    # Government Schemes
    
    async def create_scheme(self, scheme: GovernmentScheme) -> GovernmentScheme:
        """Create a new government scheme."""
        try:
            # Create in database
            created_scheme = await self.db.create_scheme(scheme)
            
            # Index in search
            await self.search.index_scheme(created_scheme)
            
            # Cache the result
            cache_key = self._get_cache_key("scheme", created_scheme.id)
            await self.cache.set(
                cache_key,
                created_scheme.model_dump(mode='json'),
                ttl=self.config.database.cache_ttl
            )
            
            logger.info(f"Created scheme: {created_scheme.id}")
            return created_scheme
        except Exception as e:
            logger.error(f"Failed to create scheme: {e}")
            raise
    
    async def get_scheme(self, scheme_id: str, use_cache: bool = True) -> Optional[GovernmentScheme]:
        """Get a government scheme by ID."""
        try:
            # Try cache first
            if use_cache:
                cache_key = self._get_cache_key("scheme", scheme_id)
                cached_data = await self.cache.get(cache_key)
                if cached_data:
                    logger.debug(f"Cache hit for scheme: {scheme_id}")
                    return GovernmentScheme(**cached_data)
            
            # Get from database
            scheme = await self.db.get_scheme(scheme_id)
            
            # Cache the result
            if scheme and use_cache:
                cache_key = self._get_cache_key("scheme", scheme_id)
                await self.cache.set(
                    cache_key,
                    scheme.model_dump(mode='json'),
                    ttl=self.config.database.cache_ttl
                )
            
            return scheme
        except Exception as e:
            logger.error(f"Failed to get scheme {scheme_id}: {e}")
            raise
    
    async def update_scheme(self, scheme_id: str, scheme: GovernmentScheme) -> Optional[GovernmentScheme]:
        """Update a government scheme."""
        try:
            # Update in database
            updated_scheme = await self.db.update_scheme(scheme_id, scheme)
            
            if updated_scheme:
                # Update search index
                await self.search.index_scheme(updated_scheme)
                
                # Invalidate cache
                cache_key = self._get_cache_key("scheme", scheme_id)
                await self.cache.delete(cache_key)
                
                # Clear search cache for schemes
                await self.cache.clear_pattern("kb:search:scheme:*")
                
                logger.info(f"Updated scheme: {scheme_id}")
            
            return updated_scheme
        except Exception as e:
            logger.error(f"Failed to update scheme {scheme_id}: {e}")
            raise
    
    async def delete_scheme(self, scheme_id: str) -> bool:
        """Delete a government scheme (soft delete)."""
        try:
            # Soft delete in database
            success = await self.db.delete_scheme(scheme_id)
            
            if success:
                # Remove from search index
                await self.search.delete_document("schemes", scheme_id)
                
                # Invalidate cache
                cache_key = self._get_cache_key("scheme", scheme_id)
                await self.cache.delete(cache_key)
                
                # Clear search cache
                await self.cache.clear_pattern("kb:search:scheme:*")
                
                logger.info(f"Deleted scheme: {scheme_id}")
            
            return success
        except Exception as e:
            logger.error(f"Failed to delete scheme {scheme_id}: {e}")
            raise
    
    async def list_schemes(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[GovernmentScheme]:
        """List government schemes with pagination."""
        try:
            return await self.db.list_schemes(skip=skip, limit=limit, filters=filters)
        except Exception as e:
            logger.error(f"Failed to list schemes: {e}")
            raise
    
    async def search_schemes(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10,
        use_cache: bool = True
    ) -> List[GovernmentScheme]:
        """Search government schemes with caching."""
        try:
            # Try cache first
            if use_cache:
                cache_key = self._get_search_cache_key("scheme", query, filters)
                cached_results = await self.cache.get(cache_key)
                if cached_results:
                    logger.debug(f"Cache hit for scheme search: {query}")
                    return [GovernmentScheme(**item) for item in cached_results]
            
            # Search using Elasticsearch
            results = await self.search.search_schemes(query, filters, limit)
            
            # Convert to models
            schemes = [GovernmentScheme(**result) for result in results]
            
            # Cache the results
            if use_cache and schemes:
                cache_key = self._get_search_cache_key("scheme", query, filters)
                await self.cache.set(
                    cache_key,
                    [s.model_dump(mode='json') for s in schemes],
                    ttl=self.config.database.cache_ttl // 2  # Shorter TTL for search results
                )
            
            return schemes
        except Exception as e:
            logger.error(f"Failed to search schemes: {e}")
            # Fallback to database search
            return await self.db.search_schemes(query, limit)
    
    # Job Opportunities
    
    async def create_job(self, job: JobOpportunity) -> JobOpportunity:
        """Create a new job opportunity."""
        try:
            created_job = await self.db.create_job(job)
            await self.search.index_job(created_job)
            
            cache_key = self._get_cache_key("job", created_job.id)
            await self.cache.set(
                cache_key,
                created_job.model_dump(mode='json'),
                ttl=self.config.database.cache_ttl
            )
            
            logger.info(f"Created job: {created_job.id}")
            return created_job
        except Exception as e:
            logger.error(f"Failed to create job: {e}")
            raise
    
    async def get_job(self, job_id: str, use_cache: bool = True) -> Optional[JobOpportunity]:
        """Get a job opportunity by ID."""
        try:
            if use_cache:
                cache_key = self._get_cache_key("job", job_id)
                cached_data = await self.cache.get(cache_key)
                if cached_data:
                    logger.debug(f"Cache hit for job: {job_id}")
                    return JobOpportunity(**cached_data)
            
            job = await self.db.get_job(job_id)
            
            if job and use_cache:
                cache_key = self._get_cache_key("job", job_id)
                await self.cache.set(
                    cache_key,
                    job.model_dump(mode='json'),
                    ttl=self.config.database.cache_ttl
                )
            
            return job
        except Exception as e:
            logger.error(f"Failed to get job {job_id}: {e}")
            raise
    
    async def update_job(self, job_id: str, job: JobOpportunity) -> Optional[JobOpportunity]:
        """Update a job opportunity."""
        try:
            updated_job = await self.db.update_job(job_id, job)
            
            if updated_job:
                await self.search.index_job(updated_job)
                cache_key = self._get_cache_key("job", job_id)
                await self.cache.delete(cache_key)
                await self.cache.clear_pattern("kb:search:job:*")
                logger.info(f"Updated job: {job_id}")
            
            return updated_job
        except Exception as e:
            logger.error(f"Failed to update job {job_id}: {e}")
            raise
    
    async def delete_job(self, job_id: str) -> bool:
        """Delete a job opportunity (soft delete)."""
        try:
            success = await self.db.delete_job(job_id)
            
            if success:
                await self.search.delete_document("jobs", job_id)
                cache_key = self._get_cache_key("job", job_id)
                await self.cache.delete(cache_key)
                await self.cache.clear_pattern("kb:search:job:*")
                logger.info(f"Deleted job: {job_id}")
            
            return success
        except Exception as e:
            logger.error(f"Failed to delete job {job_id}: {e}")
            raise
    
    async def list_jobs(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[JobOpportunity]:
        """List job opportunities with pagination."""
        try:
            return await self.db.list_jobs(skip=skip, limit=limit, filters=filters)
        except Exception as e:
            logger.error(f"Failed to list jobs: {e}")
            raise
    
    async def search_jobs(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10,
        use_cache: bool = True
    ) -> List[JobOpportunity]:
        """Search job opportunities with caching."""
        try:
            if use_cache:
                cache_key = self._get_search_cache_key("job", query, filters)
                cached_results = await self.cache.get(cache_key)
                if cached_results:
                    logger.debug(f"Cache hit for job search: {query}")
                    return [JobOpportunity(**item) for item in cached_results]
            
            results = await self.search.search_jobs(query, filters, limit)
            jobs = [JobOpportunity(**result) for result in results]
            
            if use_cache and jobs:
                cache_key = self._get_search_cache_key("job", query, filters)
                await self.cache.set(
                    cache_key,
                    [j.model_dump(mode='json') for j in jobs],
                    ttl=self.config.database.cache_ttl // 2
                )
            
            return jobs
        except Exception as e:
            logger.error(f"Failed to search jobs: {e}")
            return await self.db.search_jobs(query, limit)
    
    # Education Programs
    
    async def create_education_program(self, program: EducationProgram) -> EducationProgram:
        """Create a new education program."""
        try:
            created_program = await self.db.create_education_program(program)
            await self.search.index_education_program(created_program)
            
            cache_key = self._get_cache_key("education", created_program.id)
            await self.cache.set(
                cache_key,
                created_program.model_dump(mode='json'),
                ttl=self.config.database.cache_ttl
            )
            
            logger.info(f"Created education program: {created_program.id}")
            return created_program
        except Exception as e:
            logger.error(f"Failed to create education program: {e}")
            raise
    
    async def get_education_program(
        self,
        program_id: str,
        use_cache: bool = True
    ) -> Optional[EducationProgram]:
        """Get an education program by ID."""
        try:
            if use_cache:
                cache_key = self._get_cache_key("education", program_id)
                cached_data = await self.cache.get(cache_key)
                if cached_data:
                    logger.debug(f"Cache hit for education program: {program_id}")
                    return EducationProgram(**cached_data)
            
            program = await self.db.get_education_program(program_id)
            
            if program and use_cache:
                cache_key = self._get_cache_key("education", program_id)
                await self.cache.set(
                    cache_key,
                    program.model_dump(mode='json'),
                    ttl=self.config.database.cache_ttl
                )
            
            return program
        except Exception as e:
            logger.error(f"Failed to get education program {program_id}: {e}")
            raise
    
    async def update_education_program(
        self,
        program_id: str,
        program: EducationProgram
    ) -> Optional[EducationProgram]:
        """Update an education program."""
        try:
            updated_program = await self.db.update_education_program(program_id, program)
            
            if updated_program:
                await self.search.index_education_program(updated_program)
                cache_key = self._get_cache_key("education", program_id)
                await self.cache.delete(cache_key)
                await self.cache.clear_pattern("kb:search:education:*")
                logger.info(f"Updated education program: {program_id}")
            
            return updated_program
        except Exception as e:
            logger.error(f"Failed to update education program {program_id}: {e}")
            raise
    
    async def delete_education_program(self, program_id: str) -> bool:
        """Delete an education program (soft delete)."""
        try:
            success = await self.db.delete_education_program(program_id)
            
            if success:
                await self.search.delete_document("education", program_id)
                cache_key = self._get_cache_key("education", program_id)
                await self.cache.delete(cache_key)
                await self.cache.clear_pattern("kb:search:education:*")
                logger.info(f"Deleted education program: {program_id}")
            
            return success
        except Exception as e:
            logger.error(f"Failed to delete education program {program_id}: {e}")
            raise
    
    async def list_education_programs(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[EducationProgram]:
        """List education programs with pagination."""
        try:
            return await self.db.list_education_programs(skip=skip, limit=limit, filters=filters)
        except Exception as e:
            logger.error(f"Failed to list education programs: {e}")
            raise
    
    async def search_education_programs(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10,
        use_cache: bool = True
    ) -> List[EducationProgram]:
        """Search education programs with caching."""
        try:
            if use_cache:
                cache_key = self._get_search_cache_key("education", query, filters)
                cached_results = await self.cache.get(cache_key)
                if cached_results:
                    logger.debug(f"Cache hit for education search: {query}")
                    return [EducationProgram(**item) for item in cached_results]
            
            results = await self.search.search_education_programs(query, filters, limit)
            programs = [EducationProgram(**result) for result in results]
            
            if use_cache and programs:
                cache_key = self._get_search_cache_key("education", query, filters)
                await self.cache.set(
                    cache_key,
                    [p.model_dump(mode='json') for p in programs],
                    ttl=self.config.database.cache_ttl // 2
                )
            
            return programs
        except Exception as e:
            logger.error(f"Failed to search education programs: {e}")
            return await self.db.search_education_programs(query, limit)
    
    # Skill Programs
    
    async def create_skill_program(self, program: SkillProgram) -> SkillProgram:
        """Create a new skill program."""
        try:
            created_program = await self.db.create_skill_program(program)
            await self.search.index_skill_program(created_program)
            
            cache_key = self._get_cache_key("skill", created_program.id)
            await self.cache.set(
                cache_key,
                created_program.model_dump(mode='json'),
                ttl=self.config.database.cache_ttl
            )
            
            logger.info(f"Created skill program: {created_program.id}")
            return created_program
        except Exception as e:
            logger.error(f"Failed to create skill program: {e}")
            raise
    
    async def get_skill_program(
        self,
        program_id: str,
        use_cache: bool = True
    ) -> Optional[SkillProgram]:
        """Get a skill program by ID."""
        try:
            if use_cache:
                cache_key = self._get_cache_key("skill", program_id)
                cached_data = await self.cache.get(cache_key)
                if cached_data:
                    logger.debug(f"Cache hit for skill program: {program_id}")
                    return SkillProgram(**cached_data)
            
            program = await self.db.get_skill_program(program_id)
            
            if program and use_cache:
                cache_key = self._get_cache_key("skill", program_id)
                await self.cache.set(
                    cache_key,
                    program.model_dump(mode='json'),
                    ttl=self.config.database.cache_ttl
                )
            
            return program
        except Exception as e:
            logger.error(f"Failed to get skill program {program_id}: {e}")
            raise
    
    async def update_skill_program(
        self,
        program_id: str,
        program: SkillProgram
    ) -> Optional[SkillProgram]:
        """Update a skill program."""
        try:
            updated_program = await self.db.update_skill_program(program_id, program)
            
            if updated_program:
                await self.search.index_skill_program(updated_program)
                cache_key = self._get_cache_key("skill", program_id)
                await self.cache.delete(cache_key)
                await self.cache.clear_pattern("kb:search:skill:*")
                logger.info(f"Updated skill program: {program_id}")
            
            return updated_program
        except Exception as e:
            logger.error(f"Failed to update skill program {program_id}: {e}")
            raise
    
    async def delete_skill_program(self, program_id: str) -> bool:
        """Delete a skill program (soft delete)."""
        try:
            success = await self.db.delete_skill_program(program_id)
            
            if success:
                await self.search.delete_document("skills", program_id)
                cache_key = self._get_cache_key("skill", program_id)
                await self.cache.delete(cache_key)
                await self.cache.clear_pattern("kb:search:skill:*")
                logger.info(f"Deleted skill program: {program_id}")
            
            return success
        except Exception as e:
            logger.error(f"Failed to delete skill program {program_id}: {e}")
            raise
    
    async def list_skill_programs(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SkillProgram]:
        """List skill programs with pagination."""
        try:
            return await self.db.list_skill_programs(skip=skip, limit=limit, filters=filters)
        except Exception as e:
            logger.error(f"Failed to list skill programs: {e}")
            raise
    
    async def search_skill_programs(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10,
        use_cache: bool = True
    ) -> List[SkillProgram]:
        """Search skill programs with caching."""
        try:
            if use_cache:
                cache_key = self._get_search_cache_key("skill", query, filters)
                cached_results = await self.cache.get(cache_key)
                if cached_results:
                    logger.debug(f"Cache hit for skill search: {query}")
                    return [SkillProgram(**item) for item in cached_results]
            
            results = await self.search.search_skill_programs(query, filters, limit)
            programs = [SkillProgram(**result) for result in results]
            
            if use_cache and programs:
                cache_key = self._get_search_cache_key("skill", query, filters)
                await self.cache.set(
                    cache_key,
                    [p.model_dump(mode='json') for p in programs],
                    ttl=self.config.database.cache_ttl // 2
                )
            
            return programs
        except Exception as e:
            logger.error(f"Failed to search skill programs: {e}")
            return await self.db.search_skill_programs(query, limit)
    
    # Statistics and Health
    
    async def get_stats(self) -> KnowledgeBaseStats:
        """Get knowledge base statistics."""
        try:
            # Try cache first
            cache_key = "kb:stats"
            cached_stats = await self.cache.get(cache_key)
            if cached_stats:
                logger.debug("Cache hit for knowledge base stats")
                return KnowledgeBaseStats(**cached_stats)
            
            # Get from database
            stats = await self.db.get_knowledge_base_stats()
            
            # Cache for shorter duration
            await self.cache.set(
                cache_key,
                stats.model_dump(mode='json'),
                ttl=300  # 5 minutes
            )
            
            return stats
        except Exception as e:
            logger.error(f"Failed to get knowledge base stats: {e}")
            raise
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health of all services."""
        health = {
            "database": await self.db.health_check(),
            "search": await self.search.health_check(),
            "cache": True,  # Cache failures are non-critical
            "overall": False
        }
        
        # Overall health is good if database is healthy
        # Search is important but not critical
        health["overall"] = health["database"]
        
        return health


# Singleton instance
_kb_service: Optional[KnowledgeBaseService] = None


def get_knowledge_base_service() -> KnowledgeBaseService:
    """Get or create knowledge base service singleton."""
    global _kb_service
    if _kb_service is None:
        _kb_service = KnowledgeBaseService()
    return _kb_service
