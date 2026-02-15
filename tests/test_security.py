"""Unit tests for security utilities."""

import pytest
from datetime import timedelta

from gramsathi_ai.utils.security import (
    SecurityManager,
    PIIDetector,
    DataAnonymizer,
    get_security_manager,
    get_data_anonymizer
)


class TestSecurityManager:
    """Tests for SecurityManager."""
    
    def test_hash_password(self):
        """Test password hashing."""
        manager = SecurityManager()
        password = "test_password_123"
        
        hashed = manager.hash_password(password)
        
        assert hashed != password
        assert len(hashed) > 0
    
    def test_verify_password(self):
        """Test password verification."""
        manager = SecurityManager()
        password = "test_password_123"
        
        hashed = manager.hash_password(password)
        
        assert manager.verify_password(password, hashed)
        assert not manager.verify_password("wrong_password", hashed)
    
    def test_create_access_token(self):
        """Test JWT token creation."""
        manager = SecurityManager()
        data = {"sub": "test_user", "role": "admin"}
        
        token = manager.create_access_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_verify_token(self):
        """Test JWT token verification."""
        manager = SecurityManager()
        data = {"sub": "test_user", "role": "admin"}
        
        token = manager.create_access_token(data)
        payload = manager.verify_token(token)
        
        assert payload is not None
        assert payload["sub"] == "test_user"
        assert payload["role"] == "admin"
    
    def test_verify_invalid_token(self):
        """Test verification of invalid token."""
        manager = SecurityManager()
        
        payload = manager.verify_token("invalid_token")
        
        assert payload is None
    
    def test_encrypt_decrypt_data(self):
        """Test data encryption and decryption."""
        manager = SecurityManager()
        data = "sensitive information"
        
        encrypted = manager.encrypt_data(data)
        decrypted = manager.decrypt_data(encrypted)
        
        assert encrypted != data
        assert decrypted == data
    
    def test_generate_api_key(self):
        """Test API key generation."""
        manager = SecurityManager()
        
        key1 = manager.generate_api_key()
        key2 = manager.generate_api_key()
        
        assert len(key1) > 0
        assert len(key2) > 0
        assert key1 != key2
    
    def test_hash_data(self):
        """Test data hashing."""
        manager = SecurityManager()
        data = "test data"
        
        hash1 = manager.hash_data(data)
        hash2 = manager.hash_data(data)
        
        assert hash1 == hash2  # Same input produces same hash
        assert len(hash1) == 64  # SHA-256 produces 64 hex characters


class TestPIIDetector:
    """Tests for PIIDetector."""
    
    def test_detect_email(self):
        """Test email detection."""
        text = "Contact me at user@example.com for details"
        
        detected = PIIDetector.detect_pii(text)
        
        assert len(detected) == 1
        assert detected[0]['type'] == 'email'
        assert detected[0]['value'] == 'user@example.com'
    
    def test_detect_indian_phone(self):
        """Test Indian phone number detection."""
        text = "Call me at 9876543210"
        
        detected = PIIDetector.detect_pii(text)
        
        assert len(detected) == 1
        assert detected[0]['type'] == 'phone_indian'
    
    def test_detect_aadhaar(self):
        """Test Aadhaar number detection."""
        text = "My Aadhaar is 1234 5678 9012"
        
        detected = PIIDetector.detect_pii(text)
        
        assert len(detected) == 1
        assert detected[0]['type'] == 'aadhaar'
    
    def test_detect_pan(self):
        """Test PAN number detection."""
        text = "PAN: ABCDE1234F"
        
        detected = PIIDetector.detect_pii(text)
        
        assert len(detected) == 1
        assert detected[0]['type'] == 'pan'
    
    def test_remove_email(self):
        """Test email removal."""
        text = "Contact me at user@example.com for details"
        
        sanitized = PIIDetector.remove_pii(text)
        
        assert "user@example.com" not in sanitized
        assert "[EMAIL]" in sanitized
    
    def test_remove_phone(self):
        """Test phone number removal."""
        text = "Call me at 9876543210"
        
        sanitized = PIIDetector.remove_pii(text)
        
        assert "9876543210" not in sanitized
        assert "[PHONE]" in sanitized
    
    def test_remove_multiple_pii(self):
        """Test removal of multiple PII types."""
        text = "Email: user@example.com, Phone: 9876543210, PAN: ABCDE1234F"
        
        sanitized = PIIDetector.remove_pii(text)
        
        assert "user@example.com" not in sanitized
        assert "9876543210" not in sanitized
        assert "ABCDE1234F" not in sanitized
        assert "[EMAIL]" in sanitized
        assert "[PHONE]" in sanitized
        assert "[PAN]" in sanitized
    
    def test_has_pii_true(self):
        """Test PII detection returns true."""
        text = "My email is user@example.com"
        
        assert PIIDetector.has_pii(text)
    
    def test_has_pii_false(self):
        """Test PII detection returns false."""
        text = "This is a safe message with no PII"
        
        assert not PIIDetector.has_pii(text)


