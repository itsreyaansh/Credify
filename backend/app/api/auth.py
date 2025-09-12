"""
Authentication API routes for user registration, login, and token management
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, validator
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

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


# Pydantic models for request/response
class UserRegistrationRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    phone: Optional[str] = None
    organization_code: Optional[str] = None
    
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


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str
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
