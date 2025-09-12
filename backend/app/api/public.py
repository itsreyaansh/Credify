"""
Public API routes for certificate verification, search, and public information
"""

from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
import logging

from app.database import get_db
from app.models import Certificate, Organization, VerificationRequest
from app.dependencies import get_current_user_optional, rate_limit_checker
from app.utils import generate_unique_id, mask_sensitive_data

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/public", tags=["Public"])


# Pydantic models
class PublicVerificationRequest(BaseModel):
    certificate_number: str
    student_name: Optional[str] = None


class PublicSearchRequest(BaseModel):
    query: str
    search_type: str = "certificate"  # "certificate", "institution", "student"


class PublicCertificateResponse(BaseModel):
    certificate_number: str
    student_name: str
    course_name: str
    certificate_type: str
    issue_date: Optional[str] = None
    status: str
    confidence_level: str
    issuing_institution: str
    verification_count: str
    last_verified: Optional[str] = None


@router.get("/", response_model=Dict[str, Any])
async def public_api_info():
    """Get public API information and endpoints"""
    return {
        "api_name": "Credify Public API",
        "version": "1.0.0",
        "description": "Public certificate verification and search API",
        "endpoints": {
            "verify": "/api/public/verify",
            "search": "/api/public/search",
            "institutions": "/api/public/institutions",
            "stats": "/api/public/stats"
        },
        "rate_limits": {
            "verification": "100 requests per hour",
            "search": "50 requests per hour",
            "general": "200 requests per hour"
        },
        "support": {
            "documentation": "https://api.credify.reyaansh.tech/docs",
            "email": "support@credify.reyaansh.tech"
        }
    }


