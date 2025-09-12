"""
User model with three-tier admin system (Central/State/Issuer)
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, Enum, UUID, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
import uuid

from app.database import Base


class UserRole(str, enum.Enum):
    """User roles in the three-tier system"""
    CENTRAL_ADMIN = "central_admin"    # UGC/AICTE level
    STATE_ADMIN = "state_admin"        # State education department level
    ISSUER_ADMIN = "issuer_admin"      # University/college level
    PUBLIC_USER = "public_user"        # General public


class UserStatus(str, enum.Enum):
    """User account status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING_APPROVAL = "pending_approval"


class User(Base):
    """User model for authentication and authorization"""
    
    __tablename__ = "users"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Authentication fields
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    
    # Personal information
    full_name = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    phone_number = Column(String(20), nullable=True)  # Alias for compatibility
    
    # Role and permissions
    role = Column(Enum(UserRole), nullable=False, default=UserRole.PUBLIC_USER)
    permissions = Column(JSON, default=dict, nullable=False)
    
    # Organizational affiliation
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True)
    state_code = Column(String(2), nullable=True)  # For state admins
    
    # Account status
    status = Column(Enum(UserStatus), default=UserStatus.ACTIVE, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    
    # Security fields
    failed_login_attempts = Column(String(10), default="0", nullable=False)
    locked_until = Column(DateTime(timezone=True), nullable=True)
    last_login = Column(DateTime(timezone=True), nullable=True)
    login_count = Column(String(10), default="0", nullable=False)
    last_failed_attempt = Column(DateTime(timezone=True), nullable=True)
    password_changed_at = Column(DateTime(timezone=True), nullable=True)
    security_settings = Column(JSON, default=dict, nullable=False)
    
    # Profile fields
    profile_picture_url = Column(Text, nullable=True)
    bio = Column(Text, nullable=True)
    preferences = Column(JSON, default=dict, nullable=False)
    
    # Audit fields
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    updated_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Email verification
    email_verification_token = Column(String(255), nullable=True)
    email_verification_expires = Column(DateTime(timezone=True), nullable=True)
    email_verified = Column(Boolean, default=False, nullable=False)
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    
    # Phone verification
    phone_verification_token = Column(String(255), nullable=True)
    phone_verification_expires = Column(DateTime(timezone=True), nullable=True)
    phone_verified = Column(Boolean, default=False, nullable=False)
    phone_verified_at = Column(DateTime(timezone=True), nullable=True)
    
    # Password reset
    password_reset_token = Column(String(255), nullable=True)
    password_reset_expires = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="users")
    created_by = relationship("User", remote_side=[id], foreign_keys=[created_by_id])
    updated_by = relationship("User", remote_side=[id], foreign_keys=[updated_by_id])
    
    # Certificate relationships
    verification_requests = relationship("VerificationRequest", back_populates="requester")
    fraud_reviews = relationship("FraudDetection", back_populates="reviewed_by")
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"
    
    @property
    def is_admin(self) -> bool:
        """Check if user has any admin role"""
        return self.role in [UserRole.CENTRAL_ADMIN, UserRole.STATE_ADMIN, UserRole.ISSUER_ADMIN]
    
    @property
    def is_central_admin(self) -> bool:
        """Check if user is central admin"""
        return self.role == UserRole.CENTRAL_ADMIN
    
    @property
    def is_state_admin(self) -> bool:
        """Check if user is state admin"""
        return self.role == UserRole.STATE_ADMIN
    
    @property
    def is_issuer_admin(self) -> bool:
        """Check if user is issuer admin"""
        return self.role == UserRole.ISSUER_ADMIN
    
    @property
    def is_locked(self) -> bool:
        """Check if user account is locked"""
        if self.locked_until:
            from datetime import datetime, timezone
            return datetime.now(timezone.utc) < self.locked_until
        return False
    
    def has_permission(self, permission: str) -> bool:
        """Check if user has specific permission"""
        # Central admin has all permissions
        if self.role == UserRole.CENTRAL_ADMIN:
            return True
        
        # Check role-based permissions
        from app.config import USER_ROLES
        role_permissions = USER_ROLES.get(self.role.value, {}).get("permissions", [])
        if permission in role_permissions:
            return True
        
        # Check custom permissions
        return permission in self.permissions.get("custom", [])
    
    def can_access_state(self, state_code: str) -> bool:
        """Check if user can access data for a specific state"""
        # Central admin can access all states
        if self.role == UserRole.CENTRAL_ADMIN:
            return True
        
        # State admin can only access their own state
        if self.role == UserRole.STATE_ADMIN:
            return self.state_code == state_code
        
        # Issuer admin can access their organization's state
        if self.role == UserRole.ISSUER_ADMIN and self.organization:
            return self.organization.state_code == state_code
        
        return False
    
    def can_manage_organization(self, organization_id: str) -> bool:
        """Check if user can manage a specific organization"""
        # Central admin can manage all organizations
        if self.role == UserRole.CENTRAL_ADMIN:
            return True
        
        # State admin can manage organizations in their state
        if self.role == UserRole.STATE_ADMIN:
            # Would need to check if organization is in their state
            return True  # Simplified for now
        
        # Issuer admin can only manage their own organization
        if self.role == UserRole.ISSUER_ADMIN:
            return str(self.organization_id) == str(organization_id)
        
        return False
    
    def get_accessible_states(self) -> list:
        """Get list of states this user can access"""
        # Central admin can access all states
        if self.role == UserRole.CENTRAL_ADMIN:
            from app.config import INDIAN_STATES
            return list(INDIAN_STATES.keys())
        
        # State admin can access only their state
        if self.role == UserRole.STATE_ADMIN and self.state_code:
            return [self.state_code]
        
        # Issuer admin can access their organization's state
        if self.role == UserRole.ISSUER_ADMIN and self.organization:
            return [self.organization.state_code]
        
        return []
    
    def to_dict(self, include_sensitive: bool = False) -> dict:
        """Convert user to dictionary"""
        data = {
            "id": str(self.id),
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role.value,
            "status": self.status.value,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "state_code": self.state_code,
            "organization_id": str(self.organization_id) if self.organization_id else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        
        if include_sensitive:
            data.update({
                "phone_number": self.phone_number,
                "permissions": self.permissions,
                "preferences": self.preferences,
                "failed_login_attempts": self.failed_login_attempts,
                "is_locked": self.is_locked,
            })
        
        return data


class UserSession(Base):
    """User session tracking for security"""
    
    __tablename__ = "user_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Session information
    session_token = Column(String(255), unique=True, nullable=False)
    refresh_token = Column(String(255), unique=True, nullable=True)
    
    # Session metadata
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    device_info = Column(JSON, default=dict, nullable=False)
    
    # Session timing
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    last_activity = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Session status
    is_active = Column(Boolean, default=True, nullable=False)
    logout_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User")
    
    def __repr__(self):
        return f"<UserSession(id={self.id}, user_id={self.user_id}, active={self.is_active})>"
    
    @property
    def is_expired(self) -> bool:
        """Check if session is expired"""
        from datetime import datetime, timezone
        return datetime.now(timezone.utc) > self.expires_at


class UserActivity(Base):
    """User activity logging for audit trails"""
    
    __tablename__ = "user_activities"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Activity information
    action = Column(String(100), nullable=False)
    resource = Column(String(100), nullable=True)
    resource_id = Column(String(255), nullable=True)
    
    # Activity details
    details = Column(JSON, default=dict, nullable=False)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    
    # Timing
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User")
    
    def __repr__(self):
        return f"<UserActivity(id={self.id}, user_id={self.user_id}, action={self.action})>"
