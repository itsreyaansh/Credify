"""
Certificate processing API routes for uploading, verifying, and managing certificates
"""

from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile, Form, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, validator
import uuid
import logging

from app.database import get_db
from app.models import Certificate, Organization, User, VerificationRequest
from app.dependencies import (
    get_current_user, get_current_user_optional, require_admin,
    get_pagination_params, get_sorting_params, get_filter_params,
    PaginationParams, SortingParams, FilterParams
)
from app.utils import (
    generate_unique_id, generate_certificate_hash, validate_file_type,
    generate_secure_filename, ALLOWED_FILE_EXTENSIONS, MAX_FILE_SIZE
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/certificates", tags=["Certificates"])


# Pydantic models
class CertificateUploadRequest(BaseModel):
    student_name: str
    course_name: str
    certificate_type: str = "degree"
    institution_id: Optional[str] = None
    issue_date: Optional[str] = None
    
    @validator('student_name')
    def validate_student_name(cls, v):
        if len(v.strip()) < 2:
            raise ValueError('Student name must be at least 2 characters')
        return v.strip()


class CertificateVerificationRequest(BaseModel):
    certificate_number: str
    student_name: Optional[str] = None
    institution_name: Optional[str] = None


class CertificateResponse(BaseModel):
    id: str
    certificate_number: str
    student_name: str
    course_name: str
    certificate_type: str
    status: str
    confidence_score: Optional[float] = None
    verification_count: str
    created_at: datetime
    issuing_institution: Optional[Dict[str, Any]] = None


@router.post("/upload", response_model=Dict[str, Any])
async def upload_certificate(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    student_name: str = Form(...),
    course_name: str = Form(...),
    certificate_type: str = Form("degree"),
    institution_id: Optional[str] = Form(None),
    issue_date: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload and process a certificate for verification"""
    
    # Validate file
    if not validate_file_type(file.filename, ALLOWED_FILE_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Allowed: JPG, PNG, PDF, WEBP"
        )
    
    if file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    # Generate secure filename and save file
    secure_filename = generate_secure_filename(file.filename)
    file_path = f"uploads/certificates/{secure_filename}"
    
    # Create certificate record
    certificate = Certificate(
        certificate_number=generate_unique_id("CERT"),
        student_name=student_name.strip(),
        course_name=course_name.strip(),
        certificate_type=certificate_type,
        issuing_institution_id=institution_id if institution_id else None,
        original_file_url=file_path,
        file_type=file.content_type,
        file_size_bytes=str(file.size),
        status="pending"
    )
    
    db.add(certificate)
    db.commit()
    db.refresh(certificate)
    
    # Create verification request
    verification_request = VerificationRequest(
        request_id=generate_unique_id("VR"),
        requester_id=current_user.id,
        certificate_id=certificate.id,
        request_type="upload",
        input_data={
            "student_name": student_name,
            "course_name": course_name,
            "certificate_type": certificate_type
        },
        file_urls=[file_path]
    )
    
    db.add(verification_request)
    db.commit()
    
    # Queue for processing (placeholder for background task)
    background_tasks.add_task(process_certificate, certificate.id, file_path)
    
    return {
        "message": "Certificate uploaded successfully",
        "certificate_id": str(certificate.id),
        "verification_request_id": str(verification_request.id),
        "status": "processing"
    }


@router.get("/verify", response_model=Dict[str, Any])
async def verify_certificate(
    certificate_number: str,
    student_name: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Verify a certificate by certificate number"""
    
    # Build query
    query = db.query(Certificate).filter(Certificate.certificate_number == certificate_number)
    
    if student_name:
        query = query.filter(Certificate.student_name.ilike(f"%{student_name}%"))
    
    certificate = query.first()
    
    if not certificate:
        return {
            "verified": False,
            "message": "Certificate not found",
            "certificate_number": certificate_number
        }
    
    # Increment verification count
    certificate.increment_verification_count()
    db.commit()
    
    # Create verification request for tracking
    if current_user:
        verification_request = VerificationRequest(
            request_id=generate_unique_id("VR"),
            requester_id=current_user.id,
            certificate_id=certificate.id,
            request_type="lookup",
            input_data={
                "certificate_number": certificate_number,
                "student_name": student_name
            }
        )
        verification_request.complete_processing({
            "verified": certificate.is_verified,
            "status": certificate.status
        }, certificate.confidence_score)
        
        db.add(verification_request)
        db.commit()
    
    return {
        "verified": certificate.is_verified,
        "certificate": certificate.to_public_dict(),
        "verification_details": {
            "status": certificate.status,
            "confidence_level": certificate.verification_confidence_level,
            "verification_count": certificate.verification_count,
            "last_verified": certificate.last_verified_at.isoformat() if certificate.last_verified_at else None
        }
    }


@router.get("/", response_model=Dict[str, Any])
async def list_certificates(
    pagination: PaginationParams = Depends(get_pagination_params),
    sorting: SortingParams = Depends(get_sorting_params),
    filters: FilterParams = Depends(get_filter_params),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List certificates with pagination and filtering"""
    
    # Base query
    query = db.query(Certificate)
    
    # Apply user-based filtering
    if current_user.role == "user":
        # Regular users can only see their own certificates or public ones
        query = query.filter(
            (Certificate.is_public == True) |
            (Certificate.verified_by_id == current_user.id)
        )
    elif current_user.role == "admin" and current_user.organization_id:
        # Org admins can see their organization's certificates
        query = query.filter(Certificate.issuing_institution_id == current_user.organization_id)
    
    # Apply filters
    if filters.search:
        query = query.filter(
            (Certificate.student_name.ilike(f"%{filters.search}%")) |
            (Certificate.course_name.ilike(f"%{filters.search}%")) |
            (Certificate.certificate_number.ilike(f"%{filters.search}%"))
        )
    
    if filters.status:
        query = query.filter(Certificate.status == filters.status)
    
    # Apply sorting
    if sorting.sort_by == "created_at":
        if sorting.sort_order == "desc":
            query = query.order_by(Certificate.created_at.desc())
        else:
            query = query.order_by(Certificate.created_at.asc())
    elif sorting.sort_by == "student_name":
        if sorting.sort_order == "desc":
            query = query.order_by(Certificate.student_name.desc())
        else:
            query = query.order_by(Certificate.student_name.asc())
    
    # Get total count
    total_count = query.count()
    
    # Apply pagination
    certificates = query.offset(pagination.offset).limit(pagination.size).all()
    
    # Convert to response format
    certificate_list = []
    for cert in certificates:
        cert_data = cert.to_dict(include_sensitive=current_user.role in ["admin", "super_admin"])
        if cert.issuing_institution:
            cert_data["issuing_institution"] = cert.issuing_institution.to_dict()
        certificate_list.append(cert_data)
    
    return {
        "certificates": certificate_list,
        "pagination": {
            "page": pagination.page,
            "size": pagination.size,
            "total": total_count,
            "pages": (total_count + pagination.size - 1) // pagination.size
        }
    }


@router.get("/{certificate_id}", response_model=Dict[str, Any])
async def get_certificate(
    certificate_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed certificate information"""
    
    certificate = db.query(Certificate).filter(Certificate.id == certificate_id).first()
    
    if not certificate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found"
        )
    
    # Check access permissions
    can_access = (
        current_user.role == "super_admin" or
        certificate.is_public or
        (current_user.role == "admin" and current_user.organization_id == certificate.issuing_institution_id) or
        (certificate.verified_by_id == current_user.id)
    )
    
    if not can_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this certificate"
        )
    
    include_sensitive = current_user.role in ["admin", "super_admin"]
    certificate_data = certificate.to_dict(include_sensitive=include_sensitive, include_extracted_data=include_sensitive)
    
    if certificate.issuing_institution:
        certificate_data["issuing_institution"] = certificate.issuing_institution.to_dict()
    
    return {"certificate": certificate_data}


@router.put("/{certificate_id}/status", response_model=Dict[str, Any])
async def update_certificate_status(
    certificate_id: str,
    status: str,
    notes: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update certificate verification status (admin only)"""
    
    certificate = db.query(Certificate).filter(Certificate.id == certificate_id).first()
    
    if not certificate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found"
        )
    
    # Check if admin has access to this certificate
    if (current_user.role != "super_admin" and 
        current_user.organization_id != certificate.issuing_institution_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this certificate"
        )
    
    # Update status
    old_status = certificate.status
    certificate.status = status
    certificate.verified_by_id = current_user.id
    certificate.updated_at = datetime.now(timezone.utc)
    
    if notes:
        certificate.notes = notes
    
    db.commit()
    
    return {
        "message": "Certificate status updated successfully",
        "certificate_id": certificate_id,
        "old_status": old_status,
        "new_status": status
    }


@router.post("/batch-verify", response_model=Dict[str, Any])
async def batch_verify_certificates(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Batch verify certificates from CSV/Excel file"""
    
    if not file.filename.endswith(('.csv', '.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Please upload CSV or Excel file"
        )
    
    # Create batch verification request
    batch_request = {
        "batch_id": generate_unique_id("BATCH"),
        "requester_id": str(current_user.id),
        "total_items": 0,
        "processed_items": 0,
        "successful_items": 0,
        "failed_items": 0,
        "status": "processing"
    }
    
    return {
        "message": "Batch verification started",
        "batch_id": batch_request["batch_id"],
        "status": "processing"
    }


@router.get("/analytics/stats", response_model=Dict[str, Any])
async def get_certificate_analytics(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get certificate analytics and statistics"""
    
    # Base query
    query = db.query(Certificate)
    
    # Filter by organization for non-super-admin
    if current_user.role != "super_admin" and current_user.organization_id:
        query = query.filter(Certificate.issuing_institution_id == current_user.organization_id)
    
    # Get counts by status
    total_certificates = query.count()
    verified_count = query.filter(Certificate.status == "verified").count()
    pending_count = query.filter(Certificate.status == "pending").count()
    suspicious_count = query.filter(Certificate.status == "suspicious").count()
    
    # Get recent activity
    recent_certificates = query.order_by(Certificate.created_at.desc()).limit(10).all()
    
    return {
        "summary": {
            "total_certificates": total_certificates,
            "verified_certificates": verified_count,
            "pending_certificates": pending_count,
            "suspicious_certificates": suspicious_count,
            "verification_rate": (verified_count / total_certificates * 100) if total_certificates > 0 else 0
        },
        "recent_activity": [cert.to_dict() for cert in recent_certificates]
    }


# Background task function
def process_certificate(certificate_id: str, file_path: str):
    """Background task to process uploaded certificate"""
    # Placeholder for actual processing logic
    logger.info(f"Processing certificate {certificate_id} from {file_path}")
    # Would implement OCR, fraud detection, etc. here
