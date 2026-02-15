"""Security utilities for GramSathi AI."""

import re
import hashlib
import secrets
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from cryptography.fernet import Fernet

from gramsathi_ai.core.config import get_config


# Password hashing context with truncate_error disabled to handle long passwords
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__truncate_error=False  # Allow automatic truncation for passwords > 72 bytes
)


class SecurityManager:
    """Manages security operations including encryption, hashing, and token generation."""
    
    def __init__(self):
        """Initialize security manager."""
        self.config = get_config()
        self._fernet = None
    
    @property
    def fernet(self) -> Fernet:
        """Get or create Fernet cipher for encryption."""
        if self._fernet is None:
            # Derive a valid Fernet key from the secret key
            key = hashlib.sha256(self.config.security.secret_key.encode()).digest()
            import base64
            fernet_key = base64.urlsafe_b64encode(key)
            self._fernet = Fernet(fernet_key)
        return self._fernet
    
    def hash_password(self, password: str) -> str:
        """
        Hash a password using bcrypt.
        
        Args:
            password: Plain text password
            
        Returns:
            Hashed password
            
        Note:
            Bcrypt has a 72-byte limit. Passwords longer than 72 bytes
            are truncated to ensure compatibility.
        """
        # Bcrypt has a 72-byte limit, truncate if necessary
        if len(password.encode('utf-8')) > 72:
            password = password.encode('utf-8')[:72].decode('utf-8', errors='ignore')
        return pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash.
        
        Args:
            plain_password: Plain text password
            hashed_password: Hashed password to verify against
            
        Returns:
            True if password matches, False otherwise
            
        Note:
            Bcrypt has a 72-byte limit. Passwords longer than 72 bytes
            are truncated to ensure compatibility.
        """
        # Bcrypt has a 72-byte limit, truncate if necessary
        if len(plain_password.encode('utf-8')) > 72:
            plain_password = plain_password.encode('utf-8')[:72].decode('utf-8', errors='ignore')
        return pwd_context.verify(plain_password, hashed_password)
    
    def create_access_token(
        self, 
        data: Dict[str, Any], 
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create a JWT access token.
        
        Args:
            data: Data to encode in the token
            expires_delta: Optional expiration time delta
            
        Returns:
            Encoded JWT token
        """
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=self.config.security.access_token_expire_minutes
            )
        
        to_encode.update({"exp": expire, "iat": datetime.utcnow()})
        
        encoded_jwt = jwt.encode(
            to_encode,
            self.config.security.secret_key,
            algorithm=self.config.security.algorithm
        )
        
        return encoded_jwt
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Verify and decode a JWT token.
        
        Args:
            token: JWT token to verify
            
        Returns:
            Decoded token data if valid, None otherwise
        """
        try:
            payload = jwt.decode(
                token,
                self.config.security.secret_key,
                algorithms=[self.config.security.algorithm]
            )
            return payload
        except JWTError:
            return None
    
    def encrypt_data(self, data: str) -> str:
        """
        Encrypt sensitive data.
        
        Args:
            data: Plain text data to encrypt
            
        Returns:
            Encrypted data as base64 string
        """
        encrypted = self.fernet.encrypt(data.encode())
        return encrypted.decode()
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """
        Decrypt encrypted data.
        
        Args:
            encrypted_data: Encrypted data as base64 string
            
        Returns:
            Decrypted plain text data
        """
        decrypted = self.fernet.decrypt(encrypted_data.encode())
        return decrypted.decode()
    
    def generate_api_key(self) -> str:
        """
        Generate a secure API key.
        
        Returns:
            Random API key
        """
        return secrets.token_urlsafe(32)
    
    def hash_data(self, data: str) -> str:
        """
        Create a SHA-256 hash of data.
        
        Args:
            data: Data to hash
            
        Returns:
            Hexadecimal hash string
        """
        return hashlib.sha256(data.encode()).hexdigest()


class PIIDetector:
    """Detects and removes personally identifiable information (PII)."""
    
    # Regex patterns for common PII
    PATTERNS = {
        'email': re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
        'phone_indian': re.compile(r'\b(?:\+91|0)?[6-9]\d{9}\b'),
        'phone_international': re.compile(r'\b\+\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}\b'),
        'aadhaar': re.compile(r'\b\d{4}\s?\d{4}\s?\d{4}\b'),
        'pan': re.compile(r'\b[A-Z]{5}\d{4}[A-Z]\b'),
        'credit_card': re.compile(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b'),
        'ip_address': re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b'),
        'url': re.compile(r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&/=]*)'),
    }
    
    # Replacement tokens
    REPLACEMENTS = {
        'email': '[EMAIL]',
        'phone_indian': '[PHONE]',
        'phone_international': '[PHONE]',
        'aadhaar': '[AADHAAR]',
        'pan': '[PAN]',
        'credit_card': '[CARD]',
        'ip_address': '[IP]',
        'url': '[URL]',
    }
    
    @classmethod
    def detect_pii(cls, text: str) -> List[Dict[str, Any]]:
        """
        Detect PII in text.
        
        Args:
            text: Text to scan for PII
            
        Returns:
            List of detected PII items with type and position
        """
        detected = []
        
        for pii_type, pattern in cls.PATTERNS.items():
            for match in pattern.finditer(text):
                detected.append({
                    'type': pii_type,
                    'value': match.group(),
                    'start': match.start(),
                    'end': match.end()
                })
        
        return detected
    
    @classmethod
    def remove_pii(cls, text: str, replacement_map: Optional[Dict[str, str]] = None) -> str:
        """
        Remove PII from text by replacing with tokens.
        
        Args:
            text: Text to sanitize
            replacement_map: Optional custom replacement tokens
            
        Returns:
            Sanitized text with PII removed
        """
        if replacement_map is None:
            replacement_map = cls.REPLACEMENTS
        
        sanitized = text
        
        # Replace in order of specificity (more specific patterns first)
        for pii_type in ['aadhaar', 'pan', 'credit_card', 'email', 
                         'phone_indian', 'phone_international', 'url', 'ip_address']:
            if pii_type in cls.PATTERNS:
                pattern = cls.PATTERNS[pii_type]
                replacement = replacement_map.get(pii_type, cls.REPLACEMENTS[pii_type])
                sanitized = pattern.sub(replacement, sanitized)
        
        return sanitized
    
    @classmethod
    def has_pii(cls, text: str) -> bool:
        """
        Check if text contains any PII.
        
        Args:
            text: Text to check
            
        Returns:
            True if PII detected, False otherwise
        """
        return len(cls.detect_pii(text)) > 0


class DataAnonymizer:
    """Anonymizes user data and interaction metadata."""
    
    def __init__(self):
        """Initialize data anonymizer."""
        self.security_manager = SecurityManager()
    
    def anonymize_user_id(self, user_id: str) -> str:
        """
        Create an anonymous hash of a user ID.
        
        Args:
            user_id: Original user ID
            
        Returns:
            Anonymized user ID hash
        """
        return self.security_manager.hash_data(user_id)
    
    def anonymize_session_id(self, session_id: str) -> str:
        """
        Create an anonymous hash of a session ID.
        
        Args:
            session_id: Original session ID
            
        Returns:
            Anonymized session ID hash
        """
        return self.security_manager.hash_data(session_id)
    
    def anonymize_ip_address(self, ip_address: str) -> str:
        """
        Anonymize an IP address by masking the last octet.
        
        Args:
            ip_address: Original IP address
            
        Returns:
            Anonymized IP address
        """
        parts = ip_address.split('.')
        if len(parts) == 4:
            # Mask last octet for IPv4
            return f"{parts[0]}.{parts[1]}.{parts[2]}.0"
        else:
            # For IPv6 or invalid, return hash
            return self.security_manager.hash_data(ip_address)[:16]
    
    def anonymize_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Anonymize user metadata.
        
        Args:
            metadata: Original metadata dictionary
            
        Returns:
            Anonymized metadata dictionary
        """
        anonymized = metadata.copy()
        
        # Remove or anonymize sensitive fields
        if 'user_id' in anonymized:
            anonymized['user_id'] = self.anonymize_user_id(anonymized['user_id'])
        
        if 'session_id' in anonymized:
            anonymized['session_id'] = self.anonymize_session_id(anonymized['session_id'])
        
        if 'ip_address' in anonymized:
            anonymized['ip_address'] = self.anonymize_ip_address(anonymized['ip_address'])
        
        if 'ipAddress' in anonymized:
            anonymized['ipAddress'] = self.anonymize_ip_address(anonymized['ipAddress'])
        
        # Remove fields that shouldn't be stored
        fields_to_remove = ['email', 'phone', 'name', 'address', 'location']
        for field in fields_to_remove:
            anonymized.pop(field, None)
        
        return anonymized
    
    def sanitize_query_text(self, text: str) -> str:
        """
        Sanitize query text by removing PII.
        
        Args:
            text: Original query text
            
        Returns:
            Sanitized query text
        """
        return PIIDetector.remove_pii(text)
    
    def should_log_query(self, text: str) -> bool:
        """
        Determine if a query should be logged based on PII content.
        
        Args:
            text: Query text to check
            
        Returns:
            True if safe to log, False if contains PII
        """
        config = get_config()
        
        # If logging is disabled, don't log
        if not config.security.log_user_queries:
            return False
        
        # If anonymization is enabled, check for PII
        if config.security.anonymize_logs:
            return not PIIDetector.has_pii(text)
        
        return True


# Singleton instances
_security_manager: Optional[SecurityManager] = None
_data_anonymizer: Optional[DataAnonymizer] = None


def get_security_manager() -> SecurityManager:
    """Get singleton security manager instance."""
    global _security_manager
    if _security_manager is None:
        _security_manager = SecurityManager()
    return _security_manager


def get_data_anonymizer() -> DataAnonymizer:
    """Get singleton data anonymizer instance."""
    global _data_anonymizer
    if _data_anonymizer is None:
        _data_anonymizer = DataAnonymizer()
    return _data_anonymizer
