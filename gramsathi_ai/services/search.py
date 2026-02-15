"""Elasticsearch search service for full-text search capabilities."""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from elasticsearch import AsyncElasticsearch, NotFoundError, ConnectionError as ESConnectionError
from elasticsearch.helpers import async_bulk

from gramsathi_ai.core.config import get_config
from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram
)

logger = logging.getLogger(__name__)


class SearchService:
    """Elasticsearch service for full-text search."""
    
    def __init__(self):
        """Initialize search service."""
        self.config = get_config()
        self._client: Optional[AsyncElasticsearch] = None
        self._initialized = False
        self.index_prefix = self.config.database.elasticsearch_index_prefix
    
    async def connect(self) -> None:
        """Connect to Elasticsearch."""
        if self._initialized:
            logger.info("Elasticsearch already connected")
            return
        
        try:
            logger.info(f"Connecting to Elasticsearch at {self.config.database.elasticsearch_url}")
            self._client = AsyncElasticsearch(
                [self.config.database.elasticsearch_url],
                request_timeout=self.config.database.elasticsearch_timeout
            )
            
            # Test connection
            info = await self._client.info()
            logger.info(f"Connected to Elasticsearch: {info['version']['number']}")
            
            self._initialized = True
            
            # Create indexes if they don't exist
            await self._create_indexes()
            
        except Exception as e:
            logger.error(f"Failed to connect to Elasticsearch: {e}")
            raise
    
    async def disconnect(self) -> None:
        """Disconnect from Elasticsearch."""
        if self._client:
            await self._client.close()
            self._initialized = False
            logger.info("Disconnected from Elasticsearch")
    
    def _get_index_name(self, entity_type: str) -> str:
        """Get index name for entity type."""
        return f"{self.index_prefix}_{entity_type}"
    
    async def _create_indexes(self) -> None:
        """Create Elasticsearch indexes with mappings."""
        try:
            # Schemes index
            schemes_index = self._get_index_name("schemes")
            if not await self._client.indices.exists(index=schemes_index):
                await self._client.indices.create(
                    index=schemes_index,
                    body={
                        "settings": {
                            "number_of_shards": 1,
                            "number_of_replicas": 1,
                            "analysis": {
                                "analyzer": {
                                    "multilingual": {
                                        "type": "standard",
                                        "stopwords": "_none_"
                                    }
                                }
                            }
                        },
                        "mappings": {
                            "properties": {
                                "id": {"type": "keyword"},
                                "name": {
                                    "properties": {
                                        "te": {"type": "text", "analyzer": "multilingual"},
                                        "hi": {"type": "text", "analyzer": "multilingual"},
                                        "en": {"type": "text", "analyzer": "multilingual"}
                                    }
                                },
                                "description": {
                                    "properties": {
                                        "te": {"type": "text", "analyzer": "multilingual"},
                                        "hi": {"type": "text", "analyzer": "multilingual"}
                                    }
                                },
                                "ministry": {"type": "text"},
                                "scheme_type": {"type": "keyword"},
                                "keywords": {"type": "keyword"},
                                "target_demographics": {"type": "keyword"},
                                "geographical_coverage": {"type": "keyword"},
                                "is_active": {"type": "boolean"},
                                "created_at": {"type": "date"},
                                "updated_at": {"type": "date"}
                            }
                        }
                    }
                )
                logger.info(f"Created index: {schemes_index}")
            
            # Jobs index
            jobs_index = self._get_index_name("jobs")
            if not await self._client.indices.exists(index=jobs_index):
                await self._client.indices.create(
                    index=jobs_index,
                    body={
                        "settings": {
                            "number_of_shards": 1,
                            "number_of_replicas": 1,
                            "analysis": {
                                "analyzer": {
                                    "multilingual": {
                                        "type": "standard",
                                        "stopwords": "_none_"
                                    }
                                }
                            }
                        },
                        "mappings": {
                            "properties": {
                                "id": {"type": "keyword"},
                                "title": {
                                    "properties": {
                                        "te": {"type": "text", "analyzer": "multilingual"},
                                        "hi": {"type": "text", "analyzer": "multilingual"}
                                    }
                                },
                                "organization": {"type": "text"},
                                "location": {"type": "text"},
                                "job_type": {"type": "keyword"},
                                "qualifications": {"type": "text"},
                                "skills_required": {"type": "keyword"},
                                "is_active": {"type": "boolean"},
                                "application_deadline": {"type": "date"},
                                "created_at": {"type": "date"},
                                "updated_at": {"type": "date"}
                            }
                        }
                    }
                )
                logger.info(f"Created index: {jobs_index}")
            
            # Education index
            education_index = self._get_index_name("education")
            if not await self._client.indices.exists(index=education_index):
                await self._client.indices.create(
                    index=education_index,
                    body={
                        "settings": {
                            "number_of_shards": 1,
                            "number_of_replicas": 1,
                            "analysis": {
                                "analyzer": {
                                    "multilingual": {
                                        "type": "standard",
                                        "stopwords": "_none_"
                                    }
                                }
                            }
                        },
                        "mappings": {
                            "properties": {
                                "id": {"type": "keyword"},
                                "name": {
                                    "properties": {
                                        "te": {"type": "text", "analyzer": "multilingual"},
                                        "hi": {"type": "text", "analyzer": "multilingual"}
                                    }
                                },
                                "institution": {"type": "text"},
                                "level": {"type": "keyword"},
                                "program_type": {"type": "keyword"},
                                "is_active": {"type": "boolean"},
                                "created_at": {"type": "date"},
                                "updated_at": {"type": "date"}
                            }
                        }
                    }
                )
                logger.info(f"Created index: {education_index}")
            
            # Skills index
            skills_index = self._get_index_name("skills")
            if not await self._client.indices.exists(index=skills_index):
                await self._client.indices.create(
                    index=skills_index,
                    body={
                        "settings": {
                            "number_of_shards": 1,
                            "number_of_replicas": 1,
                            "analysis": {
                                "analyzer": {
                                    "multilingual": {
                                        "type": "standard",
                                        "stopwords": "_none_"
                                    }
                                }
                            }
                        },
                        "mappings": {
                            "properties": {
                                "id": {"type": "keyword"},
                                "name": {
                                    "properties": {
                                        "te": {"type": "text", "analyzer": "multilingual"},
                                        "hi": {"type": "text", "analyzer": "multilingual"}
                                    }
                                },
                                "provider": {"type": "text"},
                                "category": {"type": "keyword"},
                                "skill_level": {"type": "keyword"},
                                "is_active": {"type": "boolean"},
                                "created_at": {"type": "date"},
                                "updated_at": {"type": "date"}
                            }
                        }
                    }
                )
                logger.info(f"Created index: {skills_index}")
            
        except Exception as e:
            logger.error(f"Failed to create indexes: {e}")
            # Don't raise - indexes are optimization, not critical
    
    async def index_scheme(self, scheme: GovernmentScheme) -> bool:
        """Index a government scheme."""
        try:
            index_name = self._get_index_name("schemes")
            doc = scheme.model_dump(mode='json')
            
            await self._client.index(
                index=index_name,
                id=scheme.id,
                document=doc
            )
            
            logger.info(f"Indexed scheme: {scheme.id}")
            return True
        except Exception as e:
            logger.error(f"Failed to index scheme {scheme.id}: {e}")
            return False
    
    async def index_job(self, job: JobOpportunity) -> bool:
        """Index a job opportunity."""
        try:
            index_name = self._get_index_name("jobs")
            doc = job.model_dump(mode='json')
            
            await self._client.index(
                index=index_name,
                id=job.id,
                document=doc
            )
            
            logger.info(f"Indexed job: {job.id}")
            return True
        except Exception as e:
            logger.error(f"Failed to index job {job.id}: {e}")
            return False
    
    async def index_education_program(self, program: EducationProgram) -> bool:
        """Index an education program."""
        try:
            index_name = self._get_index_name("education")
            doc = program.model_dump(mode='json')
            
            await self._client.index(
                index=index_name,
                id=program.id,
                document=doc
            )
            
            logger.info(f"Indexed education program: {program.id}")
            return True
        except Exception as e:
            logger.error(f"Failed to index education program {program.id}: {e}")
            return False
    
    async def index_skill_program(self, program: SkillProgram) -> bool:
        """Index a skill program."""
        try:
            index_name = self._get_index_name("skills")
            doc = program.model_dump(mode='json')
            
            await self._client.index(
                index=index_name,
                id=program.id,
                document=doc
            )
            
            logger.info(f"Indexed skill program: {program.id}")
            return True
        except Exception as e:
            logger.error(f"Failed to index skill program {program.id}: {e}")
            return False
    
    async def search_schemes(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Search government schemes."""
        try:
            index_name = self._get_index_name("schemes")
            
            # Build query
            must_clauses = [
                {
                    "multi_match": {
                        "query": query,
                        "fields": [
                            "name.te^3",
                            "name.hi^3",
                            "name.en^3",
                            "description.te^2",
                            "description.hi^2",
                            "ministry",
                            "keywords^2"
                        ],
                        "type": "best_fields",
                        "fuzziness": "AUTO"
                    }
                }
            ]
            
            # Add filters
            filter_clauses = [{"term": {"is_active": True}}]
            if filters:
                for key, value in filters.items():
                    filter_clauses.append({"term": {key: value}})
            
            search_body = {
                "query": {
                    "bool": {
                        "must": must_clauses,
                        "filter": filter_clauses
                    }
                },
                "from": offset,
                "size": limit,
                "sort": [
                    {"_score": {"order": "desc"}},
                    {"created_at": {"order": "desc"}}
                ]
            }
            
            response = await self._client.search(
                index=index_name,
                body=search_body
            )
            
            results = []
            for hit in response['hits']['hits']:
                result = hit['_source']
                result['_score'] = hit['_score']
                results.append(result)
            
            return results
        except Exception as e:
            logger.error(f"Failed to search schemes: {e}")
            return []
    
    async def search_jobs(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Search job opportunities."""
        try:
            index_name = self._get_index_name("jobs")
            
            # Build query
            must_clauses = [
                {
                    "multi_match": {
                        "query": query,
                        "fields": [
                            "title.te^3",
                            "title.hi^3",
                            "organization^2",
                            "location",
                            "qualifications",
                            "skills_required^2"
                        ],
                        "type": "best_fields",
                        "fuzziness": "AUTO"
                    }
                }
            ]
            
            # Add filters
            filter_clauses = [{"term": {"is_active": True}}]
            if filters:
                for key, value in filters.items():
                    filter_clauses.append({"term": {key: value}})
            
            search_body = {
                "query": {
                    "bool": {
                        "must": must_clauses,
                        "filter": filter_clauses
                    }
                },
                "from": offset,
                "size": limit,
                "sort": [
                    {"_score": {"order": "desc"}},
                    {"application_deadline": {"order": "asc"}},
                    {"created_at": {"order": "desc"}}
                ]
            }
            
            response = await self._client.search(
                index=index_name,
                body=search_body
            )
            
            results = []
            for hit in response['hits']['hits']:
                result = hit['_source']
                result['_score'] = hit['_score']
                results.append(result)
            
            return results
        except Exception as e:
            logger.error(f"Failed to search jobs: {e}")
            return []
    
    async def search_education_programs(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Search education programs."""
        try:
            index_name = self._get_index_name("education")
            
            # Build query
            must_clauses = [
                {
                    "multi_match": {
                        "query": query,
                        "fields": [
                            "name.te^3",
                            "name.hi^3",
                            "institution^2",
                            "level",
                            "program_type"
                        ],
                        "type": "best_fields",
                        "fuzziness": "AUTO"
                    }
                }
            ]
            
            # Add filters
            filter_clauses = [{"term": {"is_active": True}}]
            if filters:
                for key, value in filters.items():
                    filter_clauses.append({"term": {key: value}})
            
            search_body = {
                "query": {
                    "bool": {
                        "must": must_clauses,
                        "filter": filter_clauses
                    }
                },
                "from": offset,
                "size": limit,
                "sort": [
                    {"_score": {"order": "desc"}},
                    {"created_at": {"order": "desc"}}
                ]
            }
            
            response = await self._client.search(
                index=index_name,
                body=search_body
            )
            
            results = []
            for hit in response['hits']['hits']:
                result = hit['_source']
                result['_score'] = hit['_score']
                results.append(result)
            
            return results
        except Exception as e:
            logger.error(f"Failed to search education programs: {e}")
            return []
    
    async def search_skill_programs(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Search skill programs."""
        try:
            index_name = self._get_index_name("skills")
            
            # Build query
            must_clauses = [
                {
                    "multi_match": {
                        "query": query,
                        "fields": [
                            "name.te^3",
                            "name.hi^3",
                            "provider^2",
                            "category^2",
                            "skill_level"
                        ],
                        "type": "best_fields",
                        "fuzziness": "AUTO"
                    }
                }
            ]
            
            # Add filters
            filter_clauses = [{"term": {"is_active": True}}]
            if filters:
                for key, value in filters.items():
                    filter_clauses.append({"term": {key: value}})
            
            search_body = {
                "query": {
                    "bool": {
                        "must": must_clauses,
                        "filter": filter_clauses
                    }
                },
                "from": offset,
                "size": limit,
                "sort": [
                    {"_score": {"order": "desc"}},
                    {"created_at": {"order": "desc"}}
                ]
            }
            
            response = await self._client.search(
                index=index_name,
                body=search_body
            )
            
            results = []
            for hit in response['hits']['hits']:
                result = hit['_source']
                result['_score'] = hit['_score']
                results.append(result)
            
            return results
        except Exception as e:
            logger.error(f"Failed to search skill programs: {e}")
            return []
    
    async def delete_document(self, entity_type: str, doc_id: str) -> bool:
        """Delete a document from index."""
        try:
            index_name = self._get_index_name(entity_type)
            await self._client.delete(index=index_name, id=doc_id)
            logger.info(f"Deleted document {doc_id} from {entity_type}")
            return True
        except NotFoundError:
            logger.warning(f"Document {doc_id} not found in {entity_type}")
            return False
        except Exception as e:
            logger.error(f"Failed to delete document {doc_id}: {e}")
            return False
    
    async def health_check(self) -> bool:
        """Check Elasticsearch health."""
        try:
            if not self._initialized or not self._client:
                return False
            
            health = await self._client.cluster.health()
            return health['status'] in ['green', 'yellow']
        except Exception as e:
            logger.error(f"Elasticsearch health check failed: {e}")
            return False


# Singleton instance
_search_service: Optional[SearchService] = None


def get_search_service() -> SearchService:
    """Get or create search service singleton."""
    global _search_service
    if _search_service is None:
        _search_service = SearchService()
    return _search_service
