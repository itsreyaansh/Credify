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
from fastapi.exceptions import RequestValidationError
import logging
import time
from typing import Dict, Any

from app.config import get_settings
from app.database import engine, Base, test_connection, init_database
from app.logging_config import setup_logging, get_logger
from app.middleware import (
    add_middleware, 
    validation_exception_handler,
    http_exception_handler,
    general_exception_handler
)

# Import API routers
from app.api import (
    auth_router,
    certificates_router,
    admin_router,
    public_router,
    ai_router,
    sih_demo_router
)
from app.api.health import router as health_router

# Setup advanced logging
setup_logging()
logger = get_logger("main")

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
    swagger_ui_parameters={"defaultModelsExpandDepth": -1} if settings.DEBUG else None
)

# Add comprehensive middleware stack
add_middleware(app)

# Add exception handlers
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info("🚀 Starting Credify National Platform...", extra={
        "environment": settings.ENVIRONMENT,
        "debug": settings.DEBUG,
        "version": "1.0.0"
    })
    
    # Initialize database with proper error handling
    try:
        init_database()
        logger.info("✅ Database initialized successfully")
    except Exception as e:
        logger.critical("❌ Database initialization failed", extra={"error": str(e)}, exc_info=True)
        raise
    
    # Initialize health service
    try:
        from app.services.health_service import health_service
        logger.info("✅ Health monitoring service initialized")
    except Exception as e:
        logger.error(f"❌ Health service initialization failed: {str(e)}")
    
    # Initialize authentication service
    try:
        from app.services.auth_service import auth_service
        logger.info("✅ Advanced authentication service initialized")
    except Exception as e:
        logger.error(f"❌ Auth service initialization failed: {str(e)}")
    
    # Initialize SIH demo service
    try:
        from app.services.sih_demo_service import sih_demo_service
        logger.info("✅ SIH 2025 demo service initialized")
    except Exception as e:
        logger.error(f"❌ SIH demo service initialization failed: {str(e)}")
    
    logger.info(
        "🎯 Credify platform started successfully!",
        extra={
            "startup_time": time.time(),
            "services_initialized": [
                "database", "auth_service", "health_service", "sih_demo_service"
            ]
        }
    )

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown"""
    logger.info(
        "🛑 Shutting down Credify National Platform...",
        extra={"shutdown_time": time.time()}
    )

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
app.include_router(health_router)
app.include_router(sih_demo_router)

# Note: Exception handlers are now configured in middleware.py and added above

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        workers=1 if settings.DEBUG else 4
    )
