"""
Certificate model - core of the verification system
"""

from sqlalchemy import Column, String, Enum, UUID, DateTime, JSON, Text, Boolean, Numeric, Date, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
import uuid
from decimal import Decimal

from app.database import Base


class CertificateType(str, enum.Enum):
    """Types of certificates"""
    DEGREE = "degree"
    DIPLOMA = "diploma"
    MARKSHEET = "marksheet"
    TRANSCRIPT = "transcript"
    CERTIFICATE_COURSE = "certificate_course"
    LICENSE = "license"
    PROFESSIONAL_CERTIFICATION = "professional_certification"


class CertificateStatus(str, enum.Enum):
    """Certificate verification status"""
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    SUSPICIOUS = "suspicious"
    UNDER_REVIEW = "under_review"


class VerificationMethod(str, enum.Enum):
    """Method used for verification"""
    MANUAL = "manual"
    OCR_ONLY = "ocr_only"
    AI_FRAUD_DETECTION = "ai_fraud_detection"
    BLOCKCHAIN_VERIFICATION = "blockchain_verification"
    CROSS_REFERENCE = "cross_reference"


class Certificate(Base):
    """Certificate model for storing and tracking certificate data"""
    
    __tablename__ = "certificates"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Certificate identification
    certificate_number = Column(String(255), unique=True, nullable=False, index=True)
    verification_hash = Column(String(255), unique=True, nullable=True, index=True)
    blockchain_hash = Column(String(255), unique=True, nullable=True)
    
    # Basic certificate information
    student_name = Column(String(255), nullable=False, index=True)
    course_name = Column(String(255), nullable=False)
    certificate_type = Column(Enum(CertificateType), nullable=False)
    
    # Institution information
    issuing_institution_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    
    # Date information
    issue_date = Column(Date, nullable=False)
    valid_from = Column(Date, nullable=True)
    valid_until = Column(Date, nullable=True)
    
    # Academic details
    grade_obtained = Column(String(100), nullable=True)
    percentage_marks = Column(Numeric(5, 2), nullable=True)
    cgpa = Column(Numeric(3, 2), nullable=True)
    division_class = Column(String(100), nullable=True)
    
    # File information
    original_file_url = Column(Text, nullable=True)
    original_file_hash = Column(String(255), nullable=True)
    file_size_bytes = Column(String(20), nullable=True)
    file_type = Column(String(50), nullable=True)
    
    # OCR extracted data
    extracted_data = Column(JSON, default=dict, nullable=False)
    ocr_confidence = Column(Numeric(3, 2), nullable=True)
    ocr_language = Column(String(10), nullable=True)
    
    # Verification details
    status = Column(Enum(CertificateStatus), default=CertificateStatus.PENDING, nullable=False, index=True)
    confidence_score = Column(Numeric(3, 2), nullable=True)
    verification_method = Column(Enum(VerificationMethod), nullable=True)
    
    # Fraud indicators
    fraud_indicators = Column(JSON, default=list, nullable=False)
    fraud_score = Column(Numeric(3, 2), nullable=True)
    
    # Verification metadata
    verification_count = Column(String(10), default="0", nullable=False)
    last_verified_at = Column(DateTime(timezone=True), nullable=True)
    
    # AI processing metadata
    ai_model_version = Column(String(50), nullable=True)
    processing_time_ms = Column(String(10), nullable=True)
    
    # Blockchain integration
    blockchain_transaction_id = Column(String(255), nullable=True)
    blockchain_anchored_at = Column(DateTime(timezone=True), nullable=True)
    
    # Status flags
    is_active = Column(Boolean, default=True, nullable=False)
    is_public = Column(Boolean, default=False, nullable=False)
    is_featured = Column(Boolean, default=False, nullable=False)
    
    # Audit trail
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    verified_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Additional metadata
    extra_data = Column(JSON, default=dict, nullable=False)
    notes = Column(Text, nullable=True)
    tags = Column(JSON, default=list, nullable=False)
    
    # Relationships
    issuing_institution = relationship("Organization", back_populates="certificates")
    verified_by = relationship("User", foreign_keys=[verified_by_id])
    verification_requests = relationship("VerificationRequest", back_populates="certificate")
    fraud_detections = relationship("FraudDetection", back_populates="certificate")
    duplicate_certificates = relationship("DuplicateCertificate", 
                                        foreign_keys="DuplicateCertificate.original_certificate_id",
                                        back_populates="original_certificate")
    
    def __repr__(self):
        return f"<Certificate(id={self.id}, number={self.certificate_number}, status={self.status})>"
    
    @property
    def is_verified(self) -> bool:
        """Check if certificate is verified"""
        return self.status == CertificateStatus.VERIFIED
    
    @property
    def is_suspicious(self) -> bool:
        """Check if certificate is flagged as suspicious"""
        return self.status == CertificateStatus.SUSPICIOUS
    
    @property
    def has_fraud_indicators(self) -> bool:
        """Check if certificate has fraud indicators"""
        return bool(self.fraud_indicators)
    
    @property
    def verification_confidence_level(self) -> str:
        """Get human-readable confidence level"""
        if not self.confidence_score:
            return "Unknown"
        
        score = float(self.confidence_score)
        if score >= 0.9:
            return "Very High"
        elif score >= 0.8:
            return "High"
        elif score >= 0.7:
            return "Medium"
        elif score >= 0.5:
            return "Low"
        else:
            return "Very Low"
    
    @property
    def age_in_days(self) -> int:
        """Get certificate age in days since issue"""
        if not self.issue_date:
            return 0
        
        from datetime import date
        return (date.today() - self.issue_date).days
    
    @property
    def is_blockchain_anchored(self) -> bool:
        """Check if certificate is anchored on blockchain"""
        return bool(self.blockchain_hash and self.blockchain_transaction_id)
    
    def get_extracted_field(self, field_name: str, default=None):
        """Get specific field from OCR extracted data"""
        return self.extracted_data.get(field_name, default)
    
    def add_fraud_indicator(self, indicator: str, confidence: float = None):
        """Add fraud indicator to certificate"""
        if not self.fraud_indicators:
            self.fraud_indicators = []
        
        fraud_info = {"indicator": indicator, "timestamp": func.now()}
        if confidence:
            fraud_info["confidence"] = confidence
            
        self.fraud_indicators.append(fraud_info)
    
    def calculate_fraud_risk_score(self) -> float:
        """Calculate overall fraud risk score"""
        if not self.fraud_indicators:
            return 0.0
        
        # Simple scoring based on number and type of indicators
        base_score = len(self.fraud_indicators) * 0.2
        
        # Adjust based on specific indicators
        high_risk_indicators = ["tampered_text", "fake_seal", "duplicate_serial"]
        high_risk_count = sum(1 for indicator in self.fraud_indicators 
                             if indicator.get("indicator") in high_risk_indicators)
        
        return min(base_score + (high_risk_count * 0.3), 1.0)
    
    def increment_verification_count(self):
        """Increment verification count"""
        try:
            count = int(self.verification_count)
            self.verification_count = str(count + 1)
        except (ValueError, TypeError):
            self.verification_count = "1"
        
        self.last_verified_at = func.now()
    
    def generate_verification_hash(self) -> str:
        """Generate unique verification hash"""
        import hashlib
        
        data = f"{self.certificate_number}-{self.student_name}-{self.issue_date}-{self.issuing_institution_id}"
        return hashlib.sha256(data.encode()).hexdigest()
    
    def to_dict(self, include_sensitive: bool = False, include_extracted_data: bool = False) -> dict:
        """Convert certificate to dictionary"""
        data = {
            "id": str(self.id),
            "certificate_number": self.certificate_number,
            "student_name": self.student_name,
            "course_name": self.course_name,
            "certificate_type": self.certificate_type.value,
            "issuing_institution_id": str(self.issuing_institution_id),
            "issue_date": self.issue_date.isoformat() if self.issue_date else None,
            "status": self.status.value,
            "confidence_score": float(self.confidence_score) if self.confidence_score else None,
            "confidence_level": self.verification_confidence_level,
            "is_verified": self.is_verified,
            "is_suspicious": self.is_suspicious,
            "has_fraud_indicators": self.has_fraud_indicators,
            "verification_count": self.verification_count,
            "last_verified_at": self.last_verified_at.isoformat() if self.last_verified_at else None,
            "age_in_days": self.age_in_days,
            "is_blockchain_anchored": self.is_blockchain_anchored,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        
        if include_sensitive:
            data.update({
                "verification_hash": self.verification_hash,
                "fraud_indicators": self.fraud_indicators,
                "fraud_score": float(self.fraud_score) if self.fraud_score else None,
                "verification_method": self.verification_method.value if self.verification_method else None,
                "ai_model_version": self.ai_model_version,
                "processing_time_ms": self.processing_time_ms,
                "blockchain_hash": self.blockchain_hash,
                "extra_data": self.extra_data,
                "notes": self.notes,
            })
        
        if include_extracted_data:
            data["extracted_data"] = self.extracted_data
            data["ocr_confidence"] = float(self.ocr_confidence) if self.ocr_confidence else None
            data["ocr_language"] = self.ocr_language
        
        return data
    
    def to_public_dict(self) -> dict:
        """Convert certificate to public-safe dictionary"""
        return {
            "certificate_number": self.certificate_number,
            "student_name": self.student_name,
            "course_name": self.course_name,
            "certificate_type": self.certificate_type.value,
            "issue_date": self.issue_date.isoformat() if self.issue_date else None,
            "status": self.status.value,
            "confidence_level": self.verification_confidence_level,
            "is_verified": self.is_verified,
            "issuing_institution": self.issuing_institution.name if self.issuing_institution else None,
            "verification_date": self.last_verified_at.isoformat() if self.last_verified_at else None,
        }


class CertificateVersion(Base):
    """Certificate version history for tracking changes"""
    
    __tablename__ = "certificate_versions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    certificate_id = Column(UUID(as_uuid=True), ForeignKey("certificates.id"), nullable=False, index=True)
    
    # Version information
    version_number = Column(String(10), nullable=False)
    change_type = Column(String(50), nullable=False)  # "created", "updated", "status_changed"
    
    # Previous values
    previous_data = Column(JSON, default=dict, nullable=False)
    new_data = Column(JSON, default=dict, nullable=False)
    
    # Change metadata
    changed_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    change_reason = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    certificate = relationship("Certificate")
    changed_by = relationship("User")
    
    def __repr__(self):
        return f"<CertificateVersion(certificate_id={self.certificate_id}, version={self.version_number})>"


class CertificateTag(Base):
    """Tags for categorizing certificates"""
    
    __tablename__ = "certificate_tags"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    color = Column(String(7), nullable=True)  # Hex color code
    is_system_tag = Column(Boolean, default=False, nullable=False)
    
    # Audit
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    def __repr__(self):
        return f"<CertificateTag(name={self.name})>"
