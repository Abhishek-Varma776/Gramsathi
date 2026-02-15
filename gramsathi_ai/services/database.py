"""Database service for MongoDB operations."""

import logging
from typing import List, Optional, Dict, Any, Type, TypeVar
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo import IndexModel, ASCENDING, DESCENDING, TEXT
from pymongo.errors import DuplicateKeyError, PyMongoError

from gramsathi_ai.core.config import get_config
from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram,
    KnowledgeBaseStats
)
from gramsathi_ai.models.base import BaseEntity

logger = logging.getLogger(__name__)

# Type variable for generic repository operations
T = TypeVar('T', bound=BaseEntity)


class DatabaseService:
    """MongoDB database service for knowledge base management."""
    
    def __init__(self):
        """Initialize database service."""
        self.config = get_config()
        self._client: Optional[AsyncIOMotorClient] = None
        self._db: Optional[AsyncIOMotorDatabase] = None
        self._initialized = False
    
    async def connect(self) -> None:
        """Connect to MongoDB database."""
        if self._initialized:
            logger.info("Database already connected")
            return
        
        try:
            logger.info(f"Connecting to MongoDB at {self.config.database.mongodb_url}")
            self._client = AsyncIOMotorClient(
                self.config.database.mongodb_url,
                serverSelectionTimeoutMS=self.config.database.mongodb_connection_timeout
            )
            
            # Test connection
            await self._client.admin.command('ping')
            
            self._db = self._client[self.config.database.mongodb_database]
            self._initialized = True
            
            # Create indexes
            await self._create_indexes()
            
            logger.info("Successfully connected to MongoDB")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    async def disconnect(self) -> None:
        """Disconnect from MongoDB database."""
        if self._client:
            self._client.close()
            self._initialized = False
            logger.info("Disconnected from MongoDB")
    
    async def _create_indexes(self) -> None:
        """Create database indexes for efficient querying."""
        try:
            # Government Schemes indexes
            schemes_indexes = [
                IndexModel([("name.hi", TEXT), ("name.te", TEXT), ("description.hi", TEXT), ("description.te", TEXT)]),
                IndexModel([("is_active", ASCENDING)]),
                IndexModel([("scheme_type", ASCENDING)]),
                IndexModel([("keywords", ASCENDING)]),
                IndexModel([("geographical_coverage", ASCENDING)]),
                IndexModel([("created_at", DESCENDING)]),
            ]
            await self._db.schemes.create_indexes(schemes_indexes)
            
            # Job Opportunities indexes
            jobs_indexes = [
                IndexModel([("title.hi", TEXT), ("title.te", TEXT), ("organization", TEXT)]),
                IndexModel([("is_active", ASCENDING)]),
                IndexModel([("job_type", ASCENDING)]),
                IndexModel([("location", ASCENDING)]),
                IndexModel([("application_deadline", ASCENDING)]),
                IndexModel([("created_at", DESCENDING)]),
            ]
            await self._db.jobs.create_indexes(jobs_indexes)
            
            # Education Programs indexes
            education_indexes = [
                IndexModel([("name.hi", TEXT), ("name.te", TEXT), ("institution", TEXT)]),
                IndexModel([("is_active", ASCENDING)]),
                IndexModel([("level", ASCENDING)]),
                IndexModel([("institution_type", ASCENDING)]),
                IndexModel([("created_at", DESCENDING)]),
            ]
            await self._db.education.create_indexes(education_indexes)
            
            # Skill Programs indexes
            skills_indexes = [
                IndexModel([("name.hi", TEXT), ("name.te", TEXT), ("provider", TEXT)]),
                IndexModel([("is_active", ASCENDING)]),
                IndexModel([("category", ASCENDING)]),
                IndexModel([("skill_level", ASCENDING)]),
                IndexModel([("created_at", DESCENDING)]),
            ]
            await self._db.skills.create_indexes(skills_indexes)
            
            logger.info("Database indexes created successfully")
        except Exception as e:
            logger.error(f"Failed to create indexes: {e}")
            # Don't raise - indexes are optimization, not critical
    
    def _get_collection(self, collection_name: str) -> AsyncIOMotorCollection:
        """Get MongoDB collection."""
        if not self._initialized or self._db is None:
            raise RuntimeError("Database not connected. Call connect() first.")
        return self._db[collection_name]
    
    @property
    def schemes(self) -> AsyncIOMotorCollection:
        """Get schemes collection."""
        return self._get_collection("schemes")
    
    @property
    def jobs(self) -> AsyncIOMotorCollection:
        """Get jobs collection."""
        return self._get_collection("jobs")
    
    @property
    def education(self) -> AsyncIOMotorCollection:
        """Get education programs collection."""
        return self._get_collection("education")
    
    @property
    def skills(self) -> AsyncIOMotorCollection:
        """Get skill programs collection."""
        return self._get_collection("skills")
    
    @property
    def stats(self) -> AsyncIOMotorCollection:
        """Get knowledge base stats collection."""
        return self._get_collection("stats")
    
    async def create_scheme(self, scheme: GovernmentScheme) -> GovernmentScheme:
        """Create a new government scheme."""
        try:
            scheme_dict = scheme.model_dump(mode='json')
            result = await self.schemes.insert_one(scheme_dict)
            scheme_dict['_id'] = str(result.inserted_id)
            logger.info(f"Created scheme: {scheme.id}")
            return GovernmentScheme(**scheme_dict)
        except DuplicateKeyError:
            logger.error(f"Scheme with id {scheme.id} already exists")
            raise ValueError(f"Scheme with id {scheme.id} already exists")
        except Exception as e:
            logger.error(f"Failed to create scheme: {e}")
            raise
    
    async def get_scheme(self, scheme_id: str) -> Optional[GovernmentScheme]:
        """Get a government scheme by ID."""
        try:
            scheme_dict = await self.schemes.find_one({"id": scheme_id})
            if scheme_dict:
                return GovernmentScheme(**scheme_dict)
            return None
        except Exception as e:
            logger.error(f"Failed to get scheme {scheme_id}: {e}")
            raise
    
    async def update_scheme(self, scheme_id: str, scheme: GovernmentScheme) -> Optional[GovernmentScheme]:
        """Update a government scheme."""
        try:
            scheme.updated_at = datetime.utcnow()
            scheme_dict = scheme.model_dump(mode='json', exclude={'id', 'created_at'})
            
            result = await self.schemes.update_one(
                {"id": scheme_id},
                {"$set": scheme_dict}
            )
            
            if result.matched_count == 0:
                return None
            
            return await self.get_scheme(scheme_id)
        except Exception as e:
            logger.error(f"Failed to update scheme {scheme_id}: {e}")
            raise
    
    async def delete_scheme(self, scheme_id: str) -> bool:
        """Delete a government scheme (soft delete by setting is_active=False)."""
        try:
            result = await self.schemes.update_one(
                {"id": scheme_id},
                {"$set": {"is_active": False, "updated_at": datetime.utcnow()}}
            )
            return result.matched_count > 0
        except Exception as e:
            logger.error(f"Failed to delete scheme {scheme_id}: {e}")
            raise
    
    async def list_schemes(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
        active_only: bool = True
    ) -> List[GovernmentScheme]:
        """List government schemes with pagination and filters."""
        try:
            query = filters or {}
            if active_only:
                query["is_active"] = True
            
            cursor = self.schemes.find(query).skip(skip).limit(limit).sort("created_at", DESCENDING)
            schemes = []
            async for scheme_dict in cursor:
                schemes.append(GovernmentScheme(**scheme_dict))
            
            return schemes
        except Exception as e:
            logger.error(f"Failed to list schemes: {e}")
            raise
    
    async def search_schemes(self, query: str, limit: int = 10) -> List[GovernmentScheme]:
        """Search schemes using text search."""
        try:
            cursor = self.schemes.find(
                {"$text": {"$search": query}, "is_active": True}
            ).limit(limit)
            
            schemes = []
            async for scheme_dict in cursor:
                schemes.append(GovernmentScheme(**scheme_dict))
            
            return schemes
        except Exception as e:
            logger.error(f"Failed to search schemes: {e}")
            raise
    
    async def create_job(self, job: JobOpportunity) -> JobOpportunity:
        """Create a new job opportunity."""
        try:
            job_dict = job.model_dump(mode='json')
            result = await self.jobs.insert_one(job_dict)
            job_dict['_id'] = str(result.inserted_id)
            logger.info(f"Created job: {job.id}")
            return JobOpportunity(**job_dict)
        except DuplicateKeyError:
            logger.error(f"Job with id {job.id} already exists")
            raise ValueError(f"Job with id {job.id} already exists")
        except Exception as e:
            logger.error(f"Failed to create job: {e}")
            raise
    
    async def get_job(self, job_id: str) -> Optional[JobOpportunity]:
        """Get a job opportunity by ID."""
        try:
            job_dict = await self.jobs.find_one({"id": job_id})
            if job_dict:
                return JobOpportunity(**job_dict)
            return None
        except Exception as e:
            logger.error(f"Failed to get job {job_id}: {e}")
            raise
    
    async def update_job(self, job_id: str, job: JobOpportunity) -> Optional[JobOpportunity]:
        """Update a job opportunity."""
        try:
            job.updated_at = datetime.utcnow()
            job_dict = job.model_dump(mode='json', exclude={'id', 'created_at'})
            
            result = await self.jobs.update_one(
                {"id": job_id},
                {"$set": job_dict}
            )
            
            if result.matched_count == 0:
                return None
            
            return await self.get_job(job_id)
        except Exception as e:
            logger.error(f"Failed to update job {job_id}: {e}")
            raise
    
    async def delete_job(self, job_id: str) -> bool:
        """Delete a job opportunity (soft delete)."""
        try:
            result = await self.jobs.update_one(
                {"id": job_id},
                {"$set": {"is_active": False, "updated_at": datetime.utcnow()}}
            )
            return result.matched_count > 0
        except Exception as e:
            logger.error(f"Failed to delete job {job_id}: {e}")
            raise
    
    async def list_jobs(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
        active_only: bool = True
    ) -> List[JobOpportunity]:
        """List job opportunities with pagination and filters."""
        try:
            query = filters or {}
            if active_only:
                query["is_active"] = True
            
            cursor = self.jobs.find(query).skip(skip).limit(limit).sort("created_at", DESCENDING)
            jobs = []
            async for job_dict in cursor:
                jobs.append(JobOpportunity(**job_dict))
            
            return jobs
        except Exception as e:
            logger.error(f"Failed to list jobs: {e}")
            raise
    
    async def search_jobs(self, query: str, limit: int = 10) -> List[JobOpportunity]:
        """Search jobs using text search."""
        try:
            cursor = self.jobs.find(
                {"$text": {"$search": query}, "is_active": True}
            ).limit(limit)
            
            jobs = []
            async for job_dict in cursor:
                jobs.append(JobOpportunity(**job_dict))
            
            return jobs
        except Exception as e:
            logger.error(f"Failed to search jobs: {e}")
            raise
    
    async def create_education_program(self, program: EducationProgram) -> EducationProgram:
        """Create a new education program."""
        try:
            program_dict = program.model_dump(mode='json')
            result = await self.education.insert_one(program_dict)
            program_dict['_id'] = str(result.inserted_id)
            logger.info(f"Created education program: {program.id}")
            return EducationProgram(**program_dict)
        except DuplicateKeyError:
            logger.error(f"Education program with id {program.id} already exists")
            raise ValueError(f"Education program with id {program.id} already exists")
        except Exception as e:
            logger.error(f"Failed to create education program: {e}")
            raise
    
    async def get_education_program(self, program_id: str) -> Optional[EducationProgram]:
        """Get an education program by ID."""
        try:
            program_dict = await self.education.find_one({"id": program_id})
            if program_dict:
                return EducationProgram(**program_dict)
            return None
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
            program.updated_at = datetime.utcnow()
            program_dict = program.model_dump(mode='json', exclude={'id', 'created_at'})
            
            result = await self.education.update_one(
                {"id": program_id},
                {"$set": program_dict}
            )
            
            if result.matched_count == 0:
                return None
            
            return await self.get_education_program(program_id)
        except Exception as e:
            logger.error(f"Failed to update education program {program_id}: {e}")
            raise
    
    async def delete_education_program(self, program_id: str) -> bool:
        """Delete an education program (soft delete)."""
        try:
            result = await self.education.update_one(
                {"id": program_id},
                {"$set": {"is_active": False, "updated_at": datetime.utcnow()}}
            )
            return result.matched_count > 0
        except Exception as e:
            logger.error(f"Failed to delete education program {program_id}: {e}")
            raise
    
    async def list_education_programs(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
        active_only: bool = True
    ) -> List[EducationProgram]:
        """List education programs with pagination and filters."""
        try:
            query = filters or {}
            if active_only:
                query["is_active"] = True
            
            cursor = self.education.find(query).skip(skip).limit(limit).sort("created_at", DESCENDING)
            programs = []
            async for program_dict in cursor:
                programs.append(EducationProgram(**program_dict))
            
            return programs
        except Exception as e:
            logger.error(f"Failed to list education programs: {e}")
            raise
    
    async def search_education_programs(self, query: str, limit: int = 10) -> List[EducationProgram]:
        """Search education programs using text search."""
        try:
            cursor = self.education.find(
                {"$text": {"$search": query}, "is_active": True}
            ).limit(limit)
            
            programs = []
            async for program_dict in cursor:
                programs.append(EducationProgram(**program_dict))
            
            return programs
        except Exception as e:
            logger.error(f"Failed to search education programs: {e}")
            raise
    
    async def create_skill_program(self, program: SkillProgram) -> SkillProgram:
        """Create a new skill program."""
        try:
            program_dict = program.model_dump(mode='json')
            result = await self.skills.insert_one(program_dict)
            program_dict['_id'] = str(result.inserted_id)
            logger.info(f"Created skill program: {program.id}")
            return SkillProgram(**program_dict)
        except DuplicateKeyError:
            logger.error(f"Skill program with id {program.id} already exists")
            raise ValueError(f"Skill program with id {program.id} already exists")
        except Exception as e:
            logger.error(f"Failed to create skill program: {e}")
            raise
    
    async def get_skill_program(self, program_id: str) -> Optional[SkillProgram]:
        """Get a skill program by ID."""
        try:
            program_dict = await self.skills.find_one({"id": program_id})
            if program_dict:
                return SkillProgram(**program_dict)
            return None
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
            program.updated_at = datetime.utcnow()
            program_dict = program.model_dump(mode='json', exclude={'id', 'created_at'})
            
            result = await self.skills.update_one(
                {"id": program_id},
                {"$set": program_dict}
            )
            
            if result.matched_count == 0:
                return None
            
            return await self.get_skill_program(program_id)
        except Exception as e:
            logger.error(f"Failed to update skill program {program_id}: {e}")
            raise
    
    async def delete_skill_program(self, program_id: str) -> bool:
        """Delete a skill program (soft delete)."""
        try:
            result = await self.skills.update_one(
                {"id": program_id},
                {"$set": {"is_active": False, "updated_at": datetime.utcnow()}}
            )
            return result.matched_count > 0
        except Exception as e:
            logger.error(f"Failed to delete skill program {program_id}: {e}")
            raise
    
    async def list_skill_programs(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
        active_only: bool = True
    ) -> List[SkillProgram]:
        """List skill programs with pagination and filters."""
        try:
            query = filters or {}
            if active_only:
                query["is_active"] = True
            
            cursor = self.skills.find(query).skip(skip).limit(limit).sort("created_at", DESCENDING)
            programs = []
            async for program_dict in cursor:
                programs.append(SkillProgram(**program_dict))
            
            return programs
        except Exception as e:
            logger.error(f"Failed to list skill programs: {e}")
            raise
    
    async def search_skill_programs(self, query: str, limit: int = 10) -> List[SkillProgram]:
        """Search skill programs using text search."""
        try:
            cursor = self.skills.find(
                {"$text": {"$search": query}, "is_active": True}
            ).limit(limit)
            
            programs = []
            async for program_dict in cursor:
                programs.append(SkillProgram(**program_dict))
            
            return programs
        except Exception as e:
            logger.error(f"Failed to search skill programs: {e}")
            raise
    
    async def get_knowledge_base_stats(self) -> KnowledgeBaseStats:
        """Get statistics about the knowledge base."""
        try:
            total_schemes = await self.schemes.count_documents({"is_active": True})
            total_jobs = await self.jobs.count_documents({"is_active": True})
            total_education = await self.education.count_documents({"is_active": True})
            total_skills = await self.skills.count_documents({"is_active": True})
            
            stats = KnowledgeBaseStats(
                total_schemes=total_schemes,
                total_jobs=total_jobs,
                total_education_programs=total_education,
                total_skill_programs=total_skills,
                last_updated=datetime.utcnow()
            )
            
            return stats
        except Exception as e:
            logger.error(f"Failed to get knowledge base stats: {e}")
            raise
    
    async def health_check(self) -> bool:
        """Check database health."""
        try:
            if not self._initialized or not self._client:
                return False
            
            await self._client.admin.command('ping')
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False


# Singleton instance
_db_service: Optional[DatabaseService] = None


def get_database_service() -> DatabaseService:
    """Get or create database service singleton."""
    global _db_service
    if _db_service is None:
        _db_service = DatabaseService()
    return _db_service
