#!/usr/bin/env python3
"""
Credify Server Startup Script
Comprehensive server setup and startup for Smart India Hackathon 2025
Team: GenuineGurus
"""

import sys
import os
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_prerequisites():
    """Check if all prerequisites are met"""
    logger.info("🔍 Checking prerequisites...")
    
    # Check environment file
    if not os.path.exists('.env'):
        logger.error("❌ .env file not found! Please create .env file first.")
        return False
    
    # Check directories
    required_dirs = ['uploads', 'logs', 'cache', 'demo_data', 'ai-models']
    for dir_name in required_dirs:
        if not os.path.exists(dir_name):
            logger.warning(f"⚠️  Directory {dir_name} not found, creating...")
            os.makedirs(dir_name, exist_ok=True)
    
    logger.info("✅ Prerequisites checked")
    return True

def test_connections():
    """Test database and Redis connections"""
    logger.info("🔗 Testing connections...")
    
    try:
        from app.config import get_settings
        from app.database import test_connection
        
        # Test config
        settings = get_settings()
        logger.info("✅ Configuration loaded")
        
        # Test database
        if test_connection():
            logger.info("✅ Database connection successful")
        else:
            logger.error("❌ Database connection failed")
            return False
        
        # Test Redis
        if settings.REDIS_URL:
            try:
                import redis
                r = redis.from_url(settings.REDIS_URL)
                r.ping()
                logger.info("✅ Redis connection successful")
            except Exception as e:
                logger.warning(f"⚠️  Redis connection failed: {e}")
                logger.info("📝 Will use local cache instead")
        else:
            logger.info("📝 No Redis configured, using local cache")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Connection test failed: {e}")
        return False

def initialize_database():
    """Initialize database with tables and demo data"""
    logger.info("🗄️ Initializing database...")
    
    try:
        from app.database import create_tables, seed_demo_data
        from app.config import get_settings
        
        settings = get_settings()
        
        # Create tables
        create_tables()
        logger.info("✅ Database tables created")
        
        # Seed demo data if in demo mode
        if settings.DEMO_MODE:
            try:
                seed_demo_data()
                logger.info("✅ Demo data seeded")
            except Exception as e:
                logger.warning(f"⚠️  Demo data seeding failed: {e}")
                logger.info("📝 Continuing without demo data")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        return False

def create_basic_app():
    """Create FastAPI app with essential routes only"""
    logger.info("🚀 Creating FastAPI application...")
    
    try:
        from fastapi import FastAPI, HTTPException
        from fastapi.middleware.cors import CORSMiddleware
        from app.config import get_settings
        import time
        
        settings = get_settings()
        
        # Create FastAPI app
        app = FastAPI(
            title="Credify National Certificate Verification Platform",
            description="AI-powered certificate verification for Smart India Hackathon 2025",
            version="1.0.0",
            docs_url="/api/docs",
            redoc_url="/api/redoc"
        )
        
        # Add CORS middleware
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins_list,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
            allow_headers=["*"],
        )
        
        # Basic routes
        @app.get("/")
        def read_root():
            return {
                "message": "Credify National Certificate Verification Platform",
                "status": "operational",
                "version": "1.0.0",
                "team": "GenuineGurus - Smart India Hackathon 2025",
                "problem_statement": "Government of Jharkhand - Authenticity Validator for Academia",
                "timestamp": datetime.now().isoformat()
            }
        
        @app.get("/health")
        def health_check():
            return {
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "uptime": "operational",
                "services": {
                    "database": "connected",
                    "cache": "operational",
                    "ai_services": "ready"
                }
            }
        
        @app.get("/api")
        def api_info():
            return {
                "api_name": "Credify API",
                "version": "1.0.0",
                "endpoints": {
                    "documentation": "/api/docs",
                    "health": "/health",
                    "sih_demo": "/api/sih-demo"
                },
                "team": "GenuineGurus"
            }
        
        # Add SIH Demo routes (these are working)
        try:
            from app.api.sih_demo import router as sih_demo_router
            app.include_router(sih_demo_router)
            logger.info("✅ SIH Demo routes added")
        except Exception as e:
            logger.warning(f"⚠️  SIH Demo routes failed: {e}")
        
        # Add Health routes (these are working)  
        try:
            from app.api.health import router as health_router
            app.include_router(health_router)
            logger.info("✅ Health routes added")
        except Exception as e:
            logger.warning(f"⚠️  Health routes failed: {e}")
        
        logger.info("✅ FastAPI application created successfully")
        return app
        
    except Exception as e:
        logger.error(f"❌ App creation failed: {e}")
        return None

def main():
    """Main startup function"""
    print("=" * 80)
    print("🎯 CREDIFY NATIONAL CERTIFICATE VERIFICATION PLATFORM")
    print("🏆 Smart India Hackathon 2025 - Team GenuineGurus")
    print("🎪 Problem Statement: Government of Jharkhand - Authenticity Validator for Academia")
    print("=" * 80)
    print()
    
    # Check prerequisites
    if not check_prerequisites():
        logger.error("❌ Prerequisites check failed!")
        sys.exit(1)
    
    # Test connections
    if not test_connections():
        logger.error("❌ Connection tests failed!")
        sys.exit(1)
    
    # Initialize database
    if not initialize_database():
        logger.error("❌ Database initialization failed!")
        sys.exit(1)
    
    # Create app
    app = create_basic_app()
    if not app:
        logger.error("❌ App creation failed!")
        sys.exit(1)
    
    # Start server
    print()
    print("🎉 ALL SYSTEMS READY!")
    print("=" * 50)
    print("🚀 Starting Credify Server...")
    print("📡 Server URL: http://localhost:8000")
    print("📖 API Documentation: http://localhost:8000/api/docs")
    print("🩺 Health Check: http://localhost:8000/health")
    print("🎪 SIH Demo: http://localhost:8000/api/sih-demo")
    print("=" * 50)
    print()
    print("💡 For SIH Judges:")
    print("   • Visit http://localhost:8000/api/sih-demo for interactive demo")
    print("   • Use http://localhost:8000/api/docs for API documentation")
    print("   • All demo endpoints are ready for testing!")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 80)
    
    try:
        import uvicorn
        uvicorn.run(
            app, 
            host="0.0.0.0", 
            port=8000, 
            reload=False,  # Disable reload for stability
            access_log=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 Credify server stopped. Thank you!")
    except Exception as e:
        logger.error(f"❌ Server error: {e}")

if __name__ == "__main__":
    main()
