"""
Models package initialization
Imports all database models for the Credify platform
"""

# Import all model classes to ensure they are registered with SQLAlchemy
from .user import User, UserRole, UserStatus, UserSession, UserActivity
from .organization import (
    Organization, 
    OrganizationType, 
    RecognitionStatus, 
    OrganizationApproval, 
    OrganizationAffiliation
)
from .certificate import (
    Certificate,
    CertificateType,
    CertificateStatus,
    VerificationMethod,
    CertificateVersion,
    CertificateTag
)
from .fraud import (
    FraudDetection,
    FraudType,
    FraudSeverity,
    ReviewStatus,
    DuplicateCertificate,
    FraudPattern,
    FraudAlert,
    FraudStatistics
)
from .verification import (
    VerificationRequest,
    VerificationStatus,
    RequestType,
    RequestPriority,
    BatchVerificationRequest,
    VerificationAnalytics,
    VerificationQueue
)

# Export all models
__all__ = [
    # User models
    "User",
    "UserRole", 
    "UserStatus",
    "UserSession",
    "UserActivity",
    
    # Organization models
    "Organization",
    "OrganizationType",
    "RecognitionStatus", 
    "OrganizationApproval",
    "OrganizationAffiliation",
    
    # Certificate models
    "Certificate",
    "CertificateType",
    "CertificateStatus",
    "VerificationMethod",
    "CertificateVersion",
    "CertificateTag",
    
    # Fraud detection models
    "FraudDetection",
    "FraudType",
    "FraudSeverity",
    "ReviewStatus",
    "DuplicateCertificate",
    "FraudPattern",
    "FraudAlert",
    "FraudStatistics",
    
    # Verification models
    "VerificationRequest",
    "VerificationStatus",
    "RequestType", 
    "RequestPriority",
    "BatchVerificationRequest",
    "VerificationAnalytics",
    "VerificationQueue",
]
