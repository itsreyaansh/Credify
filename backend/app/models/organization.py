"""
Organization model for institutions and government bodies
"""

from sqlalchemy import Column, String, Enum, UUID, DateTime, JSON, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
import uuid

from app.database import Base


class OrganizationType(str, enum.Enum):
    """Types of organizations in the system"""
    UNIVERSITY = "university"
    COLLEGE = "college"
    SCHOOL = "school"
    GOVERNMENT = "government"
    PROFESSIONAL_COUNCIL = "professional_council"
    CERTIFICATION_BODY = "certification_body"


class RecognitionStatus(str, enum.Enum):
    """Recognition status of organizations"""
    VERIFIED = "verified"
    PENDING = "pending"
    SUSPENDED = "suspended"
    REJECTED = "rejected"


class Organization(Base):
    """Organization model for educational institutions and government bodies"""
    
    __tablename__ = "organizations"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Basic information
    name = Column(String(255), nullable=False, index=True)
    short_name = Column(String(100), nullable=True)
    type = Column(Enum(OrganizationType), nullable=False)
    
    # Location
    state_code = Column(String(2), nullable=False, index=True)
    city = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    pincode = Column(String(10), nullable=True)
    
    # Status and recognition
    recognition_status = Column(Enum(RecognitionStatus), default=RecognitionStatus.PENDING, nullable=False)
    
    # Contact information
    contact_info = Column(JSON, default=dict, nullable=False)
    
    # Verification details
    verification_stats = Column(JSON, default=dict, nullable=False)
    
    # Additional metadata
    establishment_year = Column(String(4), nullable=True)
    registration_number = Column(String(100), nullable=True, unique=True)
    website_url = Column(String(255), nullable=True)
    logo_url = Column(String(255), nullable=True)
    
    # Accreditation details
    accreditation_info = Column(JSON, default=dict, nullable=False)
    
    # Active status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Audit fields
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    users = relationship("User", back_populates="organization")
    certificates = relationship("Certificate", back_populates="issuing_institution")
    
    def __repr__(self):
        return f"<Organization(id={self.id}, name={self.name}, type={self.type})>"
    
    @property
    def full_address(self) -> str:
        """Get formatted full address"""
        parts = []
        if self.address:
            parts.append(self.address)
        if self.city:
            parts.append(self.city)
        if self.state_code:
            from app.config import INDIAN_STATES
            state_name = INDIAN_STATES.get(self.state_code, self.state_code)
            parts.append(state_name)
        if self.pincode:
            parts.append(self.pincode)
        
        return ", ".join(parts)
    
    @property
    def is_verified(self) -> bool:
        """Check if organization is verified"""
        return self.recognition_status == RecognitionStatus.VERIFIED
    
    @property
    def contact_email(self) -> str:
        """Get primary contact email"""
        return self.contact_info.get("email", "")
    
    @property
    def contact_phone(self) -> str:
        """Get primary contact phone"""
        return self.contact_info.get("phone", "")
    
    def get_verification_statistics(self) -> dict:
        """Get organization's verification statistics"""
        stats = self.verification_stats
        return {
            "total_certificates": stats.get("total_certificates", 0),
            "verified_certificates": stats.get("verified_certificates", 0),
            "suspicious_certificates": stats.get("suspicious_certificates", 0),
            "verification_accuracy": stats.get("verification_accuracy", 0.0),
            "last_updated": stats.get("last_updated")
        }
    
    def update_verification_stats(self, new_certificate_status: str):
        """Update verification statistics when a certificate is processed"""
        if not self.verification_stats:
            self.verification_stats = {}
        
        # Increment total certificates
        self.verification_stats["total_certificates"] = self.verification_stats.get("total_certificates", 0) + 1
        
        # Update status-specific counters
        if new_certificate_status == "verified":
            self.verification_stats["verified_certificates"] = self.verification_stats.get("verified_certificates", 0) + 1
        elif new_certificate_status == "suspicious":
            self.verification_stats["suspicious_certificates"] = self.verification_stats.get("suspicious_certificates", 0) + 1
        
        # Calculate verification accuracy
        total = self.verification_stats.get("total_certificates", 1)
        verified = self.verification_stats.get("verified_certificates", 0)
        self.verification_stats["verification_accuracy"] = verified / total if total > 0 else 0.0
        
        # Update timestamp
        from datetime import datetime, timezone
        self.verification_stats["last_updated"] = datetime.now(timezone.utc).isoformat()
    
    def to_dict(self, include_stats: bool = False) -> dict:
        """Convert organization to dictionary"""
        data = {
            "id": str(self.id),
            "name": self.name,
            "short_name": self.short_name,
            "type": self.type.value,
            "state_code": self.state_code,
            "city": self.city,
            "full_address": self.full_address,
            "recognition_status": self.recognition_status.value,
            "is_verified": self.is_verified,
            "contact_info": self.contact_info,
            "establishment_year": self.establishment_year,
            "website_url": self.website_url,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        
        if include_stats:
            data["verification_stats"] = self.get_verification_statistics()
            data["accreditation_info"] = self.accreditation_info
        
        return data


class OrganizationApproval(Base):
    """Organization approval workflow"""
    
    __tablename__ = "organization_approvals"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    organization_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Approval details
    requested_by = Column(String(255), nullable=False)
    approved_by = Column(UUID(as_uuid=True), nullable=True)
    
    # Status
    status = Column(String(50), default="pending", nullable=False)
    
    # Documentation
    submitted_documents = Column(JSON, default=list, nullable=False)
    verification_notes = Column(Text, nullable=True)
    
    # Timing
    submitted_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    
    def __repr__(self):
        return f"<OrganizationApproval(id={self.id}, status={self.status})>"


class OrganizationAffiliation(Base):
    """Organization affiliations and partnerships"""
    
    __tablename__ = "organization_affiliations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Organizations
    parent_organization_id = Column(UUID(as_uuid=True), nullable=False)
    affiliated_organization_id = Column(UUID(as_uuid=True), nullable=False)
    
    # Affiliation details
    affiliation_type = Column(String(100), nullable=False)  # "university", "college", "branch", etc.
    start_date = Column(DateTime(timezone=True), nullable=True)
    end_date = Column(DateTime(timezone=True), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Audit
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<OrganizationAffiliation(parent={self.parent_organization_id}, affiliated={self.affiliated_organization_id})>"
