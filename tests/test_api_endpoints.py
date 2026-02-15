"""Integration tests for FastAPI knowledge base endpoints."""

import pytest
from httpx import AsyncClient
from fastapi import status

from gramsathi_ai.api.main import create_app
from gramsathi_ai.models.base import MultilingualText, JobType, EducationLevel
from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram
)


@pytest.fixture
def sample_scheme_data():
    """Sample scheme data for testing."""
    return {
        "id": "test-scheme-001",
        "name": {
            "te": "పరీక్ష పథకం",
            "hi": "परीक्षण योजना",
            "en": "Test Scheme"
        },
        "description": {
            "te": "ఇది ఒక పరీక్ష పథకం",
            "hi": "यह एक परीक्षण योजना है"
        },
        "ministry": "Test Ministry",
        "scheme_type": "central",
        "eligibility": [
            {
                "type": "income",
                "condition": "less_than",
                "value": "500000"
            }
        ],
        "benefits": ["Test benefit 1", "Test benefit 2"],
        "application_process": [],
        "required_documents": [],
        "keywords": ["test", "scheme"],
        "target_demographics": ["all"],
        "geographical_coverage": ["national"],
        "is_active": True
    }


@pytest.fixture
def sample_job_data():
    """Sample job data for testing."""
    return {
        "id": "test-job-001",
        "title": {
            "te": "పరీక్ష ఉద్యోగం",
            "hi": "परीक्षण नौकरी"
        },
        "organization": "Test Organization",
        "location": "Test City",
        "job_type": "government",
        "qualifications": ["Test qualification"],
        "skills_required": ["Test skill"],
        "is_active": True
    }


