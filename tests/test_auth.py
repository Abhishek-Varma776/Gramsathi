"""Unit tests for authentication utilities."""

import pytest
from datetime import timedelta

from gramsathi_ai.utils.auth import (
    TokenData,
    ServiceCredentials,
    create_service_token,
    verify_service_token,
    APIKeyAuth,
    get_api_key_auth
)


class TestServiceAuthentication:
    """Tests for service authentication."""
    
    def test_create_service_token(self):
        """Test service token creation."""
        token = create_service_token(
            service_id="test-service-1",
            service_name="orchestrator"
        )
        
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_create_service_token_with_scopes(self):
        """Test service token creation with custom scopes."""
        token = create_service_token(
            service_id="test-service-1",
            service_name="orchestrator",
            scopes=["read:knowledge", "write:logs"]
        )
        
        assert isinstance(token, str)
    
    def test_verify_service_token(self):
        """Test service token verification."""
        token = create_service_token(
            service_id="test-service-1",
            service_name="orchestrator"
        )
        
        credentials = verify_service_token(token)
        
        assert credentials is not None
        assert credentials.service_id == "test-service-1"
        assert credentials.service_name == "orchestrator"
        assert isinstance(credentials.scopes, list)
    
    def test_verify_invalid_token(self):
        """Test verification of invalid token."""
        credentials = verify_service_token("invalid_token")
        
        assert credentials is None
    
    def test_service_token_with_default_scopes(self):
        """Test that service tokens get default scopes."""
        token = create_service_token(
            service_id="test-service-1",
            service_name="orchestrator"
        )
        
        credentials = verify_service_token(token)
        
        assert credentials is not None
        assert len(credentials.scopes) > 0
        assert "read:knowledge" in credentials.scopes


class TestAPIKeyAuth:
    """Tests for API key authentication."""
    
    def test_create_api_key(self):
        """Test API key creation."""
        auth = APIKeyAuth()
        
        api_key = auth.create_api_key(
            client_id="test-client",
            scopes=["read:knowledge"]
        )
        
        assert isinstance(api_key, str)
        assert len(api_key) > 0
    
    def test_verify_api_key(self):
        """Test API key verification."""
        auth = APIKeyAuth()
        
        api_key = auth.create_api_key(
            client_id="test-client",
            scopes=["read:knowledge"]
        )
        
        key_info = auth.verify_api_key(api_key)
        
        assert key_info is not None
        assert key_info["client_id"] == "test-client"
        assert key_info["scopes"] == ["read:knowledge"]
    
    def test_verify_invalid_api_key(self):
        """Test verification of invalid API key."""
        auth = APIKeyAuth()
        
        key_info = auth.verify_api_key("invalid_key")
        
        assert key_info is None
    
    def test_revoke_api_key(self):
        """Test API key revocation."""
        auth = APIKeyAuth()
        
        api_key = auth.create_api_key(
            client_id="test-client",
            scopes=["read:knowledge"]
        )
        
        # Verify key works
        assert auth.verify_api_key(api_key) is not None
        
        # Revoke key
        revoked = auth.revoke_api_key(api_key)
        assert revoked is True
        
        # Verify key no longer works
        assert auth.verify_api_key(api_key) is None
    
    def test_revoke_nonexistent_key(self):
        """Test revoking a non-existent key."""
        auth = APIKeyAuth()
        
        revoked = auth.revoke_api_key("nonexistent_key")
        
        assert revoked is False
    
    def test_api_key_last_used_updated(self):
        """Test that last_used timestamp is updated."""
        auth = APIKeyAuth()
        
        api_key = auth.create_api_key(
            client_id="test-client",
            scopes=["read:knowledge"]
        )
        
        # First verification
        key_info1 = auth.verify_api_key(api_key)
        assert key_info1["last_used"] is not None
        
        # Second verification should update last_used
        import time
        time.sleep(0.1)
        key_info2 = auth.verify_api_key(api_key)
        
        assert key_info2["last_used"] >= key_info1["last_used"]


class TestSingletons:
    """Tests for singleton instances."""
    
    def test_get_api_key_auth_singleton(self):
        """Test API key auth singleton."""
        auth1 = get_api_key_auth()
        auth2 = get_api_key_auth()
        
        assert auth1 is auth2
