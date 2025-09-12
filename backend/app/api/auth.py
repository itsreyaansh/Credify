"""
Advanced Authentication API routes with three-tier admin system and enhanced security for SIH 2025
Supports Central/State/Issuer admin roles with comprehensive security features
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Request
from fastapi.security import OAuth2PasswordRequestForm, HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, validator
import jwt
import logging

from app.database import get_db
from app.models import User, Organization
from app.dependencies import get_current_user, get_current_user_optional
from app.utils import (
    get_password_hash, verify_password, create_access_token, create_refresh_token,
    verify_token, generate_verification_token, generate_reset_token,
    validate_email_format, validate_password_strength, DataValidator,
    SecurityAudit, sanitize_input
)
from app.config import get_settings
from app.services.auth_service import auth_service, AuthResult

logger = logging.getLogger(__name__)
settings = get_settings()
security = HTTPBearer()

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


# Helper functions for advanced authentication
async def get_client_info(request: Request) -> Dict[str, str]:
    """Extract client information from request"""
    return {
        'ip_address': request.client.host if request.client else '',
        'user_agent': request.headers.get('user-agent', '')
    }

async def get_current_user_advanced(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """Get current authenticated user from token with advanced validation"""
    try:
        # Decode JWT token
        payload = jwt.decode(
            credentials.credentials,
            auth_service.jwt_secret,
            algorithms=[auth_service.jwt_algorithm]
        )
        
        user_id = payload.get('user_id')
        token_type = payload.get('type')
        
        if token_type != 'access':
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type"
            )
        
        # Get user from database
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        # Return user data
        return {
            'id': user.id,
            'email': user.email,
            'role': user.role,
            'organization_id': user.organization_id,
            'state_code': getattr(user, 'state_code', None),
            'permissions': user.permissions.get('permissions', []) if hasattr(user, 'permissions') and user.permissions else []
        }
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    except Exception as e:
        logger.error(f"Authentication error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed"
        )

def require_permissions(*required_permissions: str):
    """Decorator to require specific permissions"""
    async def permission_dependency(
        current_user: Dict[str, Any] = Depends(get_current_user_advanced)
    ):
        for permission in required_permissions:
            has_permission = await auth_service.check_permissions(current_user, permission)
            if not has_permission:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient permissions. Required: {permission}"
                )
        return current_user
    
    return permission_dependency

def require_role(*allowed_roles: str):
    """Decorator to require specific roles"""
    async def role_dependency(
        current_user: Dict[str, Any] = Depends(get_current_user_advanced)
    ):
        user_role = current_user.get('role')
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient role. Required one of: {', '.join(allowed_roles)}"
            )
        return current_user
    
    return role_dependency

# Pydantic models for request/response
class UserRegistrationRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    phone: Optional[str] = None
    organization_code: Optional[str] = None
    role: Optional[str] = None
    state_code: Optional[str] = None
    registration_type: str = "public"  # public, institution, admin_invite
    
    @validator('full_name')
    def validate_full_name(cls, v):
        if len(v.strip()) < 2:
            raise ValueError('Full name must be at least 2 characters')
        return sanitize_input(v.strip())
    
    @validator('password')
    def validate_password(cls, v):
        validation = validate_password_strength(v)
        if not validation['is_valid']:
            raise ValueError(', '.join(validation['issues']))
        return v
    
    @validator('phone')
    def validate_phone(cls, v):
        if v:
            from app.utils import validate_phone_number
            validation = validate_phone_number(v)
            if not validation['is_valid']:
                raise ValueError('Invalid phone number format')
            return validation['normalized_phone']
        return v
    
    @validator('state_code')
    def validate_state_code(cls, v):
        if v and len(v) != 2:
            raise ValueError('State code must be 2 characters')
        return v.upper() if v else v


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str
    totp_code: Optional[str] = None
    remember_me: bool = False


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: Dict[str, Any]


class UserProfileResponse(BaseModel):
    id: str
    full_name: str
    email: str
    phone: Optional[str] = None
    role: str
    is_active: bool
    email_verified: bool
    phone_verified: bool
    organization_id: Optional[int] = None
    organization_name: Optional[str] = None
    created_at: datetime
    last_login: Optional[datetime] = None


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class EmailVerificationRequest(BaseModel):
    token: str


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirmRequest(BaseModel):
    token: str
    new_password: str
    
    @validator('new_password')
    def validate_password(cls, v):
        validation = validate_password_strength(v)
        if not validation['is_valid']:
            raise ValueError(', '.join(validation['issues']))
        return v


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
    
    @validator('new_password')
    def validate_password(cls, v):
        validation = validate_password_strength(v)
        if not validation['is_valid']:
            raise ValueError(', '.join(validation['issues']))
        return v


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    
    @validator('full_name')
    def validate_full_name(cls, v):
        if v and len(v.strip()) < 2:
            raise ValueError('Full name must be at least 2 characters')
        return sanitize_input(v.strip()) if v else v
    
    @validator('phone')
    def validate_phone(cls, v):
        if v:
            from app.utils import validate_phone_number
            validation = validate_phone_number(v)
            if not validation['is_valid']:
                raise ValueError('Invalid phone number format')
            return validation['normalized_phone']
        return v

# Advanced authentication models
class AuthResponse(BaseModel):
    success: bool
    user: Optional[Dict[str, Any]] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: Optional[str] = None
    expires_in: Optional[int] = None
    requires_2fa: Optional[bool] = None
    session_id: Optional[str] = None
    error: Optional[str] = None

class Setup2FAResponse(BaseModel):
    success: bool
    secret: Optional[str] = None
    qr_code_uri: Optional[str] = None
    backup_codes: Optional[List[str]] = None
    error: Optional[str] = None

class Verify2FARequest(BaseModel):
    verification_code: str

class SecurityStatusResponse(BaseModel):
    user_id: str
    role: str
    is_active: bool
    last_login: Optional[str]
    login_count: int
    failed_attempts: int
    account_locked: bool
    password_age_days: Optional[int]
    password_needs_change: bool
    two_fa_enabled: bool = False
    active_sessions: int
    recent_security_events: int
    security_score: int
    recommendations: List[str]


# Background task functions
def send_verification_email(email: str, token: str):
    """Send email verification email (placeholder)"""
    logger.info(f"Sending verification email to {email} with token {token}")
    # In production, integrate with email service


def send_password_reset_email(email: str, token: str):
    """Send password reset email (placeholder)"""
    logger.info(f"Sending password reset email to {email} with token {token}")
    # In production, integrate with email service


def send_welcome_email(email: str, full_name: str):
    """Send welcome email to new users (placeholder)"""
    logger.info(f"Sending welcome email to {email}")
    # In production, integrate with email service


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    registration_data: UserRegistrationRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Register a new user"""
    try:
        # Check if user already exists
        existing_user = db.query(User).filter(User.email == registration_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Validate organization code if provided
        organization = None
        if registration_data.organization_code:
            organization = db.query(Organization).filter(
                Organization.organization_code == registration_data.organization_code.upper()
            ).first()
            
            if not organization:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid organization code"
                )
        
        # Create new user
        hashed_password = get_password_hash(registration_data.password)
        verification_token = generate_verification_token()
        
        new_user = User(
            full_name=registration_data.full_name,
            email=registration_data.email,
            phone=registration_data.phone,
            hashed_password=hashed_password,
            organization_id=organization.id if organization else None,
            email_verification_token=verification_token,
            email_verification_expires=datetime.now(timezone.utc) + timedelta(hours=24)
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        # Generate tokens
        access_token = create_access_token({"user_id": new_user.id})
        refresh_token = create_refresh_token({"user_id": new_user.id})
        
        # Send verification email
        background_tasks.add_task(send_verification_email, new_user.email, verification_token)
        background_tasks.add_task(send_welcome_email, new_user.email, new_user.full_name)
        
        # Log security event
        SecurityAudit.log_security_event("user_registration", str(new_user.id), {
            "email": new_user.email,
            "organization_id": organization.id if organization else None
        })
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.JWT_EXPIRE_MINUTES * 60,
            user={
                "id": str(new_user.id),
                "full_name": new_user.full_name,
                "email": new_user.email,
                "role": new_user.role,
                "email_verified": new_user.email_verified,
                "organization_name": organization.name if organization else None
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@router.post("/login", response_model=TokenResponse)
async def login_user(
    login_data: UserLoginRequest,
    db: Session = Depends(get_db)
):
    """Authenticate user and return tokens"""
    try:
        # Find user by email
        user = db.query(User).filter(User.email == login_data.email).first()
        
        if not user or not verify_password(login_data.password, user.hashed_password):
            SecurityAudit.log_security_event("login_failed", user.id if user else None, {
                "email": login_data.email,
                "reason": "invalid_credentials"
            })
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        if not user.is_active:
            SecurityAudit.log_security_event("login_failed", str(user.id), {
                "email": login_data.email,
                "reason": "account_inactive"
            })
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive"
            )
        
        # Generate tokens
        token_expiry = settings.JWT_REFRESH_EXPIRE_DAYS * 24 * 60 if login_data.remember_me else settings.JWT_EXPIRE_MINUTES
        
        access_token = create_access_token({"user_id": user.id})
        refresh_token = create_refresh_token({"user_id": user.id})
        
        # Update last login
        user.last_login = datetime.now(timezone.utc)
        db.commit()
        
        # Log successful login
        SecurityAudit.log_security_event("login_success", str(user.id), {
            "email": user.email,
            "remember_me": login_data.remember_me
        })
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.JWT_EXPIRE_MINUTES * 60,
            user={
                "id": str(user.id),
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role,
                "email_verified": user.email_verified,
                "phone_verified": user.phone_verified,
                "organization_name": user.organization.name if user.organization else None
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_access_token(
    refresh_data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    """Refresh access token using refresh token"""
    try:
        # Verify refresh token
        token_data = verify_token(refresh_data.refresh_token, token_type="refresh")
        if not token_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token"
            )
        
        user_id = token_data.get("user_id")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload"
            )
        
        # Get user
        user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        # Generate new tokens
        access_token = create_access_token({"user_id": user.id})
        new_refresh_token = create_refresh_token({"user_id": user.id})
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            expires_in=settings.JWT_EXPIRE_MINUTES * 60,
            user={
                "id": str(user.id),
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role,
                "email_verified": user.email_verified,
                "phone_verified": user.phone_verified,
                "organization_name": user.organization.name if user.organization else None
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )


@router.post("/verify-email", status_code=status.HTTP_200_OK)
async def verify_email(
    verification_data: EmailVerificationRequest,
    db: Session = Depends(get_db)
):
    """Verify user email with verification token"""
    try:
        user = db.query(User).filter(
            User.email_verification_token == verification_data.token
        ).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification token"
            )
        
        if user.email_verified:
            return {"message": "Email already verified"}
        
        if user.email_verification_expires and user.email_verification_expires < datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Verification token has expired"
            )
        
        # Verify email
        user.email_verified = True
        user.email_verification_token = None
        user.email_verification_expires = None
        user.email_verified_at = datetime.now(timezone.utc)
        
        db.commit()
        
        SecurityAudit.log_security_event("email_verified", str(user.id), {
            "email": user.email
        })
        
        return {"message": "Email verified successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Email verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Email verification failed"
        )


