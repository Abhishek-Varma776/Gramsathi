# Security and Privacy Protection

This document describes the security and privacy features implemented in GramSathi AI.

## Overview

GramSathi AI implements comprehensive security and privacy protection measures to ensure:
- **Encrypted communication** via HTTPS
- **Authentication and authorization** for system components
- **No PII storage** in logs or databases
- **Data anonymization** for interaction metadata

## Features

### 1. HTTPS Encryption

All communication channels are encrypted using HTTPS:

- **HTTPSRedirectMiddleware**: Automatically redirects HTTP requests to HTTPS in production
- **Security Headers**: Adds security headers (HSTS, CSP, X-Frame-Options, etc.)
- **TLS Configuration**: Supports custom SSL certificates via configuration

Configuration:
```env
SECURITY_FORCE_HTTPS=true
SECURITY_SSL_CERT_PATH=/path/to/cert.pem
SECURITY_SSL_KEY_PATH=/path/to/key.pem
```

### 2. Authentication and Authorization

JWT-based authentication for system components:

- **Service Tokens**: Each service component has its own authentication token
- **Scope-based Authorization**: Fine-grained permissions using scopes
- **API Key Authentication**: Support for external client authentication

Example usage:
```python
from gramsathi_ai.utils.auth import create_service_token, require_service_auth

# Create a service token
token = create_service_token(
    service_id="orchestrator-1",
    service_name="orchestrator",
    scopes=["read:knowledge", "write:logs"]
)

# Protect an endpoint
@router.get("/protected")
async def protected_endpoint(service: ServiceCredentials = Depends(require_service_auth)):
    return {"message": "Authenticated"}
```

### 3. PII Detection and Filtering

Automatic detection and removal of personally identifiable information:

- **PIIDetector**: Detects emails, phone numbers, Aadhaar, PAN, credit cards, IPs
- **Automatic Filtering**: Removes PII from logs and responses
- **Configurable**: Can be enabled/disabled via configuration

Detected PII types:
- Email addresses
- Phone numbers (Indian and international)
- Aadhaar numbers
- PAN numbers
- Credit card numbers
- IP addresses
- URLs

Example:
```python
from gramsathi_ai.utils.security import PIIDetector

text = "My email is user@example.com and phone is 9876543210"
sanitized = PIIDetector.remove_pii(text)
# Result: "My email is [EMAIL] and phone is [PHONE]"
```

### 4. Data Anonymization

Anonymizes user data and interaction metadata:

- **User ID Hashing**: Converts user IDs to anonymous hashes
- **IP Address Masking**: Masks last octet of IP addresses
- **Session ID Anonymization**: Hashes session identifiers
- **Metadata Sanitization**: Removes sensitive fields from metadata

Example:
```python
from gramsathi_ai.utils.security import get_data_anonymizer

anonymizer = get_data_anonymizer()

# Anonymize IP address
anon_ip = anonymizer.anonymize_ip_address("192.168.1.100")
# Result: "192.168.1.0"

# Anonymize metadata
metadata = {
    "user_id": "user123",
    "ip_address": "192.168.1.100",
    "email": "user@example.com"
}
anon_metadata = anonymizer.anonymize_metadata(metadata)
# Result: {"user_id": "<hash>", "ip_address": "192.168.1.0"}
# Note: email field is removed
```

### 5. Secure Logging

Logging with automatic PII filtering:

- **PIIFilteringFormatter**: Filters PII from log messages
- **SecureJSONFormatter**: JSON logging with PII filtering
- **Configurable**: Control what gets logged

Configuration:
```env
SECURITY_LOG_USER_QUERIES=false
SECURITY_ANONYMIZE_LOGS=true
MONITORING_LOG_FORMAT=json
```

### 6. Rate Limiting

Protects against abuse and DoS attacks:

- **Per-IP Rate Limiting**: Limits requests per IP address
- **Configurable Limits**: Set request limits and time windows
- **Automatic Cleanup**: Prevents memory bloat