class TestSchemeEndpoints:
    """Test government scheme endpoints."""
    
    @pytest.mark.asyncio
    async def test_create_scheme(self, async_client: AsyncClient, sample_scheme_data):
        """Test creating a scheme via API."""
        response = await async_client.post(
            "/api/v1/knowledge-base/schemes",
            json=sample_scheme_data
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["id"] == sample_scheme_data["id"]
        assert data["name"]["en"] == sample_scheme_data["name"]["en"]
    
    @pytest.mark.asyncio
    async def test_get_scheme(self, async_client: AsyncClient, sample_scheme_data):
        """Test getting a scheme via API."""
        # Create scheme first
        create_response = await async_client.post(
            "/api/v1/knowledge-base/schemes",
            json=sample_scheme_data
        )
        assert create_response.status_code == status.HTTP_201_CREATED
        
        # Get scheme
        scheme_id = sample_scheme_data["id"]
        response = await async_client.get(f"/api/v1/knowledge-base/schemes/{scheme_id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == scheme_id
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_scheme(self, async_client: AsyncClient):
        """Test getting a non-existent scheme."""
        response = await async_client.get("/api/v1/knowledge-base/schemes/nonexistent-id")
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    @pytest.mark.asyncio
    async def test_update_scheme(self, async_client: AsyncClient, sample_scheme_data):
        """Test updating a scheme via API."""
        # Create scheme first
        create_response = await async_client.post(
            "/api/v1/knowledge-base/schemes",
            json=sample_scheme_data
        )
        assert create_response.status_code == status.HTTP_201_CREATED
        
        # Update scheme
        scheme_id = sample_scheme_data["id"]
        sample_scheme_data["benefits"].append("New benefit")
        
        response = await async_client.put(
            f"/api/v1/knowledge-base/schemes/{scheme_id}",
            json=sample_scheme_data
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "New benefit" in data["benefits"]
    
    @pytest.mark.asyncio
    async def test_delete_scheme(self, async_client: AsyncClient, sample_scheme_data):
        """Test deleting a scheme via API."""
        # Create scheme first
        create_response = await async_client.post(
            "/api/v1/knowledge-base/schemes",
            json=sample_scheme_data
        )
        assert create_response.status_code == status.HTTP_201_CREATED
        
        # Delete scheme
        scheme_id = sample_scheme_data["id"]
        response = await async_client.delete(f"/api/v1/knowledge-base/schemes/{scheme_id}")
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
    
    @pytest.mark.asyncio
    async def test_list_schemes(self, async_client: AsyncClient, sample_scheme_data):
        """Test listing schemes via API."""
        # Create a scheme first
        await async_client.post(
            "/api/v1/knowledge-base/schemes",
            json=sample_scheme_data
        )
        
        # List schemes
        response = await async_client.get("/api/v1/knowledge-base/schemes?skip=0&limit=10")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)
    
    @pytest.mark.asyncio
    async def test_search_schemes(self, async_client: AsyncClient, sample_scheme_data):
        """Test searching schemes via API."""
        # Create a scheme first
        await async_client.post(
            "/api/v1/knowledge-base/schemes",
            json=sample_scheme_data
        )
        
        # Search schemes
        search_request = {
            "query": "test",
            "limit": 10,
            "offset": 0
        }
        
        response = await async_client.post(
            "/api/v1/knowledge-base/schemes/search",
            json=search_request
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)


class TestJobEndpoints:
    """Test job opportunity endpoints."""
    
    @pytest.mark.asyncio
    async def test_create_job(self, async_client: AsyncClient, sample_job_data):
        """Test creating a job via API."""
        response = await async_client.post(
            "/api/v1/knowledge-base/jobs",
            json=sample_job_data
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["id"] == sample_job_data["id"]
    
    @pytest.mark.asyncio
    async def test_get_job(self, async_client: AsyncClient, sample_job_data):
        """Test getting a job via API."""
        # Create job first
        create_response = await async_client.post(
            "/api/v1/knowledge-base/jobs",
            json=sample_job_data
        )
        assert create_response.status_code == status.HTTP_201_CREATED
        
        # Get job
        job_id = sample_job_data["id"]
        response = await async_client.get(f"/api/v1/knowledge-base/jobs/{job_id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == job_id
    
    @pytest.mark.asyncio
    async def test_list_jobs(self, async_client: AsyncClient, sample_job_data):
        """Test listing jobs via API."""
        # Create a job first
        await async_client.post(
            "/api/v1/knowledge-base/jobs",
            json=sample_job_data
        )
        
        # List jobs
        response = await async_client.get("/api/v1/knowledge-base/jobs?skip=0&limit=10")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)
    
    @pytest.mark.asyncio
    async def test_search_jobs(self, async_client: AsyncClient, sample_job_data):
        """Test searching jobs via API."""
        # Create a job first
        await async_client.post(
            "/api/v1/knowledge-base/jobs",
            json=sample_job_data
        )
        
        # Search jobs
        search_request = {
            "query": "test",
            "limit": 10,
            "offset": 0
        }
        
        response = await async_client.post(
            "/api/v1/knowledge-base/jobs/search",
            json=search_request
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)


class TestStatisticsEndpoints:
    """Test statistics and health endpoints."""
    
    @pytest.mark.asyncio
    async def test_get_stats(self, async_client: AsyncClient):
        """Test getting knowledge base statistics."""
        response = await async_client.get("/api/v1/knowledge-base/stats")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "total_schemes" in data
        assert "total_jobs" in data
        assert "total_education_programs" in data
        assert "total_skill_programs" in data
        assert "total_records" in data
    
    @pytest.mark.asyncio
    async def test_health_check(self, async_client: AsyncClient):
        """Test health check endpoint."""
        response = await async_client.get("/api/v1/knowledge-base/health")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "status" in data
        assert "services" in data
        assert "database" in data["services"]


class TestRootEndpoints:
    """Test root application endpoints."""
    
    @pytest.mark.asyncio
    async def test_root_endpoint(self, async_client: AsyncClient):
        """Test root endpoint."""
        response = await async_client.get("/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "status" in data
    
    @pytest.mark.asyncio
    async def test_app_health_endpoint(self, async_client: AsyncClient):
        """Test application health endpoint."""
        response = await async_client.get("/health")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "healthy"


class TestValidation:
    """Test input validation."""
    
    @pytest.mark.asyncio
    async def test_create_scheme_missing_required_fields(self, async_client: AsyncClient):
        """Test creating scheme with missing required fields."""
        invalid_data = {
            "id": "test-invalid",
            "name": {
                "te": "test",
                "hi": "test",
                "en": "test"
            }
            # Missing description and benefits
        }
        
        response = await async_client.post(
            "/api/v1/knowledge-base/schemes",
            json=invalid_data
        )
        
        # Should return validation error
        assert response.status_code in [status.HTTP_422_UNPROCESSABLE_ENTITY, status.HTTP_400_BAD_REQUEST]
    
    @pytest.mark.asyncio
    async def test_search_with_invalid_limit(self, async_client: AsyncClient):
        """Test search with invalid limit parameter."""
        search_request = {
            "query": "test",
            "limit": 1000,  # Exceeds maximum
            "offset": 0
        }
        
        response = await async_client.post(
            "/api/v1/knowledge-base/schemes/search",
            json=search_request
        )
        
        # Should return validation error
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    @pytest.mark.asyncio
    async def test_list_with_negative_skip(self, async_client: AsyncClient):
        """Test list with negative skip parameter."""
        response = await async_client.get("/api/v1/knowledge-base/schemes?skip=-1&limit=10")
        
        # Should return validation error
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestCaching:
    """Test caching behavior."""
    
    @pytest.mark.asyncio
    async def test_cache_parameter(self, async_client: AsyncClient, sample_scheme_data):
        """Test use_cache parameter."""
        # Create scheme
        await async_client.post(
            "/api/v1/knowledge-base/schemes",
            json=sample_scheme_data
        )
        
        scheme_id = sample_scheme_data["id"]
        
        # Get with cache
        response1 = await async_client.get(
            f"/api/v1/knowledge-base/schemes/{scheme_id}?use_cache=true"
        )
        assert response1.status_code == status.HTTP_200_OK
        
        # Get without cache
        response2 = await async_client.get(
            f"/api/v1/knowledge-base/schemes/{scheme_id}?use_cache=false"
        )
        assert response2.status_code == status.HTTP_200_OK
        
        # Both should return same data
        assert response1.json()["id"] == response2.json()["id"]