@router.post("/resend-verification", status_code=status.HTTP_200_OK)
async def resend_verification_email(
    current_user: User = Depends(get_current_user),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db)
):
    """Resend email verification"""
    if current_user.email_verified:
        return {"message": "Email already verified"}
    
    # Generate new verification token
    verification_token = generate_verification_token()
    current_user.email_verification_token = verification_token
    current_user.email_verification_expires = datetime.now(timezone.utc) + timedelta(hours=24)
    
    db.commit()
    
    # Send verification email
    background_tasks.add_task(send_verification_email, current_user.email, verification_token)
    
    return {"message": "Verification email sent"}


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
async def forgot_password(
    reset_request: PasswordResetRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Initiate password reset process"""
    user = db.query(User).filter(User.email == reset_request.email).first()
    
    if user and user.is_active:
        # Generate reset token
        reset_token = generate_reset_token()
        user.password_reset_token = reset_token
        user.password_reset_expires = datetime.now(timezone.utc) + timedelta(hours=1)
        
        db.commit()
        
        # Send reset email
        background_tasks.add_task(send_password_reset_email, user.email, reset_token)
        
        SecurityAudit.log_security_event("password_reset_requested", str(user.id), {
            "email": user.email
        })
    
    # Always return success to prevent email enumeration
    return {"message": "Password reset instructions sent to email if account exists"}


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(
    reset_data: PasswordResetConfirmRequest,
    db: Session = Depends(get_db)
):
    """Reset password with reset token"""
    try:
        user = db.query(User).filter(
            User.password_reset_token == reset_data.token
        ).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid reset token"
            )
        
        if user.password_reset_expires and user.password_reset_expires < datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Reset token has expired"
            )
        
        # Update password
        user.hashed_password = get_password_hash(reset_data.new_password)
        user.password_reset_token = None
        user.password_reset_expires = None
        user.password_changed_at = datetime.now(timezone.utc)
        
        db.commit()
        
        SecurityAudit.log_security_event("password_reset_completed", str(user.id), {
            "email": user.email
        })
        
        return {"message": "Password reset successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Password reset error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password reset failed"
        )


@router.post("/change-password", status_code=status.HTTP_200_OK)
async def change_password(
    password_data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Change user password (requires authentication)"""
    try:
        # Verify current password
        if not verify_password(password_data.current_password, current_user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )
        
        # Update password
        current_user.hashed_password = get_password_hash(password_data.new_password)
        current_user.password_changed_at = datetime.now(timezone.utc)
        
        db.commit()
        
        SecurityAudit.log_security_event("password_changed", str(current_user.id), {
            "email": current_user.email
        })
        
        return {"message": "Password changed successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Password change error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password change failed"
        )


@router.get("/profile", response_model=UserProfileResponse)
async def get_user_profile(
    current_user: User = Depends(get_current_user)
):
    """Get current user profile"""
    return UserProfileResponse(
        id=str(current_user.id),
        full_name=current_user.full_name,
        email=current_user.email,
        phone=current_user.phone,
        role=current_user.role,
        is_active=current_user.is_active,
        email_verified=current_user.email_verified,
        phone_verified=current_user.phone_verified,
        organization_id=current_user.organization_id,
        organization_name=current_user.organization.name if current_user.organization else None,
        created_at=current_user.created_at,
        last_login=current_user.last_login
    )


@router.put("/profile", response_model=UserProfileResponse)
async def update_user_profile(
    profile_data: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user profile"""
    try:
        # Update fields if provided
        if profile_data.full_name:
            current_user.full_name = profile_data.full_name
        
        if profile_data.phone:
            # If phone is being changed, reset verification
            if current_user.phone != profile_data.phone:
                current_user.phone_verified = False
                current_user.phone_verification_token = None
                current_user.phone_verification_expires = None
            current_user.phone = profile_data.phone
        
        current_user.updated_at = datetime.now(timezone.utc)
        db.commit()
        
        return UserProfileResponse(
            id=str(current_user.id),
            full_name=current_user.full_name,
            email=current_user.email,
            phone=current_user.phone,
            role=current_user.role,
            is_active=current_user.is_active,
            email_verified=current_user.email_verified,
            phone_verified=current_user.phone_verified,
            organization_id=current_user.organization_id,
            organization_name=current_user.organization.name if current_user.organization else None,
            created_at=current_user.created_at,
            last_login=current_user.last_login
        )
    
    except Exception as e:
        logger.error(f"Profile update error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Profile update failed"
        )


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout_user(
    current_user: User = Depends(get_current_user_optional)
):
    """Logout user (token invalidation would be handled by frontend)"""
    if current_user:
        SecurityAudit.log_security_event("user_logout", str(current_user.id), {
            "email": current_user.email
        })
    
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserProfileResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """Get current authenticated user information"""
    return UserProfileResponse(
        id=str(current_user.id),
        full_name=current_user.full_name,
        email=current_user.email,
        phone=current_user.phone,
        role=current_user.role,
        is_active=current_user.is_active,
        email_verified=current_user.email_verified,
        phone_verified=current_user.phone_verified,
        organization_id=current_user.organization_id,
        organization_name=current_user.organization.name if current_user.organization else None,
        created_at=current_user.created_at,
        last_login=current_user.last_login
    )


# Advanced Authentication Endpoints for SIH 2025

@router.post("/register-advanced", response_model=AuthResponse)
async def register_user_advanced(
    request: Request,
    user_data: UserRegistrationRequest,
    db: Session = Depends(get_db)
):
    """
    Advanced user registration with three-tier admin system support
    
    Features:
    - Role-based registration (public, institution, admin_invite)
    - Enhanced password validation
    - Security event logging
    - Automatic 2FA setup for admin users
    """
    try:
        client_info = await get_client_info(request)
        
        # Prepare registration data
        registration_data = {
            'email': user_data.email,
            'password': user_data.password,
            'role': user_data.role,
            'organization_id': None,  # Will be resolved from organization_code
            'state_code': user_data.state_code,
            **client_info
        }
        
        # Resolve organization if provided
        if user_data.organization_code:
            organization = db.query(Organization).filter(
                Organization.organization_code == user_data.organization_code.upper()
            ).first()
            
            if organization:
                registration_data['organization_id'] = str(organization.id)
        
        # Register user using advanced service
        result = await auth_service.register_user(
            db=db,
            user_data=registration_data,
            registration_type=user_data.registration_type
        )
        
        if result.success:
            logger.info(f"Advanced user registration successful: {user_data.email}")
            
            # Also create in existing User model for compatibility
            if result.tokens:  # Only if user is active
                existing_user = db.query(User).filter(User.email == user_data.email).first()
                if not existing_user:
                    # Create compatible user record
                    hashed_password = get_password_hash(user_data.password)
                    verification_token = generate_verification_token()
                    
                    compatible_user = User(
                        full_name=user_data.full_name,
                        email=user_data.email,
                        phone=user_data.phone,
                        hashed_password=hashed_password,
                        role=result.user.get('role', 'user'),
                        organization_id=organization.id if user_data.organization_code and organization else None,
                        email_verification_token=verification_token,
                        email_verification_expires=datetime.now(timezone.utc) + timedelta(hours=24),
                        is_active=result.user.get('is_active', True)
                    )
                    
                    db.add(compatible_user)
                    db.commit()
            
            return AuthResponse(
                success=True,
                user=result.user,
                access_token=result.tokens.get('access_token') if result.tokens else None,
                refresh_token=result.tokens.get('refresh_token') if result.tokens else None,
                token_type=result.tokens.get('token_type') if result.tokens else None,
                expires_in=result.tokens.get('expires_in') if result.tokens else None,
                session_id=result.session_id,
                error=result.error
            )
        else:
            logger.warning(f"Advanced user registration failed: {result.error}")
            return AuthResponse(
                success=False,
                error=result.error
            )
            
    except Exception as e:
        logger.error(f"Advanced registration error: {str(e)}")
        return AuthResponse(
            success=False,
            error="Advanced registration failed"
        )


@router.post("/login-advanced", response_model=AuthResponse)
async def login_user_advanced(
    request: Request,
    login_data: UserLoginRequest,
    db: Session = Depends(get_db)
):
    """
    Advanced user login with comprehensive security features
    
    Features:
    - Rate limiting and account lockout protection
    - Two-factor authentication support
    - Session management
    - Comprehensive security logging
    """
    try:
        client_info = await get_client_info(request)
        
        # Authenticate user using advanced service
        result = await auth_service.authenticate_user(
            db=db,
            email=login_data.email,
            password=login_data.password,
            ip_address=client_info['ip_address'],
            user_agent=client_info['user_agent'],
            totp_code=login_data.totp_code
        )
        
        if result.success:
            logger.info(f"Advanced user login successful: {login_data.email}")
            return AuthResponse(
                success=True,
                user=result.user,
                access_token=result.tokens['access_token'],
                refresh_token=result.tokens['refresh_token'],
                token_type=result.tokens['token_type'],
                expires_in=result.tokens['expires_in'],
                session_id=result.session_id
            )
        else:
            # Handle 2FA requirement
            if result.requires_2fa:
                return AuthResponse(
                    success=False,
                    requires_2fa=True,
                    error=result.error
                )
            
            logger.warning(f"Advanced user login failed: {result.error}")
            return AuthResponse(
                success=False,
                error=result.error
            )
            
    except Exception as e:
        logger.error(f"Advanced login error: {str(e)}")
        return AuthResponse(
            success=False,
            error="Advanced login failed"
        )


@router.post("/setup-2fa", response_model=Setup2FAResponse)
async def setup_2fa(
    current_user: Dict[str, Any] = Depends(get_current_user_advanced),
    db: Session = Depends(get_db)
):
    """
    Set up two-factor authentication for user
    
    Returns QR code URI and backup codes for TOTP setup
    """
    try:
        result = await auth_service.setup_2fa(db=db, user_id=current_user['id'])
        
        logger.info(f"2FA setup initiated for user: {current_user['email']}")
        return Setup2FAResponse(**result)
        
    except Exception as e:
        logger.error(f"2FA setup error: {str(e)}")
        return Setup2FAResponse(
            success=False,
            error="2FA setup failed"
        )


@router.post("/verify-2fa")
async def verify_2fa_setup(
    verify_data: Verify2FARequest,
    current_user: Dict[str, Any] = Depends(get_current_user_advanced),
    db: Session = Depends(get_db)
):
    """
    Verify 2FA setup with user-provided TOTP code
    """
    try:
        success = await auth_service.verify_2fa_setup(
            db=db,
            user_id=current_user['id'],
            verification_code=verify_data.verification_code
        )
        
        if success:
            logger.info(f"2FA verified and enabled for user: {current_user['email']}")
            return {"message": "2FA enabled successfully", "success": True}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification code"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"2FA verification error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="2FA verification failed"
        )


@router.get("/security-status", response_model=SecurityStatusResponse)
async def get_security_status(
    current_user: Dict[str, Any] = Depends(get_current_user_advanced),
    db: Session = Depends(get_db)
):
    """
    Get comprehensive security status for current user
    """
    try:
        status_data = await auth_service.get_user_security_status(
            db=db,
            user_id=current_user['id']
        )
        
        if 'error' in status_data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=status_data['error']
            )
        
        return SecurityStatusResponse(
            user_id=status_data['user_id'],
            role=status_data['role'],
            is_active=status_data['is_active'],
            last_login=status_data.get('last_login'),
            login_count=status_data['login_count'],
            failed_attempts=status_data['failed_attempts'],
            account_locked=status_data['account_locked'],
            password_age_days=status_data.get('password_age_days'),
            password_needs_change=status_data['password_needs_change'],
            two_fa_enabled=status_data['2fa_enabled'],
            active_sessions=status_data['active_sessions'],
            recent_security_events=status_data['recent_security_events'],
            security_score=status_data['security_score'],
            recommendations=status_data['recommendations']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Security status error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get security status"
        )


# Admin-only routes

@router.get("/admin/users")
async def list_users_admin(
    current_user: Dict[str, Any] = Depends(require_permissions("users.manage_all", "users.manage_state")),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    """
    List users with role-based filtering
    
    Central admins can see all users
    State admins can see users from their state
    Issuer admins can see users from their organization
    """
    try:
        query = db.query(User)
        
        # Apply role-based filtering
        if current_user['role'] == 'state_admin':
            if current_user.get('state_code'):
                # Filter by state - would need state_code field in User model
                pass  # query = query.filter(User.state_code == current_user['state_code'])
            else:
                # State admin without state code can't see any users
                query = query.filter(User.id == 'none')
        elif current_user['role'] == 'issuer_admin':
            if current_user.get('organization_id'):
                query = query.filter(User.organization_id == current_user['organization_id'])
            else:
                # Issuer admin without organization can't see any users
                query = query.filter(User.id == 'none')
        
        users = query.offset(skip).limit(limit).all()
        
        return {
            'users': [
                {
                    'id': str(user.id),
                    'full_name': user.full_name,
                    'email': user.email,
                    'role': user.role,
                    'organization_id': user.organization_id,
                    'is_active': user.is_active,
                    'created_at': user.created_at.isoformat() if user.created_at else None,
                    'last_login': user.last_login.isoformat() if user.last_login else None,
                    'email_verified': user.email_verified,
                    'phone_verified': user.phone_verified
                }
                for user in users
            ],
            'total': query.count(),
            'skip': skip,
            'limit': limit
        }
        
    except Exception as e:
        logger.error(f"List users error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users"
        )


@router.get("/roles")
async def get_available_roles():
    """
    Get available user roles and their permissions in the three-tier admin system
    """
    return {
        'roles': auth_service.ROLE_HIERARCHY,
        'description': 'Available user roles in the three-tier admin system'
    }


@router.get("/permissions")
async def get_user_permissions(
    current_user: Dict[str, Any] = Depends(get_current_user_advanced)
):
    """
    Get current user's permissions and role information
    """
    user_role_info = auth_service.ROLE_HIERARCHY.get(current_user['role'], {})
    
    return {
        'user_id': current_user['id'],
        'role': current_user['role'],
        'role_info': user_role_info,
        'permissions': current_user.get('permissions', []),
        'can_manage_users': await auth_service.check_permissions(current_user, 'users.manage_all') or 
                           await auth_service.check_permissions(current_user, 'users.manage_state'),
        'can_view_analytics': await auth_service.check_permissions(current_user, 'analytics.view_all') or
                             await auth_service.check_permissions(current_user, 'analytics.view_state') or
                             await auth_service.check_permissions(current_user, 'analytics.view_institution'),
        'can_investigate_fraud': await auth_service.check_permissions(current_user, 'fraud.investigate') or
                               await auth_service.check_permissions(current_user, 'fraud.investigate_state')
    }


@router.get("/security/events")
async def get_security_events(
    current_user: Dict[str, Any] = Depends(require_permissions("security.audit")),
    limit: int = 100
):
    """
    Get recent security events (central admin only)
    """
    try:
        # Get recent security events
        recent_events = auth_service.security_events[-limit:] if auth_service.security_events else []
        
        return {
            'events': [
                {
                    'event_type': event.event_type,
                    'user_id': event.user_id,
                    'ip_address': event.ip_address,
                    'timestamp': event.timestamp.isoformat(),
                    'risk_level': event.risk_level,
                    'details': event.details
                }
                for event in recent_events
            ],
            'total': len(recent_events)
        }
        
    except Exception as e:
        logger.error(f"Security events error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve security events"
        )


@router.get("/security/policies")
async def get_security_policies(
    current_user: Dict[str, Any] = Depends(require_role("central_admin", "state_admin"))
):
    """
    Get current security policies and configurations
    """
    return {
        'policies': auth_service.SECURITY_POLICIES,
        'description': 'Current security policies and configurations for the three-tier admin system'
    }
