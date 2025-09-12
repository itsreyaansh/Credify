"""
Fraud detection models for tracking fraud indicators and patterns
"""

from sqlalchemy import Column, String, Enum, UUID, DateTime, JSON, Text, Boolean, Numeric, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
import uuid

from app.database import Base


class FraudType(str, enum.Enum):
    """Types of fraud detected"""
    TAMPERING = "tampering"
    DEEPFAKE_PHOTO = "deepfake_photo"
    SIGNATURE_FORGE = "signature_forge"
    DUPLICATE = "duplicate"
    INVALID_SERIAL = "invalid_serial"
    FAKE_INSTITUTION = "fake_institution"
    DATE_MANIPULATION = "date_manipulation"
    GRADE_ALTERATION = "grade_alteration"
    SEAL_FORGERY = "seal_forgery"
    FORMAT_INCONSISTENCY = "format_inconsistency"


class FraudSeverity(str, enum.Enum):
    """Severity levels for fraud detection"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReviewStatus(str, enum.Enum):
    """Review status for fraud detections"""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FALSE_POSITIVE = "false_positive"
    UNDER_INVESTIGATION = "under_investigation"
    RESOLVED = "resolved"


class FraudDetection(Base):
    """Fraud detection records and analysis"""
    
    __tablename__ = "fraud_detections"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Certificate reference
    certificate_id = Column(UUID(as_uuid=True), ForeignKey("certificates.id"), nullable=False, index=True)
    
    # Fraud classification
    detection_type = Column(Enum(FraudType), nullable=False, index=True)
    severity = Column(Enum(FraudSeverity), default=FraudSeverity.MEDIUM, nullable=False)
    confidence_level = Column(Numeric(3, 2), nullable=False)
    
    # Evidence and analysis
    evidence = Column(JSON, default=dict, nullable=False)
    visual_anomalies = Column(JSON, default=list, nullable=False)
    data_inconsistencies = Column(JSON, default=list, nullable=False)
    pattern_matches = Column(JSON, default=list, nullable=False)
    
    # AI model information
    ai_model_version = Column(String(50), nullable=True)
    detection_algorithm = Column(String(100), nullable=True)
    processing_metadata = Column(JSON, default=dict, nullable=False)
    
    # Review and validation
    review_status = Column(Enum(ReviewStatus), default=ReviewStatus.PENDING, nullable=False, index=True)
    reviewed_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    review_notes = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Cross-reference data
    similar_cases = Column(JSON, default=list, nullable=False)
    related_certificates = Column(JSON, default=list, nullable=False)
    
    # Geographic and institutional context
    institution_state = Column(String(2), nullable=True)
    detection_location = Column(String(100), nullable=True)
    
    # Status and flags
    is_active = Column(Boolean, default=True, nullable=False)
    is_flagged_for_review = Column(Boolean, default=True, nullable=False)
    requires_manual_verification = Column(Boolean, default=False, nullable=False)
    
    # Audit trail
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Additional metadata
    extra_data = Column(JSON, default=dict, nullable=False)
    tags = Column(JSON, default=list, nullable=False)
    
    # Relationships
    certificate = relationship("Certificate", back_populates="fraud_detections")
    reviewed_by = relationship("User", back_populates="fraud_reviews")
    
    def __repr__(self):
        return f"<FraudDetection(id={self.id}, type={self.detection_type}, confidence={self.confidence_level})>"
    
    @property
    def is_confirmed(self) -> bool:
        """Check if fraud detection is confirmed"""
        return self.review_status == ReviewStatus.CONFIRMED
    
    @property
    def is_false_positive(self) -> bool:
        """Check if fraud detection is a false positive"""
        return self.review_status == ReviewStatus.FALSE_POSITIVE
    
    @property
    def risk_score(self) -> float:
        """Calculate overall risk score"""
        base_score = float(self.confidence_level)
        
        # Adjust based on severity
        severity_multipliers = {
            FraudSeverity.LOW: 0.8,
            FraudSeverity.MEDIUM: 1.0,
            FraudSeverity.HIGH: 1.2,
            FraudSeverity.CRITICAL: 1.5
        }
        
        return min(base_score * severity_multipliers.get(self.severity, 1.0), 1.0)
    
    @property
    def requires_immediate_attention(self) -> bool:
        """Check if fraud detection requires immediate attention"""
        return (self.severity in [FraudSeverity.HIGH, FraudSeverity.CRITICAL] and 
                self.confidence_level >= 0.8 and 
                self.review_status == ReviewStatus.PENDING)
    
    def add_evidence(self, evidence_type: str, evidence_data: dict):
        """Add evidence to fraud detection"""
        if not self.evidence:
            self.evidence = {}
        
        if evidence_type not in self.evidence:
            self.evidence[evidence_type] = []
        
        self.evidence[evidence_type].append({
            **evidence_data,
            "timestamp": func.now().isoformat(),
            "confidence": evidence_data.get("confidence", 0.0)
        })
    
    def add_similar_case(self, case_id: str, similarity_score: float, case_type: str):
        """Add similar fraud case reference"""
        if not self.similar_cases:
            self.similar_cases = []
        
        self.similar_cases.append({
            "case_id": case_id,
            "similarity_score": similarity_score,
            "case_type": case_type,
            "linked_at": func.now().isoformat()
        })
    
    def update_review_status(self, status: ReviewStatus, reviewer_id: str, notes: str = None):
        """Update review status with reviewer information"""
        self.review_status = status
        self.reviewed_by_id = reviewer_id
        self.review_notes = notes
        self.reviewed_at = func.now()
        
        # Update flags based on status
        if status == ReviewStatus.FALSE_POSITIVE:
            self.is_flagged_for_review = False
            self.requires_manual_verification = False
        elif status == ReviewStatus.CONFIRMED:
            self.requires_manual_verification = True
    
    def to_dict(self, include_evidence: bool = False, include_metadata: bool = False) -> dict:
        """Convert fraud detection to dictionary"""
        data = {
            "id": str(self.id),
            "certificate_id": str(self.certificate_id),
            "detection_type": self.detection_type.value,
            "severity": self.severity.value,
            "confidence_level": float(self.confidence_level),
            "risk_score": self.risk_score,
            "review_status": self.review_status.value,
            "is_confirmed": self.is_confirmed,
            "is_false_positive": self.is_false_positive,
            "requires_immediate_attention": self.requires_immediate_attention,
            "ai_model_version": self.ai_model_version,
            "reviewed_by_id": str(self.reviewed_by_id) if self.reviewed_by_id else None,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        
        if include_evidence:
            data.update({
                "evidence": self.evidence,
                "visual_anomalies": self.visual_anomalies,
                "data_inconsistencies": self.data_inconsistencies,
                "pattern_matches": self.pattern_matches,
                "similar_cases": self.similar_cases,
                "related_certificates": self.related_certificates,
            })
        
        if include_metadata:
            data.update({
                "processing_metadata": self.processing_metadata,
                "extra_data": self.extra_data,
                "tags": self.tags,
                "review_notes": self.review_notes,
            })
        
        return data


class DuplicateCertificate(Base):
    """Cross-state duplicate certificate detection"""
    
    __tablename__ = "duplicate_certificates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Certificate references
    original_certificate_id = Column(UUID(as_uuid=True), ForeignKey("certificates.id"), nullable=False, index=True)
    duplicate_certificate_id = Column(UUID(as_uuid=True), ForeignKey("certificates.id"), nullable=False, index=True)
    
    # Similarity analysis
    similarity_score = Column(Numeric(3, 2), nullable=False)
    detection_method = Column(String(100), nullable=False)
    
    # Geographic context
    states_involved = Column(JSON, default=list, nullable=False)
    institutions_involved = Column(JSON, default=list, nullable=False)
    
    # Duplicate analysis
    duplicate_type = Column(String(50), nullable=False)  # "exact_match", "modified_details", "cross_state"
    differences_found = Column(JSON, default=list, nullable=False)
    
    # Status tracking
    status = Column(String(50), default="flagged", nullable=False)
    investigation_priority = Column(String(20), default="medium", nullable=False)
    
    # Review information
    reviewed_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    review_notes = Column(Text, nullable=True)
    resolution_action = Column(String(100), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    original_certificate = relationship("Certificate", foreign_keys=[original_certificate_id])
    duplicate_certificate = relationship("Certificate", foreign_keys=[duplicate_certificate_id])
    reviewed_by = relationship("User")
    
    def __repr__(self):
        return f"<DuplicateCertificate(original={self.original_certificate_id}, duplicate={self.duplicate_certificate_id})>"
    
    @property
    def is_cross_state_duplicate(self) -> bool:
        """Check if duplicate involves multiple states"""
        return len(self.states_involved) > 1
    
    @property
    def confidence_level(self) -> str:
        """Get confidence level based on similarity score"""
        score = float(self.similarity_score)
        if score >= 0.95:
            return "Very High"
        elif score >= 0.85:
            return "High"
        elif score >= 0.75:
            return "Medium"
        else:
            return "Low"


class FraudPattern(Base):
    """Fraud patterns and trends analysis"""
    
    __tablename__ = "fraud_patterns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Pattern identification
    pattern_name = Column(String(255), nullable=False, index=True)
    pattern_type = Column(Enum(FraudType), nullable=False)
    description = Column(Text, nullable=True)
    
    # Pattern characteristics
    indicators = Column(JSON, default=list, nullable=False)
    common_elements = Column(JSON, default=dict, nullable=False)
    geographic_distribution = Column(JSON, default=dict, nullable=False)
    
    # Statistics
    occurrence_count = Column(String(10), default="0", nullable=False)
    detection_accuracy = Column(Numeric(3, 2), nullable=True)
    false_positive_rate = Column(Numeric(3, 2), nullable=True)
    
    # Temporal analysis
    first_detected = Column(DateTime(timezone=True), nullable=True)
    last_detected = Column(DateTime(timezone=True), nullable=True)
    trend_direction = Column(String(20), nullable=True)  # "increasing", "decreasing", "stable"
    
    # Status
    is_active_pattern = Column(Boolean, default=True, nullable=False)
    severity_level = Column(Enum(FraudSeverity), nullable=False)
    
    # Audit
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    def __repr__(self):
        return f"<FraudPattern(name={self.pattern_name}, type={self.pattern_type})>"


class FraudAlert(Base):
    """Real-time fraud alerts for immediate action"""
    
    __tablename__ = "fraud_alerts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Alert details
    fraud_detection_id = Column(UUID(as_uuid=True), ForeignKey("fraud_detections.id"), nullable=False, index=True)
    alert_level = Column(Enum(FraudSeverity), nullable=False)
    alert_message = Column(Text, nullable=False)
    
    # Recipients and routing
    recipient_roles = Column(JSON, default=list, nullable=False)
    recipient_states = Column(JSON, default=list, nullable=False)
    notification_channels = Column(JSON, default=list, nullable=False)
    
    # Status tracking
    is_sent = Column(Boolean, default=False, nullable=False)
    is_acknowledged = Column(Boolean, default=False, nullable=False)
    acknowledged_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    fraud_detection = relationship("FraudDetection")
    acknowledged_by = relationship("User")
    
    def __repr__(self):
        return f"<FraudAlert(id={self.id}, level={self.alert_level}, sent={self.is_sent})>"


class FraudStatistics(Base):
    """Aggregated fraud statistics for analytics"""
    
    __tablename__ = "fraud_statistics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Time period
    date = Column(DateTime(timezone=True), nullable=False, index=True)
    period_type = Column(String(20), nullable=False)  # "daily", "weekly", "monthly"
    
    # Geographic scope
    state_code = Column(String(2), nullable=True, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True)
    
    # Statistics
    total_detections = Column(String(10), default="0", nullable=False)
    confirmed_frauds = Column(String(10), default="0", nullable=False)
    false_positives = Column(String(10), default="0", nullable=False)
    pending_reviews = Column(String(10), default="0", nullable=False)
    
    # Breakdown by type
    fraud_type_breakdown = Column(JSON, default=dict, nullable=False)
    severity_breakdown = Column(JSON, default=dict, nullable=False)
    
    # Performance metrics
    average_detection_time = Column(String(10), nullable=True)
    average_review_time = Column(String(10), nullable=True)
    accuracy_rate = Column(Numeric(3, 2), nullable=True)
    
    # Trends
    trend_data = Column(JSON, default=dict, nullable=False)
    comparison_previous_period = Column(JSON, default=dict, nullable=False)
    
    # Audit
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<FraudStatistics(date={self.date}, state={self.state_code})>"
