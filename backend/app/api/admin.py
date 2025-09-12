"""
Admin API routes for system administration, user management, and analytics
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from pydantic import BaseModel, EmailStr
import logging

from app.database import get_db
from app.models import User, Organization, Certificate, FraudDetection, VerificationRequest
from app.dependencies import require_admin, require_super_admin, get_current_user, get_pagination_params
from app.utils import get_password_hash, validate_email_format, generate_unique_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["Administration"])


# Pydantic models
class CreateUserRequest(BaseModel):
    full_name: str
    email: EmailStr
    role: str = "user"
    organization_id: Optional[str] = None
    password: Optional[str] = None


class UpdateUserRequest(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    organization_id: Optional[str] = None


class CreateOrganizationRequest(BaseModel):
    name: str
    organization_code: str
    organization_type: str
    address: str
    contact_email: EmailStr
    contact_phone: str
    website: Optional[str] = None


class SystemStatsResponse(BaseModel):
    total_users: int
    total_organizations: int
    total_certificates: int
    verification_requests_today: int
    fraud_detections: int
    active_sessions: int


@router.get("/dashboard", response_model=Dict[str, Any])
async def get_admin_dashboard(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get admin dashboard statistics and overview"""
    
    # Base queries with organization filtering
    if current_user.role == "super_admin":
        user_query = db.query(User)
        cert_query = db.query(Certificate)
        org_query = db.query(Organization)
        fraud_query = db.query(FraudDetection)
        verification_query = db.query(VerificationRequest)
    else:
        # Organization admin sees only their organization's data
        user_query = db.query(User).filter(User.organization_id == current_user.organization_id)
        cert_query = db.query(Certificate).filter(Certificate.issuing_institution_id == current_user.organization_id)
        org_query = db.query(Organization).filter(Organization.id == current_user.organization_id)
        fraud_query = db.query(FraudDetection).join(Certificate).filter(Certificate.issuing_institution_id == current_user.organization_id)
        verification_query = db.query(VerificationRequest).filter(VerificationRequest.requester_id.in_(
            db.query(User.id).filter(User.organization_id == current_user.organization_id)
        ))
    
    # Get counts
    total_users = user_query.count()
    total_certificates = cert_query.count()
    total_organizations = org_query.count()
    
    verified_certificates = cert_query.filter(Certificate.status == "verified").count()
    pending_certificates = cert_query.filter(Certificate.status == "pending").count()
    suspicious_certificates = cert_query.filter(Certificate.status == "suspicious").count()
    
    # Recent activity (last 30 days)
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    recent_verifications = verification_query.filter(VerificationRequest.created_at >= thirty_days_ago).count()
    recent_fraud_detections = fraud_query.filter(FraudDetection.created_at >= thirty_days_ago).count()
    
    # Today's activity
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_verifications = verification_query.filter(VerificationRequest.created_at >= today_start).count()
    
    # Get recent certificates
    recent_certificates = cert_query.order_by(Certificate.created_at.desc()).limit(5).all()
    
    return {
        "summary": {
            "total_users": total_users,
            "total_organizations": total_organizations,
            "total_certificates": total_certificates,
            "verified_certificates": verified_certificates,
            "pending_certificates": pending_certificates,
            "suspicious_certificates": suspicious_certificates,
            "verification_rate": (verified_certificates / total_certificates * 100) if total_certificates > 0 else 0
        },
        "activity": {
            "recent_verifications": recent_verifications,
            "recent_fraud_detections": recent_fraud_detections,
            "today_verifications": today_verifications
        },
        "recent_certificates": [cert.to_dict() for cert in recent_certificates]
    }


@router.get("/users", response_model=Dict[str, Any])
async def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """List all users with filtering and pagination"""
    
    # Base query
    query = db.query(User)
    
    # Organization filtering for non-super-admin
    if current_user.role != "super_admin" and current_user.organization_id:
        query = query.filter(User.organization_id == current_user.organization_id)
    
    # Apply filters
    if search:
        query = query.filter(
            or_(
                User.full_name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%")
            )
        )
    
    if role:
        query = query.filter(User.role == role)
    
    if status == "active":
        query = query.filter(User.is_active == True)
    elif status == "inactive":
        query = query.filter(User.is_active == False)
    
    # Get total count
    total_count = query.count()
    
    # Apply pagination
    offset = (page - 1) * size
    users = query.offset(offset).limit(size).all()
    
    # Convert to response format
    user_list = []
    for user in users:
        user_data = user.to_dict()
        if user.organization:
            user_data["organization"] = user.organization.to_dict()
        user_list.append(user_data)
    
    return {
        "users": user_list,
        "pagination": {
            "page": page,
            "size": size,
            "total": total_count,
            "pages": (total_count + size - 1) // size
        }
    }


