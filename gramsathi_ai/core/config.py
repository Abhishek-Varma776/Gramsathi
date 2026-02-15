"""Configuration management for GramSathi AI."""

import os
from typing import Dict, List, Optional, Any
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings
from functools import lru_cache


class SpeechConfig(BaseSettings):
    """Speech processing configuration."""
    
    # Google Cloud Speech-to-Text
    google_cloud_project_id: Optional[str] = None
    google_cloud_credentials_path: Optional[str] = None
    google_stt_model: str = "chirp_3"
    google_stt_language_codes: List[str] = ["te-IN", "hi-IN"]
    
    # Azure Speech Services (fallback)
    azure_speech_key: Optional[str] = None
    azure_speech_region: Optional[str] = None
    azure_stt_language_codes: List[str] = ["te-IN", "hi-IN"]
    
    # Text-to-Speech
    google_tts_voices: Dict[str, str] = {
        "te": "te-IN-Standard-A",
        "hi": "hi-IN-Neural2-A"
    }
    azure_tts_voices: Dict[str, str] = {
        "te": "te-IN-ShrutiNeural", 
        "hi": "hi-IN-SwaraNeural"
    }
    
    # Audio processing
    audio_sample_rate: int = 16000
    audio_encoding: str = "LINEAR16"
    max_audio_duration: int = 60  # seconds
    max_audio_size: int = 10 * 1024 * 1024  # 10MB
    max_text_length: int = 5000  # characters for TTS
    
    class Config:
        env_prefix = "SPEECH_"


class AIConfig(BaseSettings):
    """AI and language model configuration."""
    
    # OpenAI Configuration
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4"
    openai_max_tokens: int = 500
    openai_temperature: float = 0.7
    
    # Azure OpenAI (alternative)
    azure_openai_endpoint: Optional[str] = None
    azure_openai_key: Optional[str] = None
    azure_openai_deployment: Optional[str] = None
    azure_openai_api_version: str = "2023-12-01-preview"
    
    # Google Gemini (alternative)
    google_gemini_api_key: Optional[str] = None
    google_gemini_model: str = "gemini-pro"
    
    # Response generation
    max_response_length: int = 300  # words
    response_timeout: int = 30  # seconds
    include_sources: bool = True
    max_follow_up_questions: int = 3
    
    class Config:
        env_prefix = "AI_"


class DatabaseConfig(BaseSettings):
    """Database and storage configuration."""
    
    # MongoDB
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "gramsathi_ai"
    mongodb_connection_timeout: int = 10000  # milliseconds
    
    # Elasticsearch
    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_index_prefix: str = "gramsathi"
    elasticsearch_timeout: int = 30
    
    # Redis (caching)
    redis_url: str = "redis://localhost:6379"
    redis_db: int = 0
    redis_timeout: int = 5
    cache_ttl: int = 3600  # seconds (1 hour)
    
    # File storage
    file_storage_type: str = "local"  # local, s3, azure_blob
    file_storage_bucket: Optional[str] = None
    file_storage_region: Optional[str] = None
    max_file_size: int = 50 * 1024 * 1024  # 50MB
    
    class Config:
        env_prefix = "DB_"


class SecurityConfig(BaseSettings):
    """Security and privacy configuration."""
    
    # Encryption
    secret_key: str = Field(default="test_secret_key_32_characters_minimum_length_required", min_length=32)
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # HTTPS and SSL
    ssl_cert_path: Optional[str] = None
    ssl_key_path: Optional[str] = None
    force_https: bool = True
    
    # CORS
    cors_origins: List[str] = ["*"]
    cors_methods: List[str] = ["GET", "POST", "PUT", "DELETE"]
    cors_headers: List[str] = ["*"]
    
    # Rate limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 3600  # seconds (1 hour)
    
    # Privacy
    log_user_queries: bool = False
    anonymize_logs: bool = True
    data_retention_days: int = 30
    
    @field_validator('secret_key')
    @classmethod
    def validate_secret_key(cls, v):
        """Ensure secret key is sufficiently long."""
        if len(v) < 32:
            raise ValueError("Secret key must be at least 32 characters long")
        return v
    
    class Config:
        env_prefix = "SECURITY_"


class MonitoringConfig(BaseSettings):
    """Monitoring and logging configuration."""
    
    # Logging
    log_level: str = "INFO"
    log_format: str = "json"
    log_file_path: Optional[str] = None
    log_max_size: int = 100 * 1024 * 1024  # 100MB
    log_backup_count: int = 5
    
    # Metrics
    enable_metrics: bool = True
    metrics_port: int = 8080
    metrics_path: str = "/metrics"
    
    # Health checks
    health_check_interval: int = 30  # seconds
    health_check_timeout: int = 5  # seconds
    
    # Performance monitoring
    enable_tracing: bool = True
    trace_sample_rate: float = 0.1
    slow_query_threshold: float = 1.0  # seconds
    
    class Config:
        env_prefix = "MONITORING_"


class AppConfig(BaseSettings):
    """Main application configuration."""
    
    # Application
    app_name: str = "GramSathi AI"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = False
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_prefix: str = "/api/v1"
    api_docs_url: str = "/docs"
    
    # Serverless
    is_serverless: bool = False
    function_timeout: int = 300  # seconds
    max_concurrent_requests: int = 100
    
    # Feature flags
    enable_voice_interface: bool = True
    enable_text_fallback: bool = True
    enable_conversation_context: bool = True
    enable_analytics: bool = True
    
    # Language support
    supported_languages: List[str] = ["te", "hi"]
    default_language: str = "hi"
    
    @field_validator('environment')
    @classmethod
    def validate_environment(cls, v):
        """Validate environment value."""
        valid_envs = ["development", "staging", "production"]
        if v not in valid_envs:
            raise ValueError(f"Environment must be one of {valid_envs}")
        return v
    
    class Config:
        env_prefix = "APP_"


class Settings(BaseSettings):
    """Main settings class combining all configuration sections."""
    
    app: AppConfig = Field(default_factory=AppConfig)
    speech: SpeechConfig = Field(default_factory=SpeechConfig)
    ai: AIConfig = Field(default_factory=AIConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)
    monitoring: MonitoringConfig = Field(default_factory=MonitoringConfig)
    
    model_config = {
        "extra": "ignore",
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "env_nested_delimiter": "__"
    }
    
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.app.environment == "production"
    
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.app.environment == "development"
    
    def get_database_url(self) -> str:
        """Get the appropriate database URL."""
        return self.database.mongodb_url
    
    def get_cache_url(self) -> str:
        """Get the cache (Redis) URL."""
        return self.database.redis_url
    
    def get_supported_languages(self) -> List[str]:
        """Get list of supported language codes."""
        return self.app.supported_languages


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Convenience function to get settings
def get_config() -> Settings:
    """Get application configuration."""
    return get_settings()