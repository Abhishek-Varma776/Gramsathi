"""FastAPI REST API for knowledge base operations."""

import logging
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Query, Depends, status
from pydantic import BaseModel, Field

from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram,
    KnowledgeBaseStats
)
from gramsathi_ai.services.knowledge_base import get_knowledge_base_service, KnowledgeBaseService

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/knowledge-base", tags=["knowledge-base"])


# Request/Response models

class SearchRequest(BaseModel):
    """Search request model."""
    query: str = Field(..., min_length=1, max_length=500, description="Search query")
    filters: Optional[Dict[str, Any]] = Field(None, description="Optional filters")
    limit: int = Field(10, ge=1, le=100, description="Maximum number of results")
    offset: int = Field(0, ge=0, description="Offset for pagination")


class SearchResponse(BaseModel):
    """Search response model."""
    results: List[Any] = Field(..., description="Search results")
    total: int = Field(..., description="Total number of results")
    query: str = Field(..., description="Original query")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Overall health status")
    services: Dict[str, bool] = Field(..., description="Individual service health")


# Dependency to get knowledge base service
async def get_kb_service() -> KnowledgeBaseService:
    """Get knowledge base service dependency."""
    kb_service = get_knowledge_base_service()
    if not kb_service._initialized:
        await kb_service.initialize()
    return kb_service


# Government Schemes Endpoints

