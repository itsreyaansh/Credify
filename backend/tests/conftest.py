"""
Test configuration and fixtures for Credify application
Provides test database, client, and other testing utilities
"""

import os
import sys
import pytest
import asyncio
from typing import Generator, Any, Dict
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

# Add backend to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.main import app
from app.database import get_db, Base
from app.config import get_settings
from app.models import User, Organization, Certificate
from app.utils.security import get_password_hash
from app.cache import cache_manager

# Test database URL (SQLite in-memory for testing)
TEST_DATABASE_URL = "sqlite:///./test_credify.db"

# Create test engine
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Test session factory
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    """Create a test database session"""
    # Create all tables
    Base.metadata.create_all(bind=test_engine)
    
    # Create session
    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        session.close()
        # Drop all tables after each test
        Base.metadata.drop_all(bind=test_engine)

@pytest.fixture(scope="function")
def client(db_session: Session) -> TestClient:
    """Create a test client with database override"""
    
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()

@pytest.fixture
def test_user_data() -> Dict[str, Any]:
    """Sample user data for testing"""
    return {
        "full_name": "Test User",
        "email": "testuser@example.com",
        "password": "TestPassword123!",
        "phone": "+91-9876543210",
        "role": "user"
    }

@pytest.fixture
def test_admin_data() -> Dict[str, Any]:
    """Sample admin user data for testing"""
    return {
        "full_name": "Test Admin",
        "email": "admin@credify.gov.in",
        "password": "AdminPassword123!",
        "phone": "+91-9876543211",
        "role": "central_admin"
    }

@pytest.fixture
def test_organization_data() -> Dict[str, Any]:
    """Sample organization data for testing"""
    return {
        "name": "Test University",
        "organization_code": "TU2024",
        "organization_type": "university",
        "address": "Test Address, Test City",
        "contact_email": "contact@testuniversity.edu.in",
        "contact_phone": "+91-1234567890",
        "website": "https://www.testuniversity.edu.in",
        "is_verified": True
    }

@pytest.fixture
def test_certificate_data() -> Dict[str, Any]:
    """Sample certificate data for testing"""
    return {
        "certificate_number": "TEST123456789",
        "student_name": "Test Student",
        "course_name": "Bachelor of Technology",
        "certificate_type": "degree",
        "issue_date": "2024-01-15",
        "status": "verified",
        "is_public": True
    }

