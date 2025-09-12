"""
Verification request models for tracking certificate verification requests
"""

from sqlalchemy import Column, String, Enum, UUID, DateTime, JSON, Text, Boolean, Numeric, ForeignKey, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
import uuid

from app.database import Base


class VerificationStatus(str, enum.Enum):
    """Status of verification requests"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RequestType(str, enum.Enum):
    """Type of verification request"""
    UPLOAD = "upload"
    LOOKUP = "lookup"
    BATCH = "batch"
    API = "api"
    MANUAL = "manual"


class RequestPriority(str, enum.Enum):
    """Priority level for verification requests"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class VerificationRequest(Base):
    """Verification request tracking model"""
    
    __tablename__ = "verification_requests"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Request identification
    request_id = Column(String(255), unique=True, nullable=False, index=True)
    
    # Request details
    requester_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    certificate_id = Column(UUID(as_uuid=True), ForeignKey("certificates.id"), nullable=True, index=True)
    
    # Request type and priority
    request_type = Column(Enum(RequestType), nullable=False)
    priority = Column(Enum(RequestPriority), default=RequestPriority.NORMAL, nullable=False)
    
    # Status tracking
    status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING, nullable=False, index=True)
    
    # Request data
    input_data = Column(JSON, default=dict, nullable=False)
    file_urls = Column(JSON, default=list, nullable=False)
    
    # Processing details
    processing_started_at = Column(DateTime(timezone=True), nullable=True)
    processing_completed_at = Column(DateTime(timezone=True), nullable=True)
    processing_time_ms = Column(Integer, nullable=True)
    
    # Results
    result_data = Column(JSON, default=dict, nullable=False)
    confidence_score = Column(Numeric(3, 2), nullable=True)
    fraud_indicators = Column(JSON, default=list, nullable=False)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    
    # Request metadata
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    referrer = Column(String(255), nullable=True)
    session_id = Column(String(255), nullable=True)
    
    # Geographic context
    requester_location = Column(JSON, default=dict, nullable=False)
    institution_context = Column(JSON, default=dict, nullable=False)
    
    # API integration
    api_key_used = Column(String(255), nullable=True)
    api_version = Column(String(20), nullable=True)
    webhook_url = Column(String(255), nullable=True)
    webhook_sent = Column(Boolean, default=False, nullable=False)
    
    # Audit trail
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Additional metadata
    request_metadata = Column(JSON, default=dict, nullable=False)
    extra_data = Column(JSON, default=dict, nullable=False)
    tags = Column(JSON, default=list, nullable=False)
    
    # Relationships
    requester = relationship("User", back_populates="verification_requests")
    certificate = relationship("Certificate", back_populates="verification_requests")
    
    def __repr__(self):
        return f"<VerificationRequest(id={self.id}, request_id={self.request_id}, status={self.status})>"
    
    @property
    def is_completed(self) -> bool:
        """Check if verification request is completed"""
        return self.status == VerificationStatus.COMPLETED
    
    @property
    def is_failed(self) -> bool:
        """Check if verification request failed"""
        return self.status == VerificationStatus.FAILED
    
    @property
    def is_pending(self) -> bool:
        """Check if verification request is pending"""
        return self.status == VerificationStatus.PENDING
    
    @property
    def can_retry(self) -> bool:
        """Check if verification request can be retried"""
        return self.retry_count < self.max_retries and self.status == VerificationStatus.FAILED
    
    @property
    def processing_duration(self) -> int:
        """Get processing duration in milliseconds"""
        if self.processing_time_ms:
            return self.processing_time_ms
        
        if self.processing_started_at and self.processing_completed_at:
            delta = self.processing_completed_at - self.processing_started_at
            return int(delta.total_seconds() * 1000)
        
        return 0
    
    @property
    def has_high_confidence(self) -> bool:
        """Check if verification has high confidence score"""
        return self.confidence_score and self.confidence_score >= 0.8
    
    @property
    def has_fraud_indicators(self) -> bool:
        """Check if verification detected fraud indicators"""
        return bool(self.fraud_indicators)
    
    def generate_request_id(self) -> str:
        """Generate unique request ID"""
        from datetime import datetime
        import random
        import string
        
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return f"VR-{timestamp}-{random_suffix}"
    
    def start_processing(self):
        """Mark request as started processing"""
        self.status = VerificationStatus.IN_PROGRESS
        self.processing_started_at = func.now()
    
    def complete_processing(self, result_data: dict, confidence_score: float = None):
        """Mark request as completed with results"""
        self.status = VerificationStatus.COMPLETED
        self.processing_completed_at = func.now()
        self.result_data = result_data
        if confidence_score:
            self.confidence_score = confidence_score
        
        # Calculate processing time
        if self.processing_started_at and self.processing_completed_at:
            delta = self.processing_completed_at - self.processing_started_at
            self.processing_time_ms = int(delta.total_seconds() * 1000)
    
    def fail_processing(self, error_message: str, can_retry: bool = True):
        """Mark request as failed with error message"""
        self.status = VerificationStatus.FAILED
        self.error_message = error_message
        
        if can_retry and self.can_retry:
            self.retry_count += 1
        
        self.processing_completed_at = func.now()
    
    def add_fraud_indicator(self, indicator: str, confidence: float = None, details: dict = None):
        """Add fraud indicator to request"""
        if not self.fraud_indicators:
            self.fraud_indicators = []
        
        fraud_info = {
            "indicator": indicator,
            "timestamp": func.now().isoformat()
        }
        
        if confidence:
            fraud_info["confidence"] = confidence
        if details:
            fraud_info["details"] = details
        
        self.fraud_indicators.append(fraud_info)
    
    def to_dict(self, include_sensitive: bool = False, include_results: bool = True) -> dict:
        """Convert verification request to dictionary"""
        data = {
            "id": str(self.id),
            "request_id": self.request_id,
            "request_type": self.request_type.value,
            "priority": self.priority.value,
            "status": self.status.value,
            "is_completed": self.is_completed,
            "is_failed": self.is_failed,
            "is_pending": self.is_pending,
            "can_retry": self.can_retry,
            "processing_duration": self.processing_duration,
            "has_high_confidence": self.has_high_confidence,
            "has_fraud_indicators": self.has_fraud_indicators,
            "retry_count": self.retry_count,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        
        if include_results and self.is_completed:
            data.update({
                "result_data": self.result_data,
                "confidence_score": float(self.confidence_score) if self.confidence_score else None,
                "fraud_indicators": self.fraud_indicators,
                "processing_started_at": self.processing_started_at.isoformat() if self.processing_started_at else None,
                "processing_completed_at": self.processing_completed_at.isoformat() if self.processing_completed_at else None,
            })
        
        if include_sensitive:
            data.update({
                "requester_id": str(self.requester_id) if self.requester_id else None,
                "certificate_id": str(self.certificate_id) if self.certificate_id else None,
                "input_data": self.input_data,
                "ip_address": self.ip_address,
                "user_agent": self.user_agent,
                "error_message": self.error_message,
                "extra_data": self.extra_data,
            })
        
        return data


class BatchVerificationRequest(Base):
    """Batch verification request for processing multiple certificates"""
    
    __tablename__ = "batch_verification_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Batch identification
    batch_id = Column(String(255), unique=True, nullable=False, index=True)
    requester_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    # Batch details
    batch_name = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    total_items = Column(Integer, nullable=False)
    
    # Processing status
    status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING, nullable=False, index=True)
    processed_items = Column(Integer, default=0, nullable=False)
    successful_items = Column(Integer, default=0, nullable=False)
    failed_items = Column(Integer, default=0, nullable=False)
    
    # Results summary
    results_summary = Column(JSON, default=dict, nullable=False)
    average_confidence = Column(Numeric(3, 2), nullable=True)
    fraud_detections = Column(Integer, default=0, nullable=False)
    
    # Processing timing
    processing_started_at = Column(DateTime(timezone=True), nullable=True)
    processing_completed_at = Column(DateTime(timezone=True), nullable=True)
    estimated_completion = Column(DateTime(timezone=True), nullable=True)
    
    # Configuration
    processing_options = Column(JSON, default=dict, nullable=False)
    notification_settings = Column(JSON, default=dict, nullable=False)
    
    # File information
    uploaded_file_url = Column(Text, nullable=True)
    results_file_url = Column(Text, nullable=True)
    
    # Audit
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    requester = relationship("User")
    # individual_requests = relationship("VerificationRequest", 
    #                                  primaryjoin="BatchVerificationRequest.batch_id == foreign(VerificationRequest.request_metadata)")
    
    def __repr__(self):
        return f"<BatchVerificationRequest(batch_id={self.batch_id}, total={self.total_items}, status={self.status})>"
    
    @property
    def progress_percentage(self) -> float:
        """Get processing progress percentage"""
        if self.total_items == 0:
            return 0.0
        return (self.processed_items / self.total_items) * 100
    
    @property
    def success_rate(self) -> float:
        """Get success rate percentage"""
        if self.processed_items == 0:
            return 0.0
        return (self.successful_items / self.processed_items) * 100


