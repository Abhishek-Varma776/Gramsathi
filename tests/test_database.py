"""Unit tests for database service."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from gramsathi_ai.services.database import DatabaseService, get_database_service
from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram
)
from gramsathi_ai.models.base import (
    MultilingualText, EligibilityCriteria, EligibilityCriteriaType,
    ContactInformation, JobType, EducationLevel
)


@pytest.fixture
def sample_scheme():
    """Create a sample government scheme."""
    return GovernmentScheme(
        name=MultilingualText(
            hi="प्रधानमंत्री आवास योजना",
            te="ప్రధాన మంత్రి ఆవాస్ యోజన",
            en="Pradhan Mantri Awas Yojana"
        ),
        description=MultilingualText(
            hi="सभी के लिए आवास योजना",
            te="అందరికీ గృహ పథకం",
            en="Housing for All Scheme"
        ),
        ministry="Ministry of Housing and Urban Affairs",
        scheme_type="central",
        eligibility=[
            EligibilityCriteria(
                type=EligibilityCriteriaType.INCOME,
                condition="less_than",
                value=300000,
                description=MultilingualText(hi="वार्षिक आय 3 लाख से कम")
            )
        ],
        benefits=["Free housing", "Subsidized loans"],
        keywords=["housing", "awas", "home"],
        geographical_coverage=["national"]
    )


@pytest.fixture
def sample_job():
    """Create a sample job opportunity."""
    return JobOpportunity(
        title=MultilingualText(
            hi="सरकारी शिक्षक",
            te="ప్రభుత్వ ఉపాధ్యాయుడు",
            en="Government Teacher"
        ),
        organization="Department of Education",
        location="Delhi",
        job_type=JobType.GOVERNMENT,
        qualifications=["B.Ed degree", "Graduate"],
        application_deadline=datetime.utcnow() + timedelta(days=30)
    )


@pytest.fixture
def sample_education_program():
    """Create a sample education program."""
    return EducationProgram(
        name=MultilingualText(
            hi="बी.टेक कंप्यूटर विज्ञान",
            te="బి.టెక్ కంప్యూటర్ సైన్స్",
            en="B.Tech Computer Science"
        ),
        institution="IIT Delhi",
        institution_type="government",
        level=EducationLevel.HIGHER,
        duration="4 years",
        mode_of_study="full-time"
    )


@pytest.fixture
def sample_skill_program():
    """Create a sample skill program."""
    return SkillProgram(
        name=MultilingualText(
            hi="डिजिटल मार्केटिंग प्रशिक्षण",
            te="డిజిటల్ మార్కెటింగ్ శిక్షణ",
            en="Digital Marketing Training"
        ),
        provider="NSDC",
        provider_type="government",
        category="IT",
        duration="3 months",
        mode_of_training="online"
    )


@pytest.fixture
def mock_db_service():
    """Create a mock database service."""
    with patch('gramsathi_ai.services.database.get_config') as mock_config:
        # Mock the config
        mock_config_obj = MagicMock()
        mock_config_obj.database.mongodb_url = "mongodb://localhost:27017"
        mock_config_obj.database.mongodb_database = "test_db"
        mock_config_obj.database.mongodb_connection_timeout = 10000
        mock_config.return_value = mock_config_obj
        
        service = DatabaseService()
        
        # Mock the client and database
        service._client = AsyncMock()
        service._db = MagicMock()
        service._initialized = True
        
        # Mock collections
        service._db.__getitem__ = MagicMock(return_value=AsyncMock())
        
        return service


class TestDatabaseService:
    """Test DatabaseService class."""
    
    @pytest.mark.asyncio
    async def test_connect_success(self):
        """Test successful database connection."""
        with patch('gramsathi_ai.services.database.get_config') as mock_config:
            mock_config_obj = MagicMock()
            mock_config_obj.database.mongodb_url = "mongodb://localhost:27017"
            mock_config_obj.database.mongodb_database = "test_db"
            mock_config_obj.database.mongodb_connection_timeout = 10000
            mock_config.return_value = mock_config_obj
            
            with patch('gramsathi_ai.services.database.AsyncIOMotorClient') as mock_client:
                mock_instance = AsyncMock()
                mock_instance.admin.command = AsyncMock(return_value={"ok": 1})
                mock_instance.__getitem__ = MagicMock(return_value=AsyncMock())
                mock_client.return_value = mock_instance
                
                service = DatabaseService()
                await service.connect()
                
                assert service._initialized is True
                assert service._client is not None
                mock_instance.admin.command.assert_called_once_with('ping')
    
    @pytest.mark.asyncio
    async def test_connect_failure(self):
        """Test database connection failure."""
        with patch('gramsathi_ai.services.database.get_config') as mock_config:
            mock_config_obj = MagicMock()
            mock_config_obj.database.mongodb_url = "mongodb://localhost:27017"
            mock_config_obj.database.mongodb_database = "test_db"
            mock_config_obj.database.mongodb_connection_timeout = 10000
            mock_config.return_value = mock_config_obj
            
            with patch('gramsathi_ai.services.database.AsyncIOMotorClient') as mock_client:
                mock_instance = AsyncMock()
                mock_instance.admin.command = AsyncMock(side_effect=Exception("Connection failed"))
                mock_client.return_value = mock_instance
                
                service = DatabaseService()
                
                with pytest.raises(Exception, match="Connection failed"):
                    await service.connect()
    
    @pytest.mark.asyncio
    async def test_disconnect(self, mock_db_service):
        """Test database disconnection."""
        await mock_db_service.disconnect()
        
        mock_db_service._client.close.assert_called_once()
        assert mock_db_service._initialized is False
    
    @pytest.mark.asyncio
    async def test_create_scheme(self, mock_db_service, sample_scheme):
        """Test creating a government scheme."""
        mock_collection = AsyncMock()
        mock_collection.insert_one = AsyncMock(return_value=MagicMock(inserted_id="123"))
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.create_scheme(sample_scheme)
        
        assert isinstance(result, GovernmentScheme)
        mock_collection.insert_one.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_scheme(self, mock_db_service, sample_scheme):
        """Test getting a scheme by ID."""
        mock_collection = AsyncMock()
        mock_collection.find_one = AsyncMock(return_value=sample_scheme.model_dump())
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.get_scheme(sample_scheme.id)
        
        assert result is not None
        assert isinstance(result, GovernmentScheme)
        mock_collection.find_one.assert_called_once_with({"id": sample_scheme.id})
    
    @pytest.mark.asyncio
    async def test_get_scheme_not_found(self, mock_db_service):
        """Test getting a non-existent scheme."""
        mock_collection = AsyncMock()
        mock_collection.find_one = AsyncMock(return_value=None)
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.get_scheme("nonexistent")
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_update_scheme(self, mock_db_service, sample_scheme):
        """Test updating a scheme."""
        mock_collection = AsyncMock()
        mock_collection.update_one = AsyncMock(return_value=MagicMock(matched_count=1))
        mock_collection.find_one = AsyncMock(return_value=sample_scheme.model_dump())
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.update_scheme(sample_scheme.id, sample_scheme)
        
        assert result is not None
        assert isinstance(result, GovernmentScheme)
        mock_collection.update_one.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_scheme(self, mock_db_service, sample_scheme):
        """Test soft deleting a scheme."""
        mock_collection = AsyncMock()
        mock_collection.update_one = AsyncMock(return_value=MagicMock(matched_count=1))
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.delete_scheme(sample_scheme.id)
        
        assert result is True
        mock_collection.update_one.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_list_schemes(self, mock_db_service, sample_scheme):
        """Test listing schemes with pagination."""
        mock_collection = AsyncMock()
        mock_cursor = AsyncMock()
        
        # Mock async iteration properly
        async def mock_iter(self):
            yield sample_scheme.model_dump()
        
        mock_cursor.__aiter__ = lambda self: mock_iter(self)
        mock_collection.find = MagicMock(return_value=mock_cursor)
        mock_cursor.skip = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        results = await mock_db_service.list_schemes(skip=0, limit=10)
        
        assert len(results) == 1
        assert isinstance(results[0], GovernmentScheme)
    
    @pytest.mark.asyncio
    async def test_search_schemes(self, mock_db_service, sample_scheme):
        """Test searching schemes with text query."""
        mock_collection = AsyncMock()
        mock_cursor = AsyncMock()
        
        async def mock_iter(self):
            yield sample_scheme.model_dump()
        
        mock_cursor.__aiter__ = lambda self: mock_iter(self)
        mock_collection.find = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        results = await mock_db_service.search_schemes("housing")
        
        assert len(results) == 1
        assert isinstance(results[0], GovernmentScheme)
    
    @pytest.mark.asyncio
    async def test_create_job(self, mock_db_service, sample_job):
        """Test creating a job opportunity."""
        mock_collection = AsyncMock()
        mock_collection.insert_one = AsyncMock(return_value=MagicMock(inserted_id="123"))
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.create_job(sample_job)
        
        assert isinstance(result, JobOpportunity)
        mock_collection.insert_one.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_job(self, mock_db_service, sample_job):
        """Test getting a job by ID."""
        mock_collection = AsyncMock()
        mock_collection.find_one = AsyncMock(return_value=sample_job.model_dump())
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.get_job(sample_job.id)
        
        assert result is not None
        assert isinstance(result, JobOpportunity)
    
    @pytest.mark.asyncio
    async def test_create_education_program(self, mock_db_service, sample_education_program):
        """Test creating an education program."""
        mock_collection = AsyncMock()
        mock_collection.insert_one = AsyncMock(return_value=MagicMock(inserted_id="123"))
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.create_education_program(sample_education_program)
        
        assert isinstance(result, EducationProgram)
        mock_collection.insert_one.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_education_program(self, mock_db_service, sample_education_program):
        """Test getting an education program by ID."""
        mock_collection = AsyncMock()
        mock_collection.find_one = AsyncMock(return_value=sample_education_program.model_dump())
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.get_education_program(sample_education_program.id)
        
        assert result is not None
        assert isinstance(result, EducationProgram)
    
    @pytest.mark.asyncio
    async def test_create_skill_program(self, mock_db_service, sample_skill_program):
        """Test creating a skill program."""
        mock_collection = AsyncMock()
        mock_collection.insert_one = AsyncMock(return_value=MagicMock(inserted_id="123"))
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.create_skill_program(sample_skill_program)
        
        assert isinstance(result, SkillProgram)
        mock_collection.insert_one.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_skill_program(self, mock_db_service, sample_skill_program):
        """Test getting a skill program by ID."""
        mock_collection = AsyncMock()
        mock_collection.find_one = AsyncMock(return_value=sample_skill_program.model_dump())
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        result = await mock_db_service.get_skill_program(sample_skill_program.id)
        
        assert result is not None
        assert isinstance(result, SkillProgram)
    
    @pytest.mark.asyncio
    async def test_get_knowledge_base_stats(self, mock_db_service):
        """Test getting knowledge base statistics."""
        mock_collection = AsyncMock()
        mock_collection.count_documents = AsyncMock(return_value=10)
        mock_db_service._db.__getitem__.return_value = mock_collection
        
        stats = await mock_db_service.get_knowledge_base_stats()
        
        assert stats.total_schemes == 10
        assert stats.total_jobs == 10
        assert stats.total_education_programs == 10
        assert stats.total_skill_programs == 10
        assert stats.total_records == 40
    
    @pytest.mark.asyncio
    async def test_health_check_success(self, mock_db_service):
        """Test successful health check."""
        mock_db_service._client.admin.command = AsyncMock(return_value={"ok": 1})
        
        result = await mock_db_service.health_check()
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_health_check_failure(self, mock_db_service):
        """Test failed health check."""
        mock_db_service._client.admin.command = AsyncMock(side_effect=Exception("Connection lost"))
        
        result = await mock_db_service.health_check()
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_get_collection_not_initialized(self):
        """Test getting collection when database not initialized."""
        with patch('gramsathi_ai.services.database.get_config') as mock_config:
            mock_config_obj = MagicMock()
            mock_config_obj.database.mongodb_url = "mongodb://localhost:27017"
            mock_config_obj.database.mongodb_database = "test_db"
            mock_config_obj.database.mongodb_connection_timeout = 10000
            mock_config.return_value = mock_config_obj
            
            service = DatabaseService()
            
            with pytest.raises(RuntimeError, match="Database not connected"):
                _ = service.schemes


class TestDatabaseServiceSingleton:
    """Test database service singleton pattern."""
    
    def test_get_database_service_singleton(self):
        """Test that get_database_service returns singleton."""
        with patch('gramsathi_ai.services.database.get_config') as mock_config:
            mock_config_obj = MagicMock()
            mock_config_obj.database.mongodb_url = "mongodb://localhost:27017"
            mock_config_obj.database.mongodb_database = "test_db"
            mock_config_obj.database.mongodb_connection_timeout = 10000
            mock_config.return_value = mock_config_obj
            
            # Reset the singleton
            import gramsathi_ai.services.database as db_module
            db_module._db_service = None
            
            service1 = get_database_service()
            service2 = get_database_service()
            
            assert service1 is service2


class TestDataModelValidation:
    """Test data model validation in database operations."""
    
    def test_scheme_requires_benefits(self):
        """Test that scheme requires at least one benefit."""
        with pytest.raises(Exception):
            GovernmentScheme(
                name=MultilingualText(hi="योजना"),
                description=MultilingualText(hi="विवरण"),
                benefits=[]
            )
    
    def test_job_requires_qualifications(self):
        """Test that job requires at least one qualification."""
        with pytest.raises(Exception):
            JobOpportunity(
                title=MultilingualText(hi="नौकरी"),
                organization="Test Org",
                location="Delhi",
                job_type=JobType.GOVERNMENT,
                qualifications=[]
            )
    
    def test_education_program_requires_duration(self):
        """Test that education program requires duration."""
        with pytest.raises(Exception):
            EducationProgram(
                name=MultilingualText(hi="कार्यक्रम"),
                institution="Test Institute",
                level=EducationLevel.HIGHER,
                duration=""  # Empty duration should fail
            )
    
    def test_skill_program_requires_category(self):
        """Test that skill program requires category."""
        with pytest.raises(Exception):
            SkillProgram(
                name=MultilingualText(hi="प्रशिक्षण"),
                provider="Test Provider",
                category="",  # Empty category should fail
                duration="3 months"
            )
