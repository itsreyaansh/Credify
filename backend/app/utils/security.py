"""
Security utilities for authentication, authorization, and data protection
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List
from jose import JWTError, jwt
from passlib.context import CryptContext
import logging

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_password_hash(password: str) -> str:
    """Hash a password using bcrypt"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access"
    })
    
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(data: Dict[str, Any]) -> str:
    """Create a JWT refresh token"""
    to_encode = data.copy()
    
    expire = datetime.now(timezone.utc) + timedelta(days=settings.JWT_REFRESH_EXPIRE_DAYS)
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh"
    })
    
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def verify_token(token: str, token_type: str = "access") -> Optional[Dict[str, Any]]:
    """Verify and decode a JWT token"""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        
        # Verify token type
        if payload.get("type") != token_type:
            return None
        
        # Check expiration
        exp = payload.get("exp")
        if exp is None or datetime.now(timezone.utc) > datetime.fromtimestamp(exp, tz=timezone.utc):
            return None
        
        return payload
        
    except JWTError as e:
        logger.warning(f"JWT verification failed: {e}")
        return None


def generate_verification_token() -> str:
    """Generate a secure random token for email verification"""
    return secrets.token_urlsafe(32)


def generate_reset_token() -> str:
    """Generate a secure random token for password reset"""
    return secrets.token_urlsafe(32)


def generate_api_key(prefix: str = "ck") -> str:
    """Generate an API key with prefix"""
    random_part = secrets.token_urlsafe(32)
    return f"{prefix}_{random_part}"


def hash_api_key(api_key: str) -> str:
    """Hash an API key for secure storage"""
    return hashlib.sha256(api_key.encode()).hexdigest()


def verify_api_key(api_key: str, hashed_key: str) -> bool:
    """Verify an API key against its hash"""
    return hash_api_key(api_key) == hashed_key


def generate_certificate_hash(certificate_data: Dict[str, Any]) -> str:
    """Generate a unique hash for certificate data"""
    # Create a deterministic string from certificate data
    hash_string = f"{certificate_data.get('certificate_number', '')}-{certificate_data.get('student_name', '')}-{certificate_data.get('issue_date', '')}-{certificate_data.get('issuing_institution', '')}"
    
    return hashlib.sha256(hash_string.encode()).hexdigest()


def generate_file_hash(file_content: bytes) -> str:
    """Generate SHA256 hash of file content"""
    return hashlib.sha256(file_content).hexdigest()


def sanitize_input(input_string: str) -> str:
    """Sanitize user input to prevent XSS and injection attacks"""
    if not input_string:
        return ""
    
    # Remove potentially dangerous characters
    dangerous_chars = ['<', '>', '"', "'", '&', ';', '(', ')', '{', '}', '[', ']', '`']
    sanitized = input_string
    
    for char in dangerous_chars:
        sanitized = sanitized.replace(char, '')
    
    return sanitized.strip()


def validate_user_role(user_role: str, required_roles: List[str]) -> bool:
    """Validate if user has required role"""
    return user_role in required_roles


def validate_user_permissions(user_permissions: List[str], required_permission: str) -> bool:
    """Validate if user has required permission"""
    return required_permission in user_permissions


def generate_session_id() -> str:
    """Generate a unique session ID"""
    return secrets.token_urlsafe(32)


def is_safe_redirect_url(url: str, allowed_hosts: List[str]) -> bool:
    """Check if redirect URL is safe"""
    if not url:
        return False
    
    # Check for absolute URLs
    if url.startswith(('http://', 'https://')):
        from urllib.parse import urlparse
        parsed = urlparse(url)
        return parsed.hostname in allowed_hosts
    
    # Relative URLs are generally safe
    return url.startswith('/')


def generate_secure_filename(filename: str) -> str:
    """Generate a secure filename to prevent path traversal"""
    import os
    import uuid
    
    # Get file extension
    name, ext = os.path.splitext(filename)
    
    # Generate secure name with UUID
    secure_name = f"{uuid.uuid4().hex}{ext}"
    
    return secure_name


def validate_file_type(filename: str, allowed_types: List[str]) -> bool:
    """Validate if file type is allowed"""
    import os
    
    _, ext = os.path.splitext(filename)
    return ext.lower() in [t.lower() for t in allowed_types]