class VerificationAnalytics(Base):
    """Analytics and statistics for verification requests"""
    
    __tablename__ = "verification_analytics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Time period
    date = Column(DateTime(timezone=True), nullable=False, index=True)
    period_type = Column(String(20), nullable=False)  # "hourly", "daily", "weekly", "monthly"
    
    # Geographic and organizational scope
    state_code = Column(String(2), nullable=True, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True)
    
    # Request statistics
    total_requests = Column(Integer, default=0, nullable=False)
    completed_requests = Column(Integer, default=0, nullable=False)
    failed_requests = Column(Integer, default=0, nullable=False)
    pending_requests = Column(Integer, default=0, nullable=False)
    
    # Performance metrics
    average_processing_time = Column(Integer, nullable=True)  # in milliseconds
    median_processing_time = Column(Integer, nullable=True)
    max_processing_time = Column(Integer, nullable=True)
    min_processing_time = Column(Integer, nullable=True)
    
    # Request type breakdown
    request_type_breakdown = Column(JSON, default=dict, nullable=False)
    priority_breakdown = Column(JSON, default=dict, nullable=False)
    
    # Success and quality metrics
    success_rate = Column(Numeric(5, 2), nullable=True)
    average_confidence_score = Column(Numeric(3, 2), nullable=True)
    high_confidence_rate = Column(Numeric(5, 2), nullable=True)
    
    # Fraud detection metrics
    fraud_detection_rate = Column(Numeric(5, 2), nullable=True)
    false_positive_rate = Column(Numeric(5, 2), nullable=True)
    
    # User and usage patterns
    unique_users = Column(Integer, default=0, nullable=False)
    api_usage = Column(Integer, default=0, nullable=False)
    web_usage = Column(Integer, default=0, nullable=False)
    
    # Geographic distribution
    geographic_distribution = Column(JSON, default=dict, nullable=False)
    peak_usage_hours = Column(JSON, default=list, nullable=False)
    
    # Trends and comparisons
    trend_data = Column(JSON, default=dict, nullable=False)
    comparison_previous_period = Column(JSON, default=dict, nullable=False)
    
    # Audit
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<VerificationAnalytics(date={self.date}, state={self.state_code}, total={self.total_requests})>"


class VerificationQueue(Base):
    """Queue management for verification requests"""
    
    __tablename__ = "verification_queue"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Queue item details
    verification_request_id = Column(UUID(as_uuid=True), ForeignKey("verification_requests.id"), nullable=False, index=True)
    queue_name = Column(String(100), nullable=False, index=True)  # "high_priority", "normal", "batch", "api"
    
    # Queue position and priority
    priority_score = Column(Integer, nullable=False, index=True)
    queue_position = Column(Integer, nullable=True)
    
    # Processing assignment
    assigned_worker = Column(String(100), nullable=True)
    assigned_at = Column(DateTime(timezone=True), nullable=True)
    
    # Queue timing
    queued_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    estimated_processing_time = Column(Integer, nullable=True)  # in seconds
    max_wait_time = Column(Integer, nullable=True)  # in seconds
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_processing = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    verification_request = relationship("VerificationRequest")
    
    def __repr__(self):
        return f"<VerificationQueue(queue={self.queue_name}, priority={self.priority_score})>"
