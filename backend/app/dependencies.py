"""
FastAPI dependencies for authentication, authorization, and common operations
"""

from typing import Optional, Dict, Any, List
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import logging

from app.database import get_db
from app.models import User, Organization
from app.utils.security import verify_token
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# HTTP Bearer token scheme
security = HTTPBearer(auto_error=False)


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """Get current user from token (optional, returns None if no token or invalid)"""
    if not credentials:
        return None
    
    try:
        token_data = verify_token(credentials.credentials)
        if not token_data:
            return None
        
        user_id = token_data.get("user_id")
        if not user_id:
            return None
        
        user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
        return user
    
    except Exception as e:
        logger.warning(f"Token verification failed: {e}")
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Get current authenticated user (required)"""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    try:
        token_data = verify_token(credentials.credentials)
        if not token_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        user_id = token_data.get("user_id")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        return user
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"}
        )


def require_roles(required_roles: List[str]):
    """Dependency factory for role-based access control"""
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {', '.join(required_roles)}"
            )
        return current_user
    
    return role_checker


def require_permissions(required_permissions: List[str]):
    """Dependency factory for permission-based access control"""
    def permission_checker(current_user: User = Depends(get_current_user)) -> User:
        user_permissions = current_user.get_permissions()
        
        for permission in required_permissions:
            if permission not in user_permissions:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Missing required permission: {permission}"
                )
        
        return current_user
    
    return permission_checker


def require_verification_status(email_verified: bool = True, phone_verified: bool = False):
    """Dependency factory for verification status requirements"""
    def verification_checker(current_user: User = Depends(get_current_user)) -> User:
        if email_verified and not current_user.email_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email verification required"
            )
        
        if phone_verified and not current_user.phone_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Phone verification required"
            )
        
        return current_user
    
    return verification_checker


def require_organization_access(organization_id: Optional[int] = None):
    """Dependency factory for organization-based access control"""
    def organization_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> Dict[str, Any]:
        # Super admin has access to all organizations
        if current_user.role == "super_admin":
            organization = None
            if organization_id:
                organization = db.query(Organization).filter(Organization.id == organization_id).first()
                if not organization:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Organization not found"
                    )
            return {
                "user": current_user,
                "organization": organization,
                "access_level": "super_admin"
            }
        
        # Admin users need organization membership or system admin role
        if current_user.role == "admin":
            if organization_id:
                organization = db.query(Organization).filter(Organization.id == organization_id).first()
                if not organization:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Organization not found"
                    )
                
                # Check if user is admin of this organization
                if current_user.organization_id != organization_id:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied to this organization"
                    )
                
                return {
                    "user": current_user,
                    "organization": organization,
                    "access_level": "admin"
                }
            else:
                # Admin can access their own organization
                organization = current_user.organization if current_user.organization_id else None
                return {
                    "user": current_user,
                    "organization": organization,
                    "access_level": "admin"
                }
        
        # Regular users can only access their own data
        if organization_id and current_user.organization_id != organization_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this organization"
            )
        
        organization = current_user.organization if current_user.organization_id else None
        return {
            "user": current_user,
            "organization": organization,
            "access_level": "user"
        }
    
    return organization_checker


async def get_current_organization(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Optional[Organization]:
    """Get current user's organization"""
    if not current_user.organization_id:
        return None
    
    return db.query(Organization).filter(Organization.id == current_user.organization_id).first()


async def validate_api_key(
    request: Request,
    db: Session = Depends(get_db)
) -> Optional[Dict[str, Any]]:
    """Validate API key from request headers"""
    api_key = request.headers.get("X-API-Key")
    
    if not api_key:
        return None
    
    # In production, implement proper API key validation
    # This is a placeholder implementation
    if api_key.startswith("ck_"):
        return {
            "api_key": api_key,
            "valid": True,
            "permissions": ["read", "write"],
            "rate_limit": 1000
        }
    
    return None


def require_api_key():
    """Dependency for API key authentication"""
    async def api_key_checker(
        api_key_data: Optional[Dict[str, Any]] = Depends(validate_api_key)
    ) -> Dict[str, Any]:
        if not api_key_data or not api_key_data.get("valid"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Valid API key required",
                headers={"WWW-Authenticate": "API-Key"}
            )
        
        return api_key_data
    
    return api_key_checker


async def get_request_metadata(request: Request) -> Dict[str, Any]:
    """Extract request metadata for logging and analytics"""
    return {
        "ip_address": request.client.host if request.client else "unknown",
        "user_agent": request.headers.get("user-agent", "unknown"),
        "method": request.method,
        "url": str(request.url),
        "headers": dict(request.headers),
        "timestamp": request.state.__dict__.get("request_start_time")
    }


