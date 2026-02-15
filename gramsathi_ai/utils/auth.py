"""Authentication and authorization utilities for GramSathi AI."""

from typing import Optional, List
from datetime import datetime, timedelta
from fastapi import HTTPException, Security, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from gramsathi_ai.utils.security import get_security_manager


# Security scheme
security_scheme = HTTPBearer(auto_error=False)


class TokenData(BaseModel):
    """Token payload data."""
    sub: str  # Subject (user/service ID)
    scopes: List[str] = []  # Permissions/scopes
    exp: Optional[datetime] = None  # Expiration
    iat: Optional[datetime] = None  # Issued at


class ServiceCredentials(BaseModel):
    """Service authentication credentials."""
    service_id: str
    service_name: str
    scopes: List[str]


# Service roles and their permissions
SERVICE_SCOPES = {
    'orchestrator': ['read:knowledge', 'write:logs', 'read:cache', 'write:cache'],
    'speech_processor': ['read:audio', 'write:transcripts'],
    'ai_reasoner': ['read:knowledge', 'write:responses'],
    'knowledge_base': ['read:knowledge', 'write:knowledge'],
    'admin': ['*'],  # All permissions
}


def create_service_token(
    service_id: str,
    service_name: str,
    scopes: Optional[List[str]] = None,
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Create an authentication token for a service.
    
    Args:
        service_id: Unique service identifier
        service_name: Service name (e.g., 'orchestrator', 'speech_processor')
        scopes: Optional list of permission scopes
        expires_delta: Optional expiration time delta
        
    Returns:
        JWT token string
    """
    security_manager = get_security_manager()
    
    # Get default scopes for service if not provided
    if scopes is None:
        scopes = SERVICE_SCOPES.get(service_name, [])
    
    token_data = {
        'sub': service_id,
        'service_name': service_name,
        'scopes': scopes,
        'type': 'service'
    }
    
    return security_manager.create_access_token(token_data, expires_delta)


def verify_service_token(token: str) -> Optional[ServiceCredentials]:
    """
    Verify a service authentication token.
    
    Args:
        token: JWT token to verify
        
    Returns:
        ServiceCredentials if valid, None otherwise
    """
    security_manager = get_security_manager()
    payload = security_manager.verify_token(token)
    
    if payload is None:
        return None
    
    # Verify it's a service token
    if payload.get('type') != 'service':
        return None
    
    return ServiceCredentials(
        service_id=payload.get('sub', ''),
        service_name=payload.get('service_name', ''),
        scopes=payload.get('scopes', [])
    )


async def get_current_service(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security_scheme)
) -> Optional[ServiceCredentials]:
    """
    Dependency to get current authenticated service from request.
    
    Args:
        credentials: HTTP authorization credentials
        
    Returns:
        ServiceCredentials if authenticated, None otherwise
        
    Raises:
        HTTPException: If authentication fails
    """
    if credentials is None:
        return None
    
    service = verify_service_token(credentials.credentials)
    
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return service


async def require_service_auth(
    credentials: HTTPAuthorizationCredentials = Security(security_scheme)
) -> ServiceCredentials:
    """
    Dependency that requires service authentication.
    
    Args:
        credentials: HTTP authorization credentials
        
    Returns:
        ServiceCredentials
        
    Raises:
        HTTPException: If authentication fails or is missing
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    service = verify_service_token(credentials.credentials)
    
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return service


def require_scopes(required_scopes: List[str]):
    """
    Dependency factory that requires specific scopes.
    
    Args:
        required_scopes: List of required permission scopes
        
    Returns:
        Dependency function
    """
    async def check_scopes(
        service: ServiceCredentials = Depends(require_service_auth)
    ) -> ServiceCredentials:
        """Check if service has required scopes."""
        # Admin scope grants all permissions
        if '*' in service.scopes:
            return service
        
        # Check if service has all required scopes
        for scope in required_scopes:
            if scope not in service.scopes:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient permissions. Required scope: {scope}"
                )
        
        return service
    
    return check_scopes


class APIKeyAuth:
    """API key authentication for external clients."""
    
    def __init__(self):
        """Initialize API key auth."""
        self.security_manager = get_security_manager()
        # In production, these would be stored in a database
        self._api_keys = {}
    
    def create_api_key(self, client_id: str, scopes: List[str]) -> str:
        """
        Create a new API key for a client.
        
        Args:
            client_id: Client identifier
            scopes: Permission scopes for the key
            
        Returns:
            API key string
        """
        api_key = self.security_manager.generate_api_key()
        key_hash = self.security_manager.hash_data(api_key)
        
        self._api_keys[key_hash] = {
            'client_id': client_id,
            'scopes': scopes,
            'created_at': datetime.utcnow(),
            'last_used': None
        }
        
        return api_key
    
    def verify_api_key(self, api_key: str) -> Optional[dict]:
        """
        Verify an API key.
        
        Args:
            api_key: API key to verify
            
        Returns:
            Key info if valid, None otherwise
        """
        key_hash = self.security_manager.hash_data(api_key)
        key_info = self._api_keys.get(key_hash)
        
        if key_info:
            # Update last used timestamp
            key_info['last_used'] = datetime.utcnow()
        
        return key_info
    
    def revoke_api_key(self, api_key: str) -> bool:
        """
        Revoke an API key.
        
        Args:
            api_key: API key to revoke
            
        Returns:
            True if revoked, False if not found
        """
        key_hash = self.security_manager.hash_data(api_key)
        if key_hash in self._api_keys:
            del self._api_keys[key_hash]
            return True
        return False


# Singleton instance
_api_key_auth: Optional[APIKeyAuth] = None


def get_api_key_auth() -> APIKeyAuth:
    """Get singleton API key auth instance."""
    global _api_key_auth
    if _api_key_auth is None:
        _api_key_auth = APIKeyAuth()
    return _api_key_auth