def calculate_file_checksum(file_path: str) -> str:
    """Calculate MD5 checksum of a file"""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def mask_sensitive_data(data: Dict[str, Any], sensitive_fields: List[str] = None) -> Dict[str, Any]:
    """Mask sensitive data in dictionary"""
    if sensitive_fields is None:
        sensitive_fields = ['password', 'token', 'secret', 'key', 'hash']
    
    masked_data = data.copy()
    
    for key, value in masked_data.items():
        if any(field in key.lower() for field in sensitive_fields):
            if isinstance(value, str):
                masked_data[key] = "*" * len(value)
            else:
                masked_data[key] = "****"
        elif isinstance(value, dict):
            masked_data[key] = mask_sensitive_data(value, sensitive_fields)
        elif isinstance(value, list):
            masked_data[key] = [
                mask_sensitive_data(item, sensitive_fields) if isinstance(item, dict) else item
                for item in value
            ]
    
    return masked_data


def generate_otp(length: int = 6) -> str:
    """Generate a numeric OTP"""
    import random
    return ''.join([str(random.randint(0, 9)) for _ in range(length)])


def validate_otp_format(otp: str, expected_length: int = 6) -> bool:
    """Validate OTP format"""
    return otp.isdigit() and len(otp) == expected_length


def rate_limit_key(identifier: str, action: str) -> str:
    """Generate rate limiting key"""
    return f"rate_limit:{action}:{identifier}"


def security_headers() -> Dict[str, str]:
    """Get security headers for HTTP responses"""
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "Content-Security-Policy": "default-src 'self'",
        "Referrer-Policy": "strict-origin-when-cross-origin"
    }


def generate_blockchain_keypair():
    """Generate blockchain keypair for certificate anchoring"""
    try:
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives import serialization
        
        # Generate private key
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048
        )
        
        # Get public key
        public_key = private_key.public_key()
        
        # Serialize private key
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        
        # Serialize public key
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        
        return {
            "private_key": private_pem.decode('utf-8'),
            "public_key": public_pem.decode('utf-8')
        }
        
    except ImportError:
        logger.warning("Cryptography library not available for blockchain keypair generation")
        return None


def encrypt_sensitive_data(data: str, key: str = None) -> str:
    """Encrypt sensitive data (placeholder implementation)"""
    # This is a placeholder - in production, use proper encryption
    import base64
    return base64.b64encode(data.encode()).decode()


def decrypt_sensitive_data(encrypted_data: str, key: str = None) -> str:
    """Decrypt sensitive data (placeholder implementation)"""
    # This is a placeholder - in production, use proper decryption
    import base64
    try:
        return base64.b64decode(encrypted_data.encode()).decode()
    except Exception:
        return ""


class SecurityAudit:
    """Security audit utilities"""
    
    @staticmethod
    def log_security_event(event_type: str, user_id: str = None, details: Dict[str, Any] = None):
        """Log security events for audit"""
        audit_data = {
            "event_type": event_type,
            "user_id": user_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "details": details or {}
        }
        logger.info(f"Security Event: {audit_data}")
    
    @staticmethod
    def check_password_strength(password: str) -> Dict[str, Any]:
        """Check password strength"""
        import re
        
        checks = {
            "length": len(password) >= settings.PASSWORD_MIN_LENGTH,
            "uppercase": bool(re.search(r'[A-Z]', password)),
            "lowercase": bool(re.search(r'[a-z]', password)),
            "digit": bool(re.search(r'\d', password)),
            "special": bool(re.search(r'[!@#$%^&*(),.?\":{}|<>]', password))
        }
        
        strength_score = sum(checks.values())
        
        if strength_score <= 2:
            strength = "weak"
        elif strength_score <= 3:
            strength = "medium"
        elif strength_score <= 4:
            strength = "strong"
        else:
            strength = "very_strong"
        
        return {
            "score": strength_score,
            "strength": strength,
            "checks": checks,
            "valid": checks["length"] and strength_score >= 3
        }


# Security constants
ALLOWED_FILE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.pdf', '.webp']
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
SENSITIVE_FIELDS = ['password', 'token', 'secret', 'key', 'hash', 'private', 'credential']