@router.post("/schemes", response_model=GovernmentScheme, status_code=status.HTTP_201_CREATED)
async def create_scheme(
    scheme: GovernmentScheme,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Create a new government scheme."""
    try:
        return await kb_service.create_scheme(scheme)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create scheme: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/schemes/{scheme_id}", response_model=GovernmentScheme)
async def get_scheme(
    scheme_id: str,
    use_cache: bool = Query(True, description="Use cached data if available"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Get a government scheme by ID."""
    try:
        scheme = await kb_service.get_scheme(scheme_id, use_cache=use_cache)
        if not scheme:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found")
        return scheme
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get scheme: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.put("/schemes/{scheme_id}", response_model=GovernmentScheme)
async def update_scheme(
    scheme_id: str,
    scheme: GovernmentScheme,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Update a government scheme."""
    try:
        updated_scheme = await kb_service.update_scheme(scheme_id, scheme)
        if not updated_scheme:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found")
        return updated_scheme
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update scheme: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.delete("/schemes/{scheme_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scheme(
    scheme_id: str,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Delete a government scheme (soft delete)."""
    try:
        success = await kb_service.delete_scheme(scheme_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete scheme: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/schemes", response_model=List[GovernmentScheme])
async def list_schemes(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records"),
    scheme_type: Optional[str] = Query(None, description="Filter by scheme type"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """List government schemes with pagination."""
    try:
        filters = {}
        if scheme_type:
            filters["scheme_type"] = scheme_type
        
        return await kb_service.list_schemes(skip=skip, limit=limit, filters=filters if filters else None)
    except Exception as e:
        logger.error(f"Failed to list schemes: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.post("/schemes/search", response_model=List[GovernmentScheme])
async def search_schemes(
    request: SearchRequest,
    use_cache: bool = Query(True, description="Use cached results if available"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Search government schemes using full-text search."""
    try:
        return await kb_service.search_schemes(
            query=request.query,
            filters=request.filters,
            limit=request.limit,
            use_cache=use_cache
        )
    except Exception as e:
        logger.error(f"Failed to search schemes: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


# Job Opportunities Endpoints

@router.post("/jobs", response_model=JobOpportunity, status_code=status.HTTP_201_CREATED)
async def create_job(
    job: JobOpportunity,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Create a new job opportunity."""
    try:
        return await kb_service.create_job(job)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create job: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/jobs/{job_id}", response_model=JobOpportunity)
async def get_job(
    job_id: str,
    use_cache: bool = Query(True, description="Use cached data if available"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Get a job opportunity by ID."""
    try:
        job = await kb_service.get_job(job_id, use_cache=use_cache)
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
        return job
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get job: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.put("/jobs/{job_id}", response_model=JobOpportunity)
async def update_job(
    job_id: str,
    job: JobOpportunity,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Update a job opportunity."""
    try:
        updated_job = await kb_service.update_job(job_id, job)
        if not updated_job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
        return updated_job
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update job: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job_id: str,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Delete a job opportunity (soft delete)."""
    try:
        success = await kb_service.delete_job(job_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete job: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/jobs", response_model=List[JobOpportunity])
async def list_jobs(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records"),
    job_type: Optional[str] = Query(None, description="Filter by job type"),
    location: Optional[str] = Query(None, description="Filter by location"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """List job opportunities with pagination."""
    try:
        filters = {}
        if job_type:
            filters["job_type"] = job_type
        if location:
            filters["location"] = location
        
        return await kb_service.list_jobs(skip=skip, limit=limit, filters=filters if filters else None)
    except Exception as e:
        logger.error(f"Failed to list jobs: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.post("/jobs/search", response_model=List[JobOpportunity])
async def search_jobs(
    request: SearchRequest,
    use_cache: bool = Query(True, description="Use cached results if available"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Search job opportunities using full-text search."""
    try:
        return await kb_service.search_jobs(
            query=request.query,
            filters=request.filters,
            limit=request.limit,
            use_cache=use_cache
        )
    except Exception as e:
        logger.error(f"Failed to search jobs: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


# Education Programs Endpoints

@router.post("/education", response_model=EducationProgram, status_code=status.HTTP_201_CREATED)
async def create_education_program(
    program: EducationProgram,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Create a new education program."""
    try:
        return await kb_service.create_education_program(program)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create education program: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/education/{program_id}", response_model=EducationProgram)
async def get_education_program(
    program_id: str,
    use_cache: bool = Query(True, description="Use cached data if available"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Get an education program by ID."""
    try:
        program = await kb_service.get_education_program(program_id, use_cache=use_cache)
        if not program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Education program not found")
        return program
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get education program: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.put("/education/{program_id}", response_model=EducationProgram)
async def update_education_program(
    program_id: str,
    program: EducationProgram,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Update an education program."""
    try:
        updated_program = await kb_service.update_education_program(program_id, program)
        if not updated_program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Education program not found")
        return updated_program
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update education program: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.delete("/education/{program_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_education_program(
    program_id: str,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Delete an education program (soft delete)."""
    try:
        success = await kb_service.delete_education_program(program_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Education program not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete education program: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/education", response_model=List[EducationProgram])
async def list_education_programs(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records"),
    level: Optional[str] = Query(None, description="Filter by education level"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """List education programs with pagination."""
    try:
        filters = {}
        if level:
            filters["level"] = level
        
        return await kb_service.list_education_programs(skip=skip, limit=limit, filters=filters if filters else None)
    except Exception as e:
        logger.error(f"Failed to list education programs: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.post("/education/search", response_model=List[EducationProgram])
async def search_education_programs(
    request: SearchRequest,
    use_cache: bool = Query(True, description="Use cached results if available"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Search education programs using full-text search."""
    try:
        return await kb_service.search_education_programs(
            query=request.query,
            filters=request.filters,
            limit=request.limit,
            use_cache=use_cache
        )
    except Exception as e:
        logger.error(f"Failed to search education programs: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


# Skill Programs Endpoints

@router.post("/skills", response_model=SkillProgram, status_code=status.HTTP_201_CREATED)
async def create_skill_program(
    program: SkillProgram,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Create a new skill program."""
    try:
        return await kb_service.create_skill_program(program)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create skill program: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/skills/{program_id}", response_model=SkillProgram)
async def get_skill_program(
    program_id: str,
    use_cache: bool = Query(True, description="Use cached data if available"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Get a skill program by ID."""
    try:
        program = await kb_service.get_skill_program(program_id, use_cache=use_cache)
        if not program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill program not found")
        return program
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get skill program: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.put("/skills/{program_id}", response_model=SkillProgram)
async def update_skill_program(
    program_id: str,
    program: SkillProgram,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Update a skill program."""
    try:
        updated_program = await kb_service.update_skill_program(program_id, program)
        if not updated_program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill program not found")
        return updated_program
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update skill program: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.delete("/skills/{program_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_skill_program(
    program_id: str,
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Delete a skill program (soft delete)."""
    try:
        success = await kb_service.delete_skill_program(program_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill program not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete skill program: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/skills", response_model=List[SkillProgram])
async def list_skill_programs(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records"),
    category: Optional[str] = Query(None, description="Filter by category"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """List skill programs with pagination."""
    try:
        filters = {}
        if category:
            filters["category"] = category
        
        return await kb_service.list_skill_programs(skip=skip, limit=limit, filters=filters if filters else None)
    except Exception as e:
        logger.error(f"Failed to list skill programs: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.post("/skills/search", response_model=List[SkillProgram])
async def search_skill_programs(
    request: SearchRequest,
    use_cache: bool = Query(True, description="Use cached results if available"),
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Search skill programs using full-text search."""
    try:
        return await kb_service.search_skill_programs(
            query=request.query,
            filters=request.filters,
            limit=request.limit,
            use_cache=use_cache
        )
    except Exception as e:
        logger.error(f"Failed to search skill programs: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


# Statistics and Health Endpoints

@router.get("/stats", response_model=KnowledgeBaseStats)
async def get_stats(
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Get knowledge base statistics."""
    try:
        return await kb_service.get_stats()
    except Exception as e:
        logger.error(f"Failed to get stats: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/health", response_model=HealthResponse)
async def health_check(
    kb_service: KnowledgeBaseService = Depends(get_kb_service)
):
    """Check health of knowledge base services."""
    try:
        health = await kb_service.health_check()
        status_str = "healthy" if health["overall"] else "unhealthy"
        
        return HealthResponse(
            status=status_str,
            services=health
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="unhealthy",
            services={"database": False, "search": False, "cache": False, "overall": False}
        )