@router.post("/users", response_model=Dict[str, Any])
async def create_user(
    user_data: CreateUserRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Create a new user"""
    
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Validate role permissions
    if current_user.role != "super_admin":
        if user_data.role in ["super_admin", "admin"] and user_data.organization_id != current_user.organization_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot create admin users for other organizations"
            )
    
    # Generate password if not provided
    password = user_data.password or generate_unique_id("PASS")[:12]
    
    # Create user
    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        hashed_password=get_password_hash(password),
        role=user_data.role,
        organization_id=user_data.organization_id,
        is_active=True,
        created_by_id=current_user.id
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return {
        "message": "User created successfully",
        "user_id": str(new_user.id),
        "email": new_user.email,
        "temporary_password": password if not user_data.password else None
    }


@router.put("/users/{user_id}", response_model=Dict[str, Any])
async def update_user(
    user_id: str,
    user_data: UpdateUserRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update user information"""
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Check permissions
    if current_user.role != "super_admin":
        if user.organization_id != current_user.organization_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify users from other organizations"
            )
    
    # Update fields
    if user_data.full_name:
        user.full_name = user_data.full_name
    
    if user_data.role:
        # Additional role change validation
        if current_user.role != "super_admin" and user_data.role == "super_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot assign super admin role"
            )
        user.role = user_data.role
    
    if user_data.is_active is not None:
        user.is_active = user_data.is_active
    
    if user_data.organization_id:
        user.organization_id = user_data.organization_id
    
    user.updated_by_id = current_user.id
    user.updated_at = datetime.now(timezone.utc)
    
    db.commit()
    
    return {
        "message": "User updated successfully",
        "user": user.to_dict()
    }


@router.delete("/users/{user_id}", response_model=Dict[str, Any])
async def delete_user(
    user_id: str,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Delete a user (super admin only)"""
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Prevent self-deletion
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )
    
    # Soft delete by deactivating
    user.is_active = False
    user.updated_by_id = current_user.id
    user.updated_at = datetime.now(timezone.utc)
    
    db.commit()
    
    return {"message": "User deactivated successfully"}


@router.get("/organizations", response_model=Dict[str, Any])
async def list_organizations(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    org_type: Optional[str] = Query(None),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """List all organizations"""
    
    # Base query
    query = db.query(Organization)
    
    # Organization filtering for non-super-admin
    if current_user.role != "super_admin" and current_user.organization_id:
        query = query.filter(Organization.id == current_user.organization_id)
    
    # Apply filters
    if search:
        query = query.filter(
            or_(
                Organization.name.ilike(f"%{search}%"),
                Organization.organization_code.ilike(f"%{search}%")
            )
        )
    
    if org_type:
        query = query.filter(Organization.organization_type == org_type)
    
    # Get total count
    total_count = query.count()
    
    # Apply pagination
    offset = (page - 1) * size
    organizations = query.offset(offset).limit(size).all()
    
    return {
        "organizations": [org.to_dict(include_stats=True) for org in organizations],
        "pagination": {
            "page": page,
            "size": size,
            "total": total_count,
            "pages": (total_count + size - 1) // size
        }
    }


@router.post("/organizations", response_model=Dict[str, Any])
async def create_organization(
    org_data: CreateOrganizationRequest,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Create a new organization (super admin only)"""
    
    # Check if organization code already exists
    existing_org = db.query(Organization).filter(
        Organization.organization_code == org_data.organization_code.upper()
    ).first()
    
    if existing_org:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization code already exists"
        )
    
    # Create organization
    new_org = Organization(
        name=org_data.name,
        organization_code=org_data.organization_code.upper(),
        organization_type=org_data.organization_type,
        address=org_data.address,
        contact_email=org_data.contact_email,
        contact_phone=org_data.contact_phone,
        website=org_data.website,
        is_verified=False
    )
    
    db.add(new_org)
    db.commit()
    db.refresh(new_org)
    
    return {
        "message": "Organization created successfully",
        "organization": new_org.to_dict()
    }