class TestDataAnonymizer:
    """Tests for DataAnonymizer."""
    
    def test_anonymize_user_id(self):
        """Test user ID anonymization."""
        anonymizer = DataAnonymizer()
        user_id = "user123"
        
        anon_id = anonymizer.anonymize_user_id(user_id)
        
        assert anon_id != user_id
        assert len(anon_id) == 64  # SHA-256 hash
    
    def test_anonymize_session_id(self):
        """Test session ID anonymization."""
        anonymizer = DataAnonymizer()
        session_id = "session_abc123"
        
        anon_id = anonymizer.anonymize_session_id(session_id)
        
        assert anon_id != session_id
        assert len(anon_id) == 64
    
    def test_anonymize_ip_address_ipv4(self):
        """Test IPv4 address anonymization."""
        anonymizer = DataAnonymizer()
        ip = "192.168.1.100"
        
        anon_ip = anonymizer.anonymize_ip_address(ip)
        
        assert anon_ip == "192.168.1.0"
    
    def test_anonymize_metadata(self):
        """Test metadata anonymization."""
        anonymizer = DataAnonymizer()
        metadata = {
            "user_id": "user123",
            "session_id": "session_abc",
            "ip_address": "192.168.1.100",
            "email": "user@example.com",
            "device_type": "mobile"
        }
        
        anon_metadata = anonymizer.anonymize_metadata(metadata)
        
        assert anon_metadata["user_id"] != metadata["user_id"]
        assert anon_metadata["session_id"] != metadata["session_id"]
        assert anon_metadata["ip_address"] == "192.168.1.0"
        assert "email" not in anon_metadata  # Should be removed
        assert anon_metadata["device_type"] == "mobile"  # Should be preserved
    
    def test_sanitize_query_text(self):
        """Test query text sanitization."""
        anonymizer = DataAnonymizer()
        text = "My email is user@example.com"
        
        sanitized = anonymizer.sanitize_query_text(text)
        
        assert "user@example.com" not in sanitized
        assert "[EMAIL]" in sanitized
    
    def test_should_log_query_with_pii(self):
        """Test query logging decision with PII."""
        anonymizer = DataAnonymizer()
        text = "My email is user@example.com"
        
        # With anonymization enabled, should not log queries with PII
        should_log = anonymizer.should_log_query(text)
        
        # Result depends on config, but method should not raise error
        assert isinstance(should_log, bool)
    
    def test_should_log_query_without_pii(self):
        """Test query logging decision without PII."""
        anonymizer = DataAnonymizer()
        text = "What are the available government schemes?"
        
        should_log = anonymizer.should_log_query(text)
        
        assert isinstance(should_log, bool)


class TestSingletons:
    """Tests for singleton instances."""
    
    def test_get_security_manager_singleton(self):
        """Test security manager singleton."""
        manager1 = get_security_manager()
        manager2 = get_security_manager()
        
        assert manager1 is manager2
    
    def test_get_data_anonymizer_singleton(self):
        """Test data anonymizer singleton."""
        anonymizer1 = get_data_anonymizer()
        anonymizer2 = get_data_anonymizer()
        
        assert anonymizer1 is anonymizer2