def require_content_type(content_types: List[str]):
    """Dependency factory for content type validation"""
    def content_type_checker(request: Request) -> Request:
        content_type = request.headers.get("content-type", "")
        
        if not any(ct in content_type for ct in content_types):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Content type must be one of: {', '.join(content_types)}"
            )
        
        return request
    
    return content_type_checker


async def rate_limit_checker(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional)
) -> Dict[str, Any]:
    """Basic rate limiting (placeholder implementation)"""
    # In production, implement proper rate limiting with Redis
    client_id = current_user.id if current_user else request.client.host
    
    return {
        "client_id": client_id,
        "requests_remaining": 100,  # Placeholder
        "reset_time": 3600  # Placeholder
    }


def require_rate_limit(requests_per_hour: int = 100):
    """Dependency factory for rate limiting"""
    def rate_limit_wrapper(
        rate_limit_info: Dict[str, Any] = Depends(rate_limit_checker)
    ) -> Dict[str, Any]:
        if rate_limit_info["requests_remaining"] <= 0:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
                headers={
                    "X-RateLimit-Limit": str(requests_per_hour),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(rate_limit_info["reset_time"])
                }
            )
        
        return rate_limit_info
    
    return rate_limit_wrapper


# Common dependency combinations
require_admin = require_roles(["admin", "super_admin"])
require_super_admin = require_roles(["super_admin"])
require_verified_user = require_verification_status(email_verified=True)
require_verified_admin = require_roles(["admin", "super_admin"]) and require_verification_status(email_verified=True)

# Permission-based dependencies
require_certificate_read = require_permissions(["certificate:read"])
require_certificate_write = require_permissions(["certificate:write"])
require_certificate_verify = require_permissions(["certificate:verify"])
require_organization_manage = require_permissions(["organization:manage"])
require_user_manage = require_permissions(["user:manage"])
require_fraud_manage = require_permissions(["fraud:manage"])
require_system_admin = require_permissions(["system:admin"])


class PaginationParams:
    """Pagination parameters for list endpoints"""
    def __init__(
        self,
        page: int = 1,
        size: int = 20,
        max_size: int = 100
    ):
        self.page = max(1, page)
        self.size = min(max(1, size), max_size)
        self.offset = (self.page - 1) * self.size


def get_pagination_params(
    page: int = 1,
    size: int = 20
) -> PaginationParams:
    """Dependency for pagination parameters"""
    return PaginationParams(page=page, size=size)


class SortingParams:
    """Sorting parameters for list endpoints"""
    def __init__(
        self,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ):
        self.sort_by = sort_by
        self.sort_order = sort_order.lower() if sort_order.lower() in ["asc", "desc"] else "desc"


def get_sorting_params(
    sort_by: str = "created_at",
    sort_order: str = "desc"
) -> SortingParams:
    """Dependency for sorting parameters"""
    return SortingParams(sort_by=sort_by, sort_order=sort_order)


class FilterParams:
    """Base filtering parameters"""
    def __init__(
        self,
        search: Optional[str] = None,
        status: Optional[str] = None,
        created_from: Optional[str] = None,
        created_to: Optional[str] = None
    ):
        self.search = search.strip() if search else None
        self.status = status
        self.created_from = created_from
        self.created_to = created_to


def get_filter_params(
    search: Optional[str] = None,
    status: Optional[str] = None,
    created_from: Optional[str] = None,
    created_to: Optional[str] = None
) -> FilterParams:
    """Dependency for filtering parameters"""
    return FilterParams(
        search=search,
        status=status,
        created_from=created_from,
        created_to=created_to
    )


def get_db_with_retry() -> Session:
    """Database session with retry logic"""
    from app.utils import retry_operation
    
    def get_session():
        return next(get_db())
    
    return retry_operation(get_session, max_retries=3)


# Export commonly used dependency combinations
__all__ = [
    "get_current_user",
    "get_current_user_optional",
    "get_current_organization",
    "require_roles",
    "require_permissions",
    "require_verification_status",
    "require_organization_access",
    "require_api_key",
    "validate_api_key",
    "get_request_metadata",
    "require_content_type",
    "rate_limit_checker",
    "require_rate_limit",
    "require_admin",
    "require_super_admin",
    "require_verified_user",
    "require_verified_admin",
    "require_certificate_read",
    "require_certificate_write",
    "require_certificate_verify",
    "require_organization_manage",
    "require_user_manage",
    "require_fraud_manage",
    "require_system_admin",
    "get_pagination_params",
    "get_sorting_params",
    "get_filter_params",
    "get_db_with_retry",
    "PaginationParams",
    "SortingParams",
    "FilterParams"
]