Configuration:
```env
SECURITY_RATE_LIMIT_REQUESTS=100
SECURITY_RATE_LIMIT_WINDOW=3600
```

### 7. Security Middleware

Multiple middleware layers for comprehensive protection:

- **SecurityHeadersMiddleware**: Adds security headers
- **HTTPSRedirectMiddleware**: Enforces HTTPS
- **PIIFilterMiddleware**: Detects PII in requests
- **RequestLoggingMiddleware**: Logs requests with anonymization
- **RateLimitMiddleware**: Rate limiting

All middleware is automatically configured via `setup_security_middleware()`.

## Configuration

### Environment Variables

```env
# Encryption
SECURITY_SECRET_KEY=your_secret_key_32_characters_long_minimum
SECURITY_ALGORITHM=HS256
SECURITY_ACCESS_TOKEN_EXPIRE_MINUTES=30

# HTTPS
SECURITY_FORCE_HTTPS=true
SECURITY_SSL_CERT_PATH=/path/to/cert.pem
SECURITY_SSL_KEY_PATH=/path/to/key.pem

# CORS
SECURITY_CORS_ORIGINS=["https://example.com"]
SECURITY_CORS_METHODS=["GET", "POST"]
SECURITY_CORS_HEADERS=["*"]

# Rate Limiting
SECURITY_RATE_LIMIT_REQUESTS=100
SECURITY_RATE_LIMIT_WINDOW=3600

# Privacy
SECURITY_LOG_USER_QUERIES=false
SECURITY_ANONYMIZE_LOGS=true
SECURITY_DATA_RETENTION_DAYS=30
```

## Best Practices

1. **Always use HTTPS in production**: Set `SECURITY_FORCE_HTTPS=true`
2. **Use strong secret keys**: Minimum 32 characters, randomly generated
3. **Enable log anonymization**: Set `SECURITY_ANONYMIZE_LOGS=true`
4. **Disable query logging**: Set `SECURITY_LOG_USER_QUERIES=false` unless needed
5. **Configure CORS properly**: Don't use `["*"]` in production
6. **Rotate tokens regularly**: Implement token rotation for long-running services
7. **Monitor rate limits**: Adjust based on legitimate traffic patterns
8. **Review logs regularly**: Check for PII leakage and security issues

## Security Checklist

- [ ] HTTPS enforced in production
- [ ] Strong secret key configured (32+ characters)
- [ ] Log anonymization enabled
- [ ] User query logging disabled or minimized
- [ ] CORS origins restricted to known domains
- [ ] Rate limiting configured appropriately
- [ ] SSL certificates valid and up-to-date
- [ ] Service authentication tokens rotated regularly
- [ ] PII detection tested and verified
- [ ] Security headers configured
- [ ] Data retention policy implemented

## Testing

Test security features:

```python
# Test PII detection
from gramsathi_ai.utils.security import PIIDetector

assert PIIDetector.has_pii("My email is test@example.com")
assert not PIIDetector.has_pii("This is a safe message")

# Test anonymization
from gramsathi_ai.utils.security import get_data_anonymizer

anonymizer = get_data_anonymizer()
anon_ip = anonymizer.anonymize_ip_address("192.168.1.100")
assert anon_ip == "192.168.1.0"

# Test authentication
from gramsathi_ai.utils.auth import create_service_token, verify_service_token

token = create_service_token("test-service", "orchestrator")
credentials = verify_service_token(token)
assert credentials is not None
assert credentials.service_name == "orchestrator"
```

## Compliance

These security features help ensure compliance with:

- **GDPR**: Data minimization, anonymization, right to be forgotten
- **Indian IT Act**: Data protection and privacy requirements
- **PCI DSS**: If handling payment information (credit card detection)
- **HIPAA**: If handling health information (PII filtering)

## Support

For security issues or questions:
- Review this documentation
- Check configuration settings
- Test with provided examples
- Report security vulnerabilities privately