@router.post("/verify", response_model=Dict[str, Any])
async def public_verify_certificate(
    verification_request: PublicVerificationRequest,
    request: Request,
    db: Session = Depends(get_db),
    rate_limit_info: Dict[str, Any] = Depends(rate_limit_checker),
    current_user: Optional[Any] = Depends(get_current_user_optional)
):
    """Publicly verify a certificate by certificate number"""
    
    # Build query
    query = db.query(Certificate).filter(
        Certificate.certificate_number == verification_request.certificate_number
    )
    
    # Add student name filter if provided
    if verification_request.student_name:
        query = query.filter(
            Certificate.student_name.ilike(f"%{verification_request.student_name.strip()}%")
        )
    
    certificate = query.first()
    
    # Create verification request for tracking
    verification_tracking = VerificationRequest(
        request_id=generate_unique_id("PUB"),
        requester_id=current_user.id if current_user else None,
        certificate_id=certificate.id if certificate else None,
        request_type="lookup",
        priority="normal",
        input_data={
            "certificate_number": verification_request.certificate_number,
            "student_name": verification_request.student_name,
            "source": "public_api"
        },
        ip_address=request.client.host if request.client else "unknown",
        user_agent=request.headers.get("user-agent", "unknown")
    )
    
    if not certificate:
        verification_tracking.fail_processing("Certificate not found", can_retry=False)
        db.add(verification_tracking)
        db.commit()
        
        return {
            "verified": False,
            "message": "Certificate not found or not publicly available",
            "certificate_number": verification_request.certificate_number,
            "search_performed": True,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    # Check if certificate is publicly accessible
    if not certificate.is_public and certificate.status != "verified":
        verification_tracking.fail_processing("Certificate not publicly accessible", can_retry=False)
        db.add(verification_tracking)
        db.commit()
        
        return {
            "verified": False,
            "message": "Certificate information is not publicly available",
            "certificate_number": verification_request.certificate_number,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    # Increment verification count
    certificate.increment_verification_count()
    
    # Complete verification tracking
    verification_tracking.certificate_id = certificate.id
    verification_tracking.complete_processing({
        "verified": certificate.is_verified,
        "status": certificate.status,
        "public_access": True
    }, certificate.confidence_score)
    
    db.add(verification_tracking)
    db.commit()
    
    # Prepare response data (public-safe)
    response_data = {
        "verified": certificate.is_verified,
        "certificate": {
            "certificate_number": certificate.certificate_number,
            "student_name": certificate.student_name,
            "course_name": certificate.course_name,
            "certificate_type": certificate.certificate_type,
            "issue_date": certificate.issue_date.isoformat() if certificate.issue_date else None,
            "status": certificate.status,
            "confidence_level": certificate.verification_confidence_level,
            "verification_count": certificate.verification_count,
            "last_verified": certificate.last_verified_at.isoformat() if certificate.last_verified_at else None
        },
        "issuing_institution": {
            "name": certificate.issuing_institution.name if certificate.issuing_institution else "Unknown",
            "type": certificate.issuing_institution.organization_type if certificate.issuing_institution else "Unknown",
            "verified": certificate.issuing_institution.is_verified if certificate.issuing_institution else False
        } if certificate.issuing_institution else None,
        "verification_details": {
            "verification_performed": True,
            "verification_timestamp": datetime.now(timezone.utc).isoformat(),
            "verification_source": "Credify Public API",
            "request_id": verification_tracking.request_id
        },
        "disclaimer": "This verification is provided for informational purposes only. For official verification, please contact the issuing institution directly."
    }
    
    return response_data


@router.get("/search", response_model=Dict[str, Any])
async def public_search(
    q: str = Query(..., min_length=3, max_length=100, description="Search query"),
    type: str = Query("certificate", regex="^(certificate|institution|student)$"),
    page: int = Query(1, ge=1, le=50),
    size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    rate_limit_info: Dict[str, Any] = Depends(rate_limit_checker)
):
    """Public search for certificates, institutions, or students"""
    
    results = []
    total_count = 0
    
    if type == "certificate":
        # Search certificates that are publicly accessible
        query = db.query(Certificate).filter(
            Certificate.is_public == True,
            Certificate.status == "verified"
        ).filter(
            Certificate.certificate_number.ilike(f"%{q}%") |
            Certificate.course_name.ilike(f"%{q}%")
        )
        
        total_count = query.count()
        certificates = query.offset((page - 1) * size).limit(size).all()
        
        for cert in certificates:
            results.append({
                "type": "certificate",
                "certificate_number": cert.certificate_number,
                "student_name": cert.student_name,
                "course_name": cert.course_name,
                "certificate_type": cert.certificate_type,
                "issuing_institution": cert.issuing_institution.name if cert.issuing_institution else "Unknown",
                "issue_date": cert.issue_date.isoformat() if cert.issue_date else None,
                "verification_count": cert.verification_count
            })
    
    elif type == "institution":
        # Search verified institutions
        query = db.query(Organization).filter(
            Organization.is_verified == True
        ).filter(
            Organization.name.ilike(f"%{q}%") |
            Organization.organization_code.ilike(f"%{q}%")
        )
        
        total_count = query.count()
        institutions = query.offset((page - 1) * size).limit(size).all()
        
        for org in institutions:
            # Count public certificates for this institution
            cert_count = db.query(Certificate).filter(
                Certificate.issuing_institution_id == org.id,
                Certificate.is_public == True,
                Certificate.status == "verified"
            ).count()
            
            results.append({
                "type": "institution",
                "name": org.name,
                "organization_code": org.organization_code,
                "organization_type": org.organization_type,
                "address": org.address,
                "website": org.website,
                "verified": org.is_verified,
                "public_certificate_count": cert_count
            })
    
    elif type == "student":
        # Search students (limited information for privacy)
        query = db.query(Certificate).filter(
            Certificate.is_public == True,
            Certificate.status == "verified",
            Certificate.student_name.ilike(f"%{q}%")
        )
        
        total_count = query.count()
        certificates = query.offset((page - 1) * size).limit(size).all()
        
        # Group by student name and show summary
        student_data = {}
        for cert in certificates:
            if cert.student_name not in student_data:
                student_data[cert.student_name] = {
                    "type": "student",
                    "student_name": cert.student_name,
                    "certificates": [],
                    "institution_count": set()
                }
            
            student_data[cert.student_name]["certificates"].append({
                "certificate_number": cert.certificate_number,
                "course_name": cert.course_name,
                "certificate_type": cert.certificate_type,
                "issuing_institution": cert.issuing_institution.name if cert.issuing_institution else "Unknown"
            })
            
            if cert.issuing_institution:
                student_data[cert.student_name]["institution_count"].add(cert.issuing_institution.name)
        
        for student_name, data in student_data.items():
            data["institution_count"] = len(data["institution_count"])
            data["certificate_count"] = len(data["certificates"])
            results.append(data)
    
    return {
        "query": q,
        "search_type": type,
        "results": results,
        "pagination": {
            "page": page,
            "size": size,
            "total": total_count,
            "pages": (total_count + size - 1) // size
        },
        "search_performed_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/institutions", response_model=Dict[str, Any])
async def list_public_institutions(
    page: int = Query(1, ge=1, le=100),
    size: int = Query(20, ge=1, le=100),
    type: Optional[str] = Query(None, regex="^(university|college|school|government|professional_council|certification_body)$"),
    state: Optional[str] = Query(None, min_length=2, max_length=2),
    db: Session = Depends(get_db)
):
    """Get list of verified institutions"""
    
    # Base query for verified institutions
    query = db.query(Organization).filter(Organization.is_verified == True)
    
    # Apply filters
    if type:
        query = query.filter(Organization.organization_type == type)
    
    if state:
        query = query.filter(Organization.state_code == state.upper())
    
    # Get total count
    total_count = query.count()
    
    # Apply pagination and get results
    institutions = query.order_by(Organization.name).offset((page - 1) * size).limit(size).all()
    
    # Prepare response data
    institution_list = []
    for org in institutions:
        # Count public certificates
        cert_count = db.query(Certificate).filter(
            Certificate.issuing_institution_id == org.id,
            Certificate.is_public == True,
            Certificate.status == "verified"
        ).count()
        
        institution_data = {
            "name": org.name,
            "organization_code": org.organization_code,
            "organization_type": org.organization_type,
            "address": org.address,
            "website": org.website,
            "established_year": org.establishment_year,
            "public_certificate_count": cert_count,
            "verified": org.is_verified
        }
        
        institution_list.append(institution_data)
    
    return {
        "institutions": institution_list,
        "pagination": {
            "page": page,
            "size": size,
            "total": total_count,
            "pages": (total_count + size - 1) // size
        },
        "filters_applied": {
            "type": type,
            "state": state
        }
    }


@router.get("/stats", response_model=Dict[str, Any])
async def get_public_statistics(
    db: Session = Depends(get_db)
):
    """Get public platform statistics"""
    
    # Count verified and public certificates
    total_verified_certificates = db.query(Certificate).filter(
        Certificate.status == "verified",
        Certificate.is_public == True
    ).count()
    
    # Count verified institutions
    total_institutions = db.query(Organization).filter(
        Organization.is_verified == True
    ).count()
    
    # Count recent verification activity (last 30 days)
    thirty_days_ago = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=30)
    recent_verifications = db.query(VerificationRequest).filter(
        VerificationRequest.created_at >= thirty_days_ago,
        VerificationRequest.status == "completed"
    ).count()
    
    # Institution type breakdown
    institution_types = db.query(Organization.organization_type).filter(
        Organization.is_verified == True
    ).all()
    
    type_counts = {}
    for (org_type,) in institution_types:
        type_counts[org_type] = type_counts.get(org_type, 0) + 1
    
    # Certificate type breakdown
    cert_types = db.query(Certificate.certificate_type).filter(
        Certificate.status == "verified",
        Certificate.is_public == True
    ).all()
    
    cert_type_counts = {}
    for (cert_type,) in cert_types:
        cert_type_counts[cert_type] = cert_type_counts.get(cert_type, 0) + 1
    
    return {
        "platform_stats": {
            "total_verified_certificates": total_verified_certificates,
            "total_verified_institutions": total_institutions,
            "recent_verifications_30d": recent_verifications,
            "platform_launched": "2024-01-01",  # Placeholder date
            "last_updated": datetime.now(timezone.utc).isoformat()
        },
        "institution_breakdown": type_counts,
        "certificate_breakdown": cert_type_counts,
        "verification_confidence": {
            "high_confidence": db.query(Certificate).filter(
                Certificate.status == "verified",
                Certificate.is_public == True,
                Certificate.confidence_score >= 0.9
            ).count(),
            "medium_confidence": db.query(Certificate).filter(
                Certificate.status == "verified",
                Certificate.is_public == True,
                Certificate.confidence_score >= 0.7,
                Certificate.confidence_score < 0.9
            ).count()
        },
        "disclaimer": "Statistics are based on publicly available verified certificates only."
    }


@router.get("/certificate/{certificate_number}", response_model=Dict[str, Any])
async def get_public_certificate_details(
    certificate_number: str,
    db: Session = Depends(get_db),
    rate_limit_info: Dict[str, Any] = Depends(rate_limit_checker)
):
    """Get detailed public information about a specific certificate"""
    
    certificate = db.query(Certificate).filter(
        Certificate.certificate_number == certificate_number,
        Certificate.is_public == True,
        Certificate.status == "verified"
    ).first()
    
    if not certificate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found or not publicly accessible"
        )
    
    # Increment view count
    certificate.increment_verification_count()
    db.commit()
    
    # Prepare detailed response
    response_data = {
        "certificate": {
            "certificate_number": certificate.certificate_number,
            "student_name": certificate.student_name,
            "course_name": certificate.course_name,
            "certificate_type": certificate.certificate_type,
            "issue_date": certificate.issue_date.isoformat() if certificate.issue_date else None,
            "grade_obtained": certificate.grade_obtained,
            "division_class": certificate.division_class,
            "status": certificate.status,
            "confidence_level": certificate.verification_confidence_level,
            "verification_count": certificate.verification_count,
            "last_verified": certificate.last_verified_at.isoformat() if certificate.last_verified_at else None,
            "age_in_days": certificate.age_in_days,
            "is_blockchain_anchored": certificate.is_blockchain_anchored
        },
        "issuing_institution": {
            "name": certificate.issuing_institution.name,
            "organization_code": certificate.issuing_institution.organization_code,
            "organization_type": certificate.issuing_institution.organization_type,
            "address": certificate.issuing_institution.address,
            "website": certificate.issuing_institution.website,
            "verified": certificate.issuing_institution.is_verified,
            "established_year": certificate.issuing_institution.establishment_year
        } if certificate.issuing_institution else None,
        "verification_history": {
            "first_verified": certificate.created_at.isoformat(),
            "total_verifications": certificate.verification_count,
            "public_since": certificate.created_at.isoformat()  # Simplified
        },
        "authenticity_indicators": {
            "digital_signature_verified": certificate.is_blockchain_anchored,
            "issuing_institution_verified": certificate.issuing_institution.is_verified if certificate.issuing_institution else False,
            "no_fraud_indicators": not certificate.has_fraud_indicators,
            "confidence_score": float(certificate.confidence_score) if certificate.confidence_score else None
        },
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": "This information is provided for verification purposes only. For official queries, contact the issuing institution directly."
    }
    
    return response_data


@router.get("/health", response_model=Dict[str, Any])
async def public_api_health():
    """Public API health check"""
    return {
        "status": "healthy",
        "api_version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "services": {
            "verification": "online",
            "search": "online",
            "institutions": "online"
        }
    }