@pytest.fixture
def create_test_user(db_session: Session) -> User:
    """Create a test user in the database"""
    user = User(
        full_name="Test User",
        email="testuser@example.com",
        hashed_password=get_password_hash("TestPassword123!"),
        phone="+91-9876543210",
        role="user",
        is_active=True,
        email_verified=True
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

@pytest.fixture
def create_test_admin(db_session: Session) -> User:
    """Create a test admin user in the database"""
    admin = User(
        full_name="Test Admin",
        email="admin@credify.gov.in",
        hashed_password=get_password_hash("AdminPassword123!"),
        phone="+91-9876543211",
        role="central_admin",
        is_active=True,
        email_verified=True
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin

@pytest.fixture
def create_test_organization(db_session: Session) -> Organization:
    """Create a test organization in the database"""
    org = Organization(
        name="Test University",
        organization_code="TU2024",
        organization_type="university",
        address="Test Address, Test City",
        contact_email="contact@testuniversity.edu.in",
        contact_phone="+91-1234567890",
        website="https://www.testuniversity.edu.in",
        is_verified=True
    )
    db_session.add(org)
    db_session.commit()
    db_session.refresh(org)
    return org

@pytest.fixture
def create_test_certificate(
    db_session: Session,
    create_test_organization: Organization
) -> Certificate:
    """Create a test certificate in the database"""
    cert = Certificate(
        certificate_number="TEST123456789",
        student_name="Test Student",
        course_name="Bachelor of Technology",
        certificate_type="degree",
        issue_date="2024-01-15",
        status="verified",
        is_public=True,
        issuing_institution_id=create_test_organization.id
    )
    db_session.add(cert)
    db_session.commit()
    db_session.refresh(cert)
    return cert

@pytest.fixture
def auth_headers(client: TestClient, test_user_data: Dict[str, Any]) -> Dict[str, str]:
    """Get authentication headers for test user"""
    # First register the user
    register_response = client.post(
        "/api/auth/register",
        json=test_user_data
    )
    assert register_response.status_code == 201
    
    # Then login to get token
    login_response = client.post(
        "/api/auth/login",
        data={
            "username": test_user_data["email"],
            "password": test_user_data["password"]
        }
    )
    assert login_response.status_code == 200
    
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def admin_auth_headers(client: TestClient, test_admin_data: Dict[str, Any]) -> Dict[str, str]:
    """Get authentication headers for test admin"""
    # First register the admin
    register_response = client.post(
        "/api/auth/register",
        json=test_admin_data
    )
    assert register_response.status_code == 201
    
    # Then login to get token
    login_response = client.post(
        "/api/auth/login",
        data={
            "username": test_admin_data["email"],
            "password": test_admin_data["password"]
        }
    )
    assert login_response.status_code == 200
    
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
async def clean_cache():
    """Clean cache before and after tests"""
    # Clean before test
    await cache_manager.clear_namespace()
    
    yield
    
    # Clean after test
    await cache_manager.clear_namespace()

# Test utilities

def assert_response_success(response, expected_status=200):
    """Assert that response is successful"""
    assert response.status_code == expected_status, f"Expected {expected_status}, got {response.status_code}. Response: {response.text}"

def assert_response_error(response, expected_status=400):
    """Assert that response is an error"""
    assert response.status_code >= expected_status
    response_data = response.json()
    assert "error" in response_data or "detail" in response_data

def get_json_response(response) -> Dict[str, Any]:
    """Get JSON response with error handling"""
    try:
        return response.json()
    except ValueError:
        pytest.fail(f"Response is not valid JSON: {response.text}")

# Mock data generators

def generate_mock_certificate_data(count: int = 1) -> List[Dict[str, Any]]:
    """Generate mock certificate data for testing"""
    certificates = []
    for i in range(count):
        certificates.append({
            "certificate_number": f"MOCK{i:06d}",
            "student_name": f"Mock Student {i+1}",
            "course_name": "Bachelor of Technology",
            "certificate_type": "degree",
            "issue_date": "2024-01-15",
            "status": "verified",
            "is_public": True
        })
    return certificates

def generate_mock_user_data(count: int = 1) -> List[Dict[str, Any]]:
    """Generate mock user data for testing"""
    users = []
    for i in range(count):
        users.append({
            "full_name": f"Mock User {i+1}",
            "email": f"mockuser{i+1}@example.com",
            "password": "MockPassword123!",
            "phone": f"+91-987654{i:04d}",
            "role": "user"
        })
    return users

# Test markers

# Use these decorators on test functions:
# @pytest.mark.unit - Unit tests
# @pytest.mark.integration - Integration tests
# @pytest.mark.api - API tests
# @pytest.mark.auth - Authentication tests
# @pytest.mark.slow - Slow tests (excluded by default)
# @pytest.mark.sih_demo - SIH demo related tests

# Configure pytest markers
pytest_plugins = []

# Test configuration
class TestConfig:
    """Test configuration constants"""
    
    # API endpoints
    BASE_URL = "http://testserver"
    API_PREFIX = "/api"
    
    # Test timeouts
    DEFAULT_TIMEOUT = 30
    SLOW_TEST_TIMEOUT = 60
    
    # Test data limits
    MAX_TEST_RECORDS = 100
    
    # Mock settings
    MOCK_EXTERNAL_APIS = True
    MOCK_AI_SERVICES = True
    MOCK_BLOCKCHAIN = True

# Export commonly used fixtures and utilities
__all__ = [
    "client",
    "db_session", 
    "test_user_data",
    "test_admin_data",
    "test_organization_data",
    "test_certificate_data",
    "create_test_user",
    "create_test_admin",
    "create_test_organization", 
    "create_test_certificate",
    "auth_headers",
    "admin_auth_headers",
    "clean_cache",
    "assert_response_success",
    "assert_response_error",
    "get_json_response",
    "generate_mock_certificate_data",
    "generate_mock_user_data",
    "TestConfig"
]
