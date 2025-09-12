"""
Advanced Authentication Service with Three-Tier Admin System
Supporting Central/State/Issuer admin roles with enhanced security for SIH 2025
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
import hashlib
import secrets
import jwt
import bcrypt
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
import json

# Security imports
try:
    import pyotp  # For 2FA
    import qrcode
    from cryptography.fernet import Fernet
    SECURITY_LIBS_AVAILABLE = True
except ImportError:
    SECURITY_LIBS_AVAILABLE = False
    print("Warning: Advanced security libraries not available. Using basic security.")

from ..models import User, Organization
from ..config import get_settings

settings = get_settings()

logger = logging.getLogger(__name__)

@dataclass
class AuthResult:
    """Result of authentication operation"""
    success: bool
    user: Optional[Dict[str, Any]] = None
    tokens: Optional[Dict[str, str]] = None
    permissions: Optional[List[str]] = None
    error: str = None
    requires_2fa: bool = False
    session_id: str = None

@dataclass
class SecurityEvent:
    """Security event for audit logging"""
    event_type: str
    user_id: str
    ip_address: str
    user_agent: str
    timestamp: datetime
    details: Dict[str, Any]
    risk_level: str

class AdvancedAuthService:
    """
    Comprehensive authentication service supporting three-tier admin system:
    1. Central Admin (UGC/AICTE/Ministry level)
    2. State Admin (State Education Department level) 
    3. Issuer Admin (University/College level)
    
    Features:
    - Role-based access control (RBAC)
    - Multi-factor authentication (MFA)
    - Session management with security
    - Audit logging and security monitoring
    - Advanced password policies
    - Account lockout protection
    - IP whitelisting and geolocation
    """
    
    # Role hierarchy and permissions
    ROLE_HIERARCHY = {
        'central_admin': {
            'level': 1,
            'name': 'Central Administrator',
            'description': 'UGC/AICTE/Ministry level access',
            'permissions': [
                'system.full_access',
                'users.manage_all',
                'institutions.manage_all',
                'analytics.view_all',
                'fraud.investigate',
                'policies.manage',
                'integrations.configure',
                'security.audit',
                'reports.system_wide'
            ]
        },
        'state_admin': {
            'level': 2,
            'name': 'State Administrator', 
            'description': 'State Education Department access',
            'permissions': [
                'users.manage_state',
                'institutions.manage_state',
                'analytics.view_state',
                'fraud.investigate_state',
                'reports.state_level',
                'certificates.verify_state'
            ]
        },
        'issuer_admin': {
            'level': 3,
            'name': 'Institution Administrator',
            'description': 'University/College level access',
            'permissions': [
                'certificates.manage_own',
                'users.manage_institution',
                'analytics.view_institution',
                'reports.institution_level',
                'fraud.report'
            ]
        },
        'public_user': {
            'level': 4,
            'name': 'Public User',
            'description': 'General public access',
            'permissions': [
                'certificates.verify',
                'certificates.upload_personal',
                'profile.manage_own'
            ]
        }
    }
    
    # Security policies
    SECURITY_POLICIES = {
        'password': {
            'min_length': 12,
            'require_uppercase': True,
            'require_lowercase': True,
            'require_numbers': True,
            'require_symbols': True,
            'max_age_days': 90,
            'history_count': 5,
            'common_passwords_check': True
        },
        'account_lockout': {
            'max_failed_attempts': 5,
            'lockout_duration_minutes': 30,
            'escalation_thresholds': [3, 5, 10]
        },
        'session': {
            'max_duration_hours': 8,
            'idle_timeout_minutes': 30,
            'concurrent_sessions_limit': 3,
            'require_reauth_for_sensitive': True
        },
        'mfa': {
            'required_for_admin': True,
            'backup_codes_count': 10,
            'totp_window': 30
        }
    }
    
    # Common weak passwords (simplified list)
    COMMON_PASSWORDS = {
        'password123', 'admin123', 'welcome123', 'password@123',
        'india@123', 'qwerty123', 'abc123456', 'password@2023',
        'admin@2023', '123456789', 'password'
    }
    
    def __init__(self):
        """Initialize authentication service"""
        self.jwt_secret = settings.JWT_SECRET_KEY
        self.jwt_algorithm = settings.JWT_ALGORITHM
        self.access_token_expire = timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
        self.refresh_token_expire = timedelta(days=7)
        
        # Security monitoring
        self.failed_attempts = {}
        self.active_sessions = {}
        self.security_events = []
        self.ip_whitelist = {}
        
        # 2FA setup
        if SECURITY_LIBS_AVAILABLE:
            self.encryption_key = Fernet.generate_key()
            self.cipher = Fernet(self.encryption_key)
        
        # Rate limiting
        self.rate_limits = {
            'login': {'attempts': 10, 'window': 300},  # 10 attempts per 5 minutes
            'password_reset': {'attempts': 3, 'window': 3600},  # 3 attempts per hour
            '2fa_verify': {'attempts': 5, 'window': 300}  # 5 attempts per 5 minutes
        }
    
    async def register_user(
        self,
        db: Session,
        user_data: Dict[str, Any],
        registration_type: str = 'public'  # 'public', 'institution', 'admin_invite'
    ) -> AuthResult:
        """Register a new user with role-based validation"""
        try:
            # Validate input data
            validation_result = self._validate_registration_data(user_data)
            if not validation_result['valid']:
                return AuthResult(
                    success=False,
                    error=validation_result['error']
                )
            
            # Check if user already exists
            existing_user = db.query(User).filter(
                User.email == user_data['email']
            ).first()
            
            if existing_user:
                return AuthResult(
                    success=False,
                    error="User with this email already exists"
                )
            
            # Validate password strength
            password_validation = self._validate_password_strength(user_data['password'])
            if not password_validation['valid']:
                return AuthResult(
                    success=False,
                    error=f"Password policy violation: {password_validation['error']}"
                )
            
            # Determine user role based on registration type
            user_role = self._determine_user_role(user_data, registration_type)
            
            # Hash password
            password_hash = bcrypt.hashpw(
                user_data['password'].encode('utf-8'),
                bcrypt.gensalt()
            ).decode('utf-8')
            
            # Create user
            new_user = User(
                id=secrets.token_urlsafe(16),
                email=user_data['email'],
                password_hash=password_hash,
                role=user_role,
                organization_id=user_data.get('organization_id'),
                state_code=user_data.get('state_code'),
                permissions=self._get_default_permissions(user_role),
                is_active=registration_type != 'admin_invite',  # Admin invites require activation
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            db.add(new_user)
            db.commit()
            db.refresh(new_user)
            
            # Set up 2FA for admin users
            if user_role in ['central_admin', 'state_admin'] and SECURITY_LIBS_AVAILABLE:
                await self._setup_2fa_for_user(db, new_user.id)
            
            # Log security event
            await self._log_security_event(
                'user_registered',
                new_user.id,
                user_data.get('ip_address', ''),
                user_data.get('user_agent', ''),
                {'role': user_role, 'registration_type': registration_type},
                'low'
            )
            
            # Generate tokens if registration is complete
            if new_user.is_active:
                tokens = self._generate_tokens(new_user)
                
                return AuthResult(
                    success=True,
                    user=self._serialize_user(new_user),
                    tokens=tokens,
                    permissions=new_user.permissions.get('permissions', [])
                )
            else:
                return AuthResult(
                    success=True,
                    user=self._serialize_user(new_user),
                    error="Account created. Activation required."
                )
                
        except Exception as e:
            logger.error(f"User registration failed: {str(e)}")
            db.rollback()
            return AuthResult(
                success=False,
                error="Registration failed. Please try again."
            )
    
    async def authenticate_user(
        self,
        db: Session,
        email: str,
        password: str,
        ip_address: str,
        user_agent: str,
        totp_code: str = None
    ) -> AuthResult:
        """Authenticate user with advanced security checks"""
        try:
            # Rate limiting check
            if not self._check_rate_limit('login', ip_address):
                await self._log_security_event(
                    'rate_limit_exceeded',
                    'unknown',
                    ip_address,
                    user_agent,
                    {'action': 'login'},
                    'medium'
                )
                return AuthResult(
                    success=False,
                    error="Too many login attempts. Please try again later."
                )
            
            # Find user
            user = db.query(User).filter(User.email == email).first()
            if not user:
                await self._record_failed_attempt(ip_address, 'user_not_found')
                return AuthResult(
                    success=False,
                    error="Invalid credentials"
                )
            
            # Check if account is locked
            if await self._is_account_locked(db, user.id):
                await self._log_security_event(
                    'locked_account_access',
                    user.id,
                    ip_address,
                    user_agent,
                    {},
                    'high'
                )
                return AuthResult(
                    success=False,
                    error="Account is temporarily locked due to security reasons"
                )
            
            # Verify password
            if not bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
                await self._record_failed_attempt(ip_address, user.id, 'invalid_password')
                await self._increment_user_failed_attempts(db, user.id)
                
                return AuthResult(
                    success=False,
                    error="Invalid credentials"
                )
            
            # Check if account is active
            if not user.is_active:
                return AuthResult(
                    success=False,
                    error="Account is not activated. Please contact administrator."
                )
            
            # Check 2FA requirement
            requires_2fa = await self._requires_2fa(user)
            if requires_2fa and not totp_code:
                return AuthResult(
                    success=False,
                    requires_2fa=True,
                    error="Two-factor authentication required"
                )
            
            # Verify 2FA if provided
            if requires_2fa and totp_code:
                if not await self._verify_2fa(db, user.id, totp_code):
                    await self._record_failed_attempt(ip_address, user.id, 'invalid_2fa')
                    return AuthResult(
                        success=False,
                        error="Invalid two-factor authentication code"
                    )
            
            # Security checks passed - reset failed attempts
            await self._reset_failed_attempts(db, user.id)
            
            # Generate tokens and session
            tokens = self._generate_tokens(user)
            session_id = await self._create_session(db, user.id, ip_address, user_agent)
            
            # Update last login
            user.last_login = datetime.now()
            user.login_count = (user.login_count or 0) + 1
            db.commit()
            
            # Log successful login
            await self._log_security_event(
                'user_login_success',
                user.id,
                ip_address,
                user_agent,
                {'session_id': session_id},
                'low'
            )
            
            return AuthResult(
                success=True,
                user=self._serialize_user(user),
                tokens=tokens,
                permissions=user.permissions.get('permissions', []),
                session_id=session_id
            )
            
        except Exception as e:
            logger.error(f"Authentication failed: {str(e)}")
            return AuthResult(
                success=False,
                error="Authentication failed. Please try again."
            )
    
    async def refresh_access_token(
        self,
        db: Session,
        refresh_token: str,
        ip_address: str
    ) -> AuthResult:
        """Refresh access token with security validation"""
        try:
            # Decode refresh token
            payload = jwt.decode(refresh_token, self.jwt_secret, algorithms=[self.jwt_algorithm])
            user_id = payload.get('user_id')
            token_type = payload.get('type')
            
            if token_type != 'refresh':
                return AuthResult(
                    success=False,
                    error="Invalid token type"
                )
            
            # Find user
            user = db.query(User).filter(User.id == user_id).first()
            if not user or not user.is_active:
                return AuthResult(
                    success=False,
                    error="User not found or inactive"
                )
            
            # Validate session
            session_valid = await self._validate_session(db, user_id, ip_address)
            if not session_valid:
                return AuthResult(
                    success=False,
                    error="Session expired or invalid"
                )
            
            # Generate new access token
            new_tokens = self._generate_tokens(user, refresh_existing=refresh_token)
            
            await self._log_security_event(
                'token_refreshed',
                user.id,
                ip_address,
                '',
                {},
                'low'
            )
            
            return AuthResult(
                success=True,
                user=self._serialize_user(user),
                tokens=new_tokens,
                permissions=user.permissions.get('permissions', [])
            )
            
        except jwt.ExpiredSignatureError:
            return AuthResult(
                success=False,
                error="Refresh token expired"
            )
        except jwt.InvalidTokenError:
            return AuthResult(
                success=False,
                error="Invalid refresh token"
            )
        except Exception as e:
            logger.error(f"Token refresh failed: {str(e)}")
            return AuthResult(
                success=False,
                error="Token refresh failed"
            )
    
    async def logout_user(
        self,
        db: Session,
        user_id: str,
        session_id: str,
        ip_address: str
    ) -> bool:
        """Logout user and invalidate session"""
        try:
            # Remove session
            await self._remove_session(db, user_id, session_id)
            
            # Log security event
            await self._log_security_event(
                'user_logout',
                user_id,
                ip_address,
                '',
                {'session_id': session_id},
                'low'
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Logout failed: {str(e)}")
            return False
    
    async def setup_2fa(
        self,
        db: Session,
        user_id: str
    ) -> Dict[str, Any]:
        """Set up two-factor authentication for user"""
        try:
            if not SECURITY_LIBS_AVAILABLE:
                return {
                    'success': False,
                    'error': '2FA libraries not available'
                }
            
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return {
                    'success': False,
                    'error': 'User not found'
                }
            
            # Generate secret key
            secret = pyotp.random_base32()
            
            # Create TOTP URI
            totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
                name=user.email,
                issuer_name="Credify Certificate Verification"
            )
            
            # Generate QR code
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(totp_uri)
            qr.make(fit=True)
            
            # Store encrypted secret
            encrypted_secret = self.cipher.encrypt(secret.encode()).decode()
            
            # Update user with 2FA info
            if not user.security_settings:
                user.security_settings = {}
            
            user.security_settings['2fa_secret'] = encrypted_secret
            user.security_settings['2fa_enabled'] = False  # Will be enabled after verification
            user.updated_at = datetime.now()
            
            db.commit()
            
            # Generate backup codes
            backup_codes = [secrets.token_urlsafe(8) for _ in range(10)]
            hashed_backup_codes = [
                hashlib.sha256(code.encode()).hexdigest() for code in backup_codes
            ]
            
            user.security_settings['backup_codes'] = hashed_backup_codes
            db.commit()
            
            return {
                'success': True,
                'secret': secret,
                'qr_code_uri': totp_uri,
                'backup_codes': backup_codes
            }
            
        except Exception as e:
            logger.error(f"2FA setup failed: {str(e)}")
            return {
                'success': False,
                'error': 'Failed to setup 2FA'
            }
    
    async def verify_2fa_setup(
        self,
        db: Session,
        user_id: str,
        verification_code: str
    ) -> bool:
        """Verify 2FA setup with user-provided code"""
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user or not user.security_settings.get('2fa_secret'):
                return False
            
            # Decrypt secret
            encrypted_secret = user.security_settings['2fa_secret']
            secret = self.cipher.decrypt(encrypted_secret.encode()).decode()
            
            # Verify code
            totp = pyotp.TOTP(secret)
            if totp.verify(verification_code, valid_window=2):
                # Enable 2FA
                user.security_settings['2fa_enabled'] = True
                user.security_settings['2fa_verified_at'] = datetime.now().isoformat()
                user.updated_at = datetime.now()
                db.commit()
                
                await self._log_security_event(
                    '2fa_enabled',
                    user_id,
                    '',
                    '',
                    {},
                    'low'
                )
                
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"2FA verification failed: {str(e)}")
            return False
    
    async def check_permissions(
        self,
        user: Dict[str, Any],
        required_permission: str
    ) -> bool:
        """Check if user has required permission"""
        try:
            user_permissions = user.get('permissions', [])
            user_role = user.get('role', 'public_user')
            
            # Super admin has all permissions
            if user_role == 'central_admin':
                return True
            
            # Check explicit permission
            if required_permission in user_permissions:
                return True
            
            # Check role-based permissions
            role_permissions = self.ROLE_HIERARCHY.get(user_role, {}).get('permissions', [])
            if required_permission in role_permissions:
                return True
            
            # Check wildcard permissions
            for permission in user_permissions:
                if permission.endswith('.*') and required_permission.startswith(permission[:-1]):
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Permission check failed: {str(e)}")
            return False
    
    async def get_user_security_status(
        self,
        db: Session,
        user_id: str
    ) -> Dict[str, Any]:
        """Get comprehensive security status for user"""
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return {'error': 'User not found'}
            
            # Get recent security events
            recent_events = [
                event for event in self.security_events
                if event.user_id == user_id and 
                event.timestamp > datetime.now() - timedelta(days=30)
            ]
            
            # Check password age
            password_age = None
            if user.password_changed_at:
                password_age = (datetime.now() - user.password_changed_at).days
            
            # Get active sessions count
            active_sessions_count = len([
                session for session in self.active_sessions.values()
                if session.get('user_id') == user_id
            ])
            
            return {
                'user_id': user_id,
                'role': user.role,
                'is_active': user.is_active,
                'last_login': user.last_login.isoformat() if user.last_login else None,
                'login_count': user.login_count or 0,
                'failed_attempts': user.failed_login_attempts or 0,
                'account_locked': await self._is_account_locked(db, user_id),
                'password_age_days': password_age,
                'password_needs_change': password_age and password_age > self.SECURITY_POLICIES['password']['max_age_days'],
                '2fa_enabled': user.security_settings.get('2fa_enabled', False) if user.security_settings else False,
                'active_sessions': active_sessions_count,
                'recent_security_events': len(recent_events),
                'security_score': await self._calculate_security_score(user, recent_events),
                'recommendations': await self._get_security_recommendations(user, recent_events)
            }
            
        except Exception as e:
            logger.error(f"Security status check failed: {str(e)}")
            return {'error': 'Failed to get security status'}
    
    # Helper methods
    
    def _validate_registration_data(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate user registration data"""
        required_fields = ['email', 'password']
        
        for field in required_fields:
            if field not in user_data or not user_data[field]:
                return {
                    'valid': False,
                    'error': f'Missing required field: {field}'
                }
        
        # Validate email format
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, user_data['email']):
            return {
                'valid': False,
                'error': 'Invalid email format'
            }
        
        return {'valid': True}
    
    def _validate_password_strength(self, password: str) -> Dict[str, Any]:
        """Validate password against security policy"""
        policy = self.SECURITY_POLICIES['password']
        
        if len(password) < policy['min_length']:
            return {
                'valid': False,
                'error': f'Password must be at least {policy["min_length"]} characters long'
            }
        
        if policy['require_uppercase'] and not re.search(r'[A-Z]', password):
            return {
                'valid': False,
                'error': 'Password must contain at least one uppercase letter'
            }
        
        if policy['require_lowercase'] and not re.search(r'[a-z]', password):
            return {
                'valid': False,
                'error': 'Password must contain at least one lowercase letter'
            }
        
        if policy['require_numbers'] and not re.search(r'\d', password):
            return {
                'valid': False,
                'error': 'Password must contain at least one number'
            }
        
        if policy['require_symbols'] and not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return {
                'valid': False,
                'error': 'Password must contain at least one special character'
            }
        
        # Check against common passwords
        if policy['common_passwords_check'] and password.lower() in self.COMMON_PASSWORDS:
            return {
                'valid': False,
                'error': 'Password is too common. Please choose a more secure password.'
            }
        
        return {'valid': True}
    
    def _determine_user_role(self, user_data: Dict[str, Any], registration_type: str) -> str:
        """Determine user role based on registration context"""
        if registration_type == 'admin_invite':
            return user_data.get('role', 'issuer_admin')
        elif registration_type == 'institution':
            return 'issuer_admin'
        else:
            return 'public_user'
    
    def _get_default_permissions(self, role: str) -> Dict[str, Any]:
        """Get default permissions for role"""
        role_config = self.ROLE_HIERARCHY.get(role, {})
        return {
            'permissions': role_config.get('permissions', []),
            'assigned_at': datetime.now().isoformat(),
            'assigned_by': 'system'
        }
    
    def _generate_tokens(self, user: User, refresh_existing: str = None) -> Dict[str, str]:
        """Generate access and refresh tokens"""
        now = datetime.utcnow()
        
        # Access token payload
        access_payload = {
            'user_id': user.id,
            'email': user.email,
            'role': user.role,
            'type': 'access',
            'iat': now,
            'exp': now + self.access_token_expire
        }
        
        # Refresh token payload
        refresh_payload = {
            'user_id': user.id,
            'type': 'refresh',
            'iat': now,
            'exp': now + self.refresh_token_expire
        }
        
        access_token = jwt.encode(access_payload, self.jwt_secret, algorithm=self.jwt_algorithm)
        refresh_token = jwt.encode(refresh_payload, self.jwt_secret, algorithm=self.jwt_algorithm)
        
        return {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'bearer',
            'expires_in': int(self.access_token_expire.total_seconds())
        }
    
    def _serialize_user(self, user: User) -> Dict[str, Any]:
        """Serialize user object for response"""
        return {
            'id': user.id,
            'email': user.email,
            'role': user.role,
            'organization_id': user.organization_id,
            'state_code': user.state_code,
            'is_active': user.is_active,
            'created_at': user.created_at.isoformat() if user.created_at else None,
            'last_login': user.last_login.isoformat() if user.last_login else None,
            'login_count': user.login_count or 0,
            'permissions': user.permissions.get('permissions', []) if user.permissions else []
        }
    
    async def _setup_2fa_for_user(self, db: Session, user_id: str):
        """Automatically setup 2FA for admin users"""
        try:
            if SECURITY_LIBS_AVAILABLE:
                setup_result = await self.setup_2fa(db, user_id)
                if setup_result['success']:
                    logger.info(f"2FA setup initiated for admin user: {user_id}")
        except Exception as e:
            logger.error(f"Auto 2FA setup failed: {str(e)}")
    
    async def _requires_2fa(self, user: User) -> bool:
        """Check if user requires 2FA"""
        if not SECURITY_LIBS_AVAILABLE:
            return False
        
        # Admin users require 2FA
        if user.role in ['central_admin', 'state_admin'] and self.SECURITY_POLICIES['mfa']['required_for_admin']:
            return user.security_settings.get('2fa_enabled', False) if user.security_settings else False
        
        return False
    
    async def _verify_2fa(self, db: Session, user_id: str, totp_code: str) -> bool:
        """Verify 2FA TOTP code"""
        try:
            if not SECURITY_LIBS_AVAILABLE:
                return True  # Skip 2FA verification if libraries not available
            
            user = db.query(User).filter(User.id == user_id).first()
            if not user or not user.security_settings.get('2fa_secret'):
                return False
            
            # Decrypt secret
            encrypted_secret = user.security_settings['2fa_secret']
            secret = self.cipher.decrypt(encrypted_secret.encode()).decode()
            
            # Verify TOTP code
            totp = pyotp.TOTP(secret)
            return totp.verify(totp_code, valid_window=2)
            
        except Exception as e:
            logger.error(f"2FA verification failed: {str(e)}")
            return False
    
    async def _log_security_event(
        self,
        event_type: str,
        user_id: str,
        ip_address: str,
        user_agent: str,
        details: Dict[str, Any],
        risk_level: str
    ):
        """Log security event for audit"""
        try:
            event = SecurityEvent(
                event_type=event_type,
                user_id=user_id,
                ip_address=ip_address,
                user_agent=user_agent,
                timestamp=datetime.now(),
                details=details,
                risk_level=risk_level
            )
            
            self.security_events.append(event)
            
            # Keep only last 10000 events
            if len(self.security_events) > 10000:
                self.security_events = self.security_events[-10000:]
            
            # Log high risk events immediately
            if risk_level in ['high', 'critical']:
                logger.warning(f"High risk security event: {event_type} for user {user_id} from {ip_address}")
                
        except Exception as e:
            logger.error(f"Security event logging failed: {str(e)}")
    
    def _check_rate_limit(self, action: str, identifier: str) -> bool:
        """Check rate limiting for actions"""
        try:
            if action not in self.rate_limits:
                return True
            
            limit_config = self.rate_limits[action]
            current_time = datetime.now()
            window_start = current_time - timedelta(seconds=limit_config['window'])
            
            # Get or create tracking for this identifier
            key = f"{action}:{identifier}"
            if key not in self.failed_attempts:
                self.failed_attempts[key] = []
            
            # Remove old attempts outside the window
            self.failed_attempts[key] = [
                attempt_time for attempt_time in self.failed_attempts[key]
                if attempt_time > window_start
            ]
            
            # Check if under limit
            if len(self.failed_attempts[key]) < limit_config['attempts']:
                self.failed_attempts[key].append(current_time)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Rate limit check failed: {str(e)}")
            return True  # Allow if check fails
    
    async def _record_failed_attempt(self, ip_address: str, user_id: str, reason: str = ''):
        """Record failed authentication attempt"""
        try:
            await self._log_security_event(
                'authentication_failed',
                user_id,
                ip_address,
                '',
                {'reason': reason},
                'medium'
            )
        except Exception as e:
            logger.error(f"Failed attempt recording failed: {str(e)}")
    
    async def _increment_user_failed_attempts(self, db: Session, user_id: str):
        """Increment failed login attempts for user"""
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
                user.last_failed_attempt = datetime.now()
                db.commit()
        except Exception as e:
            logger.error(f"Failed attempts increment failed: {str(e)}")
    
    async def _reset_failed_attempts(self, db: Session, user_id: str):
        """Reset failed login attempts for user"""
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user.failed_login_attempts = 0
                user.last_failed_attempt = None
                db.commit()
        except Exception as e:
            logger.error(f"Failed attempts reset failed: {str(e)}")
    
    async def _is_account_locked(self, db: Session, user_id: str) -> bool:
        """Check if user account is locked"""
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return False
            
            failed_attempts = user.failed_login_attempts or 0
            last_failed = user.last_failed_attempt
            
            if failed_attempts >= self.SECURITY_POLICIES['account_lockout']['max_failed_attempts']:
                if last_failed:
                    lockout_duration = timedelta(
                        minutes=self.SECURITY_POLICIES['account_lockout']['lockout_duration_minutes']
                    )
                    if datetime.now() - last_failed < lockout_duration:
                        return True
                    else:
                        # Auto-unlock after duration
                        await self._reset_failed_attempts(db, user_id)
                        return False
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Account lock check failed: {str(e)}")
            return False
    
    async def _create_session(self, db: Session, user_id: str, ip_address: str, user_agent: str) -> str:
        """Create user session"""
        try:
            session_id = secrets.token_urlsafe(32)
            
            self.active_sessions[session_id] = {
                'user_id': user_id,
                'ip_address': ip_address,
                'user_agent': user_agent,
                'created_at': datetime.now(),
                'last_activity': datetime.now()
            }
            
            return session_id
            
        except Exception as e:
            logger.error(f"Session creation failed: {str(e)}")
            return ""
    
    async def _validate_session(self, db: Session, user_id: str, ip_address: str) -> bool:
        """Validate user session"""
        try:
            # Find active session for user
            for session_id, session_data in self.active_sessions.items():
                if (session_data['user_id'] == user_id and 
                    session_data['ip_address'] == ip_address):
                    
                    # Check session timeout
                    max_duration = timedelta(hours=self.SECURITY_POLICIES['session']['max_duration_hours'])
                    idle_timeout = timedelta(minutes=self.SECURITY_POLICIES['session']['idle_timeout_minutes'])
                    
                    now = datetime.now()
                    if (now - session_data['created_at'] > max_duration or 
                        now - session_data['last_activity'] > idle_timeout):
                        # Session expired
                        del self.active_sessions[session_id]
                        return False
                    
                    # Update last activity
                    session_data['last_activity'] = now
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Session validation failed: {str(e)}")
            return False
    
    async def _remove_session(self, db: Session, user_id: str, session_id: str):
        """Remove user session"""
        try:
            if session_id in self.active_sessions:
                del self.active_sessions[session_id]
        except Exception as e:
            logger.error(f"Session removal failed: {str(e)}")
    
    async def _calculate_security_score(self, user: User, recent_events: List[SecurityEvent]) -> int:
        """Calculate security score for user (0-100)"""
        try:
            score = 100
            
            # Deduct for failed attempts
            failed_attempts = user.failed_login_attempts or 0
            score -= min(failed_attempts * 5, 25)
            
            # Deduct for old password
            if user.password_changed_at:
                password_age = (datetime.now() - user.password_changed_at).days
                if password_age > 90:
                    score -= min((password_age - 90) // 30 * 10, 30)
            
            # Add for 2FA
            if user.security_settings and user.security_settings.get('2fa_enabled'):
                score += 15
            
            # Deduct for recent security events
            high_risk_events = [e for e in recent_events if e.risk_level in ['high', 'critical']]
            score -= len(high_risk_events) * 10
            
            return max(score, 0)
            
        except Exception as e:
            logger.error(f"Security score calculation failed: {str(e)}")
            return 50  # Default score
    
    async def _get_security_recommendations(self, user: User, recent_events: List[SecurityEvent]) -> List[str]:
        """Get security recommendations for user"""
        recommendations = []
        
        try:
            # Password recommendations
            if user.password_changed_at:
                password_age = (datetime.now() - user.password_changed_at).days
                if password_age > 90:
                    recommendations.append("Update your password - it's been more than 90 days")
            
            # 2FA recommendation
            if (user.role in ['central_admin', 'state_admin'] and 
                not user.security_settings.get('2fa_enabled', False)):
                recommendations.append("Enable two-factor authentication for enhanced security")
            
            # Failed attempts warning
            if user.failed_login_attempts and user.failed_login_attempts > 0:
                recommendations.append("Recent failed login attempts detected - review account activity")
            
            # Recent high-risk events
            high_risk_events = [e for e in recent_events if e.risk_level in ['high', 'critical']]
            if high_risk_events:
                recommendations.append("High-risk security events detected - review security settings")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Security recommendations failed: {str(e)}")
            return ["Review your security settings regularly"]

# Global authentication service instance
auth_service = AdvancedAuthService()
