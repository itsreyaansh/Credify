"""
Credify National Certificate Verification Platform
Main FastAPI application entry point

Team: GenuineGurus - Smart India Hackathon 2025
Problem Statement: Government of Jharkhand - Authenticity Validator for Academia
"""

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import logging
import time
from typing import Dict, Any

from app.config import get_settings
from app.database import engine, Base, test_connection

# Import API routers
from app.api import (
    auth_router,
    certificates_router,
    admin_router,
    public_router,
    ai_router
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get settings
settings = get_settings()

# FastAPI app initialization
app = FastAPI(
    title="Credify National Certificate Verification Platform",
    description="AI-powered pan-India certificate verification system for Smart India Hackathon 2025",
    version="1.0.0",
    docs_url="/api/docs" if settings.DEBUG else None,
    redoc_url="/api/redoc" if settings.DEBUG else None,
    openapi_url="/api/openapi.json" if settings.DEBUG else None,
)

# Security middleware
app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=["credify.reyaansh.tech", "api.credify.reyaansh.tech", "localhost", "127.0.0.1"]
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.DEBUG else ["https://credify.reyaansh.tech"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Create database tables
@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info("🚀 Starting Credify National Platform...")
    
    # Test database connection
    if test_connection():
        # Create database tables
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Database tables created successfully")
    else:
        logger.error("❌ Database connection failed")
    
    logger.info("🎯 Credify platform started successfully!")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown"""
    logger.info("🛑 Shutting down Credify National Platform...")

# Health check endpoint
@app.get("/", tags=["health"])
async def root() -> Dict[str, Any]:
    """Root endpoint - Health check"""
    return {
        "status": "healthy",
        "message": "Credify National Certificate Verification Platform",
        "version": "1.0.0",
        "team": "GenuineGurus - Smart India Hackathon 2025",
        "problem_statement": "Government of Jharkhand - Authenticity Validator for Academia",
        "timestamp": time.time()
    }

@app.get("/health", tags=["health"])
async def health_check() -> Dict[str, Any]:
    """Detailed health check with system status"""
    try:
        # Check database connectivity
        from app.database import SessionLocal
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    return {
        "status": "healthy",
        "database": db_status,
        "timestamp": time.time(),
        "uptime": time.time()  # Simplified uptime calculation
    }

# Include API routers
app.include_router(auth_router)
app.include_router(certificates_router)
app.include_router(admin_router)
app.include_router(public_router)
app.include_router(ai_router)

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for better error responses"""
    logger.error(f"Global exception on {request.url}: {exc}")
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred. Please try again later.",
            "request_id": getattr(request.state, "request_id", "unknown"),
            "timestamp": time.time()
        }
    )

# Rate limiting exception handler
@app.exception_handler(429)
async def rate_limit_handler(request: Request, exc: HTTPException):
    """Custom rate limiting response"""
    return JSONResponse(
        status_code=429,
        content={
            "error": "Rate limit exceeded",
            "message": "Too many requests. Please try again later.",
            "retry_after": 60,
            "timestamp": time.time()
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        workers=1 if settings.DEBUG else 4
    )
