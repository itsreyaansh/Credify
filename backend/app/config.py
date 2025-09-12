"""
Application configuration settings
"""

from functools import lru_cache
from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Application Settings
    APP_NAME: str = "Credify National Certificate Verification Platform"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "production"
    
    # Database Settings
    DATABASE_URL: str = "postgresql://credify_user:credify_password@localhost:5432/credify_db"
    
    # JWT Settings
    JWT_SECRET_KEY: str = "your-super-secret-jwt-key-change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_EXPIRE_DAYS: int = 30
    
    # CORS Settings
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8000,http://127.0.0.1:3000,http://127.0.0.1:8000"
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Convert CORS_ORIGINS string to list"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
    
    # Redis Settings (Optional)
    REDIS_URL: Optional[str] = None
    
    # Blockchain Settings
    BLOCKCHAIN_NETWORK: str = "polygon-mumbai"
    BLOCKCHAIN_PRIVATE_KEY: Optional[str] = None
    IPFS_API_KEY: Optional[str] = None
    
    # External API Keys
    HUGGING_FACE_API_KEY: Optional[str] = None
    GOOGLE_CLOUD_API_KEY: Optional[str] = None
    
    # External Integrations
    UGC_API_ENDPOINT: str = "https://mock-ugc-api.example.com"
    AICTE_API_ENDPOINT: str = "https://mock-aicte-api.example.com"
    
    # File Upload Settings
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_FILE_TYPES: str = "image/jpeg,image/png,image/webp,application/pdf"
    UPLOAD_DIR: str = "uploads"
    
    @property
    def allowed_file_types_list(self) -> List[str]:
        """Convert ALLOWED_FILE_TYPES string to list"""
        return [ft.strip() for ft in self.ALLOWED_FILE_TYPES.split(",")]
    
    # AI/ML Settings
    OCR_CONFIDENCE_THRESHOLD: float = 0.8
    FRAUD_DETECTION_THRESHOLD: float = 0.7
    SUPPORTED_LANGUAGES: str = "hi,en,bn,ta,te"  # Hindi, English, Bengali, Tamil, Telugu
    
    @property
    def supported_languages_list(self) -> List[str]:
        """Convert SUPPORTED_LANGUAGES string to list"""
        return [lang.strip() for lang in self.SUPPORTED_LANGUAGES.split(",")]
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 100
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # Demo Mode Settings
    DEMO_MODE: bool = True
    SIH_DEMO_MODE: bool = True
    DEMO_DATA_PATH: str = "demo_data"
    
    # Domain Settings
    DOMAIN: str = "credify.reyaansh.tech"
    API_DOMAIN: str = "api.credify.reyaansh.tech"
    ADMIN_DOMAIN: str = "admin.credify.reyaansh.tech"
    
    # Email Settings (for notifications)
    SMTP_SERVER: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    
    # Pagination Settings
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    # Cache Settings
    CACHE_TTL_SECONDS: int = 3600  # 1 hour
    
    # Security Settings
    PASSWORD_MIN_LENGTH: int = 8
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 30
    
    # Background Task Settings
    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None
    
    # Monitoring Settings
    SENTRY_DSN: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings"""
    return Settings()


# Database configuration for different environments
DATABASE_CONFIG = {
    "development": {
        "echo": True,
        "pool_size": 5,
        "max_overflow": 10,
    },
    "testing": {
        "echo": False,
        "pool_size": 1,
        "max_overflow": 0,
    },
    "production": {
        "echo": False,
        "pool_size": 20,
        "max_overflow": 30,
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }
}


# AI Model configurations
AI_MODEL_CONFIG = {
    "ocr": {
        "tesseract_config": "--oem 3 --psm 6",
        "languages": ["hi", "en", "bn", "ta", "te"],
        "confidence_threshold": 0.8,
    },
    "fraud_detection": {
        "model_path": "ai-models/fraud-detection/",
        "confidence_threshold": 0.7,
        "batch_size": 32,
    },
    "duplicate_detection": {
        "similarity_threshold": 0.9,
        "hash_algorithm": "dhash",
    }
}


# State codes for Indian states and UTs
INDIAN_STATES = {
    "AN": "Andaman and Nicobar Islands",
    "AP": "Andhra Pradesh",
    "AR": "Arunachal Pradesh",
    "AS": "Assam",
    "BR": "Bihar",
    "CH": "Chandigarh",
    "CT": "Chhattisgarh",
    "DN": "Dadra and Nagar Haveli",
    "DD": "Daman and Diu",
    "DL": "Delhi",
    "GA": "Goa",
    "GJ": "Gujarat",
    "HR": "Haryana",
    "HP": "Himachal Pradesh",
    "JK": "Jammu and Kashmir",
    "JH": "Jharkhand",
    "KA": "Karnataka",
    "KL": "Kerala",
    "LA": "Ladakh",
    "LD": "Lakshadweep",
    "MP": "Madhya Pradesh",
    "MH": "Maharashtra",
    "MN": "Manipur",
    "ML": "Meghalaya",
    "MZ": "Mizoram",
    "NL": "Nagaland",
    "OR": "Odisha",
    "PY": "Puducherry",
    "PB": "Punjab",
    "RJ": "Rajasthan",
    "SK": "Sikkim",
    "TN": "Tamil Nadu",
    "TG": "Telangana",
    "TR": "Tripura",
    "UP": "Uttar Pradesh",
    "UT": "Uttarakhand",
    "WB": "West Bengal"
}


# User roles and permissions
USER_ROLES = {
    "central_admin": {
        "permissions": [
            "manage_all_states",
            "approve_institutions",
            "view_national_analytics",
            "manage_system_settings",
            "export_data"
        ]
    },
    "state_admin": {
        "permissions": [
            "manage_state_institutions",
            "view_state_analytics",
            "approve_state_certificates",
            "manage_state_users"
        ]
    },
    "issuer_admin": {
        "permissions": [
            "issue_certificates",
            "view_institution_analytics",
            "manage_institution_users",
            "verify_own_certificates"
        ]
    },
    "public_user": {
        "permissions": [
            "verify_certificates",
            "view_verification_history"
        ]
    }
}


# Certificate types and categories
CERTIFICATE_TYPES = {
    "academic": [
        "degree",
        "diploma",
        "certificate_course",
        "marksheet",
        "transcript"
    ],
    "professional": [
        "license",
        "certification",
        "membership",
        "registration"
    ],
    "government": [
        "identity",
        "residence",
        "income",
        "caste"
    ]
}


# Fraud detection patterns
FRAUD_PATTERNS = {
    "visual": [
        "altered_text",
        "fake_seal",
        "wrong_format",
        "poor_quality",
        "inconsistent_fonts"
    ],
    "data": [
        "invalid_dates",
        "impossible_grades",
        "non_existent_institution",
        "duplicate_serial_number"
    ],
    "temporal": [
        "anachronistic_elements",
        "future_dates",
        "invalid_academic_year"
    ]
}