@router.get("/analytics/overview", response_model=Dict[str, Any])
async def get_system_analytics(
    period: str = Query("30d", regex="^(7d|30d|90d|1y)$"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get comprehensive system analytics"""
    
    # Calculate date range
    if period == "7d":
        start_date = datetime.now(timezone.utc) - timedelta(days=7)
    elif period == "30d":
        start_date = datetime.now(timezone.utc) - timedelta(days=30)
    elif period == "90d":
        start_date = datetime.now(timezone.utc) - timedelta(days=90)
    else:  # 1y
        start_date = datetime.now(timezone.utc) - timedelta(days=365)
    
    # Base queries with organization filtering
    if current_user.role == "super_admin":
        cert_query = db.query(Certificate)
        verification_query = db.query(VerificationRequest)
        fraud_query = db.query(FraudDetection)
    else:
        cert_query = db.query(Certificate).filter(Certificate.issuing_institution_id == current_user.organization_id)
        verification_query = db.query(VerificationRequest).filter(VerificationRequest.requester_id.in_(
            db.query(User.id).filter(User.organization_id == current_user.organization_id)
        ))
        fraud_query = db.query(FraudDetection).join(Certificate).filter(
            Certificate.issuing_institution_id == current_user.organization_id
        )
    
    # Certificate statistics
    total_certificates = cert_query.count()
    period_certificates = cert_query.filter(Certificate.created_at >= start_date).count()
    
    # Verification statistics
    total_verifications = verification_query.count()
    period_verifications = verification_query.filter(VerificationRequest.created_at >= start_date).count()
    
    # Fraud statistics
    total_fraud_detections = fraud_query.count()
    period_fraud_detections = fraud_query.filter(FraudDetection.created_at >= start_date).count()
    
    # Status breakdown
    status_breakdown = {
        "verified": cert_query.filter(Certificate.status == "verified").count(),
        "pending": cert_query.filter(Certificate.status == "pending").count(),
        "suspicious": cert_query.filter(Certificate.status == "suspicious").count(),
        "rejected": cert_query.filter(Certificate.status == "rejected").count()
    }
    
    return {
        "period": period,
        "summary": {
            "total_certificates": total_certificates,
            "period_certificates": period_certificates,
            "total_verifications": total_verifications,
            "period_verifications": period_verifications,
            "total_fraud_detections": total_fraud_detections,
            "period_fraud_detections": period_fraud_detections
        },
        "status_breakdown": status_breakdown,
        "trends": {
            "certificates_growth": period_certificates,
            "verification_rate": (status_breakdown["verified"] / total_certificates * 100) if total_certificates > 0 else 0,
            "fraud_detection_rate": (total_fraud_detections / total_certificates * 100) if total_certificates > 0 else 0
        }
    }


@router.get("/fraud-reports", response_model=Dict[str, Any])
async def get_fraud_reports(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get fraud detection reports"""
    
    # Base query
    query = db.query(FraudDetection)
    
    # Organization filtering for non-super-admin
    if current_user.role != "super_admin" and current_user.organization_id:
        query = query.join(Certificate).filter(Certificate.issuing_institution_id == current_user.organization_id)
    
    # Apply filters
    if status:
        query = query.filter(FraudDetection.review_status == status)
    
    if severity:
        query = query.filter(FraudDetection.severity == severity)
    
    # Get total count
    total_count = query.count()
    
    # Apply pagination
    offset = (page - 1) * size
    fraud_reports = query.order_by(FraudDetection.created_at.desc()).offset(offset).limit(size).all()
    
    # Convert to response format
    reports_list = []
    for report in fraud_reports:
        report_data = report.to_dict(include_evidence=True, include_metadata=True)
        if report.certificate:
            report_data["certificate"] = report.certificate.to_dict()
        reports_list.append(report_data)
    
    return {
        "fraud_reports": reports_list,
        "pagination": {
            "page": page,
            "size": size,
            "total": total_count,
            "pages": (total_count + size - 1) // size
        }
    }


@router.put("/fraud-reports/{fraud_id}/review", response_model=Dict[str, Any])
async def review_fraud_report(
    fraud_id: str,
    review_status: str,
    review_notes: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Review and update fraud detection status"""
    
    fraud_detection = db.query(FraudDetection).filter(FraudDetection.id == fraud_id).first()
    
    if not fraud_detection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fraud report not found"
        )
    
    # Update review status
    fraud_detection.update_review_status(review_status, str(current_user.id), review_notes)
    
    db.commit()
    
    return {
        "message": "Fraud report reviewed successfully",
        "fraud_id": fraud_id,
        "review_status": review_status
    }


@router.get("/system-health", response_model=Dict[str, Any])
async def get_system_health(
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Get system health and performance metrics"""
    
    # Database statistics
    user_count = db.query(User).count()
    org_count = db.query(Organization).count()
    cert_count = db.query(Certificate).count()
    
    # Recent activity (last 24 hours)
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    recent_activity = {
        "new_users": db.query(User).filter(User.created_at >= yesterday).count(),
        "new_certificates": db.query(Certificate).filter(Certificate.created_at >= yesterday).count(),
        "verification_requests": db.query(VerificationRequest).filter(VerificationRequest.created_at >= yesterday).count()
    }
    
    return {
        "system_status": "healthy",
        "database": {
            "total_users": user_count,
            "total_organizations": org_count,
            "total_certificates": cert_count
        },
        "recent_activity": recent_activity,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
