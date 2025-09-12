"""
Database connection and session management
"""

from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
import logging
from typing import Generator

from app.config import get_settings, DATABASE_CONFIG

logger = logging.getLogger(__name__)
settings = get_settings()

# Database configuration
db_config = DATABASE_CONFIG.get(settings.ENVIRONMENT, DATABASE_CONFIG["production"])

# Create database engine
if settings.DATABASE_URL.startswith("postgresql://"):
    # Production PostgreSQL
    engine = create_engine(
        settings.DATABASE_URL,
        **db_config
    )
elif settings.DATABASE_URL.startswith("sqlite://"):
    # Development SQLite
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=db_config.get("echo", False)
    )
else:
    # Default PostgreSQL
    engine = create_engine(
        settings.DATABASE_URL,
        **db_config
    )

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base model class
Base = declarative_base()

# Metadata for migrations
metadata = MetaData()


def get_db() -> Generator[Session, None, None]:
    """
    Database session dependency for FastAPI
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def create_tables():
    """Create all database tables"""
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database tables created successfully")


def drop_tables():
    """Drop all database tables (use with caution!)"""
    logger.warning("Dropping all database tables...")
    Base.metadata.drop_all(bind=engine)
    logger.warning("🗑️ All database tables dropped")


def test_connection() -> bool:
    """Test database connection"""
    try:
        with engine.connect() as connection:
            connection.execute("SELECT 1")
        logger.info("✅ Database connection successful")
        return True
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        return False


# Database utilities for data seeding
def seed_demo_data():
    """Seed database with demo data for SIH presentation"""
    db = SessionLocal()
    try:
        from app.models import User, Organization
        from app.utils import get_password_hash
        
        logger.info("Seeding demo data...")
        
        # Check if demo data already exists
        if db.query(User).filter(User.email == "admin@credify.gov.in").first():
            logger.info("Demo data already exists, skipping...")
            return
        
        # Create demo organization
        ranchi_university = Organization(
            name="Ranchi University",
            organization_code="RU2023",
            organization_type="university",
            address="Ranchi, Jharkhand, India",
            contact_email="info@ranchiuniversity.ac.in",
            contact_phone="+91-651-2300000",
            website="https://www.ranchiuniversity.ac.in",
            is_verified=True
        )
        db.add(ranchi_university)
        
        # Create demo users
        super_admin = User(
            full_name="Super Administrator",
            email="admin@credify.gov.in",
            hashed_password=get_password_hash("admin123"),
            role="super_admin",
            is_active=True,
            email_verified=True
        )
        db.add(super_admin)
        
        db.commit()
        
        # Get organization ID after commit
        ranchi_id = ranchi_university.id
        
        ranchi_admin = User(
            full_name="Ranchi University Administrator",
            email="admin@ranchiuniversity.ac.in",
            hashed_password=get_password_hash("ranchi123"),
            role="admin",
            organization_id=ranchi_id,
            is_active=True,
            email_verified=True
        )
        db.add(ranchi_admin)
        
        demo_user = User(
            full_name="Demo Student",
            email="demo@student.in",
            hashed_password=get_password_hash("demo123"),
            role="user",
            is_active=True,
            email_verified=True
        )
        db.add(demo_user)
        
        db.commit()
        
        logger.info("✅ Demo data seeded successfully")
        
    except Exception as e:
        logger.error(f"❌ Error seeding demo data: {e}")
        db.rollback()
        raise
    finally:
        db.close()


# Database health check
def check_database_health() -> dict:
    """Check database health and return status"""
    try:
        db = SessionLocal()
        
        # Test basic connectivity
        db.execute("SELECT 1")
        
        # Get basic statistics
        from app.models import User, Organization
        
        user_count = db.query(User).count()
        organization_count = db.query(Organization).count()
        
        db.close()
        
        return {
            "status": "healthy",
            "connection": "active",
            "statistics": {
                "users": user_count,
                "organizations": organization_count
            },
            "version": engine.dialect.server_version_info if hasattr(engine.dialect, 'server_version_info') else None
        }
        
    except Exception as e:
        return {
            "status": "unhealthy",
            "connection": "failed",
            "error": str(e)
        }


# Initialize database on startup
def init_database():
    """Initialize database with tables and demo data"""
    logger.info("Initializing database...")
    
    # Test connection first
    if not test_connection():
        raise Exception("Database connection failed")
    
    # Create tables
    create_tables()
    
    # Seed demo data if in demo mode
    if settings.DEMO_MODE:
        seed_demo_data()
    
    logger.info("✅ Database initialization complete")
