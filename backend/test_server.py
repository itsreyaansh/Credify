#!/usr/bin/env python3
"""
Simple test script to check server loading step by step
"""

import sys

def test_config():
    try:
        from app.config import get_settings
        settings = get_settings()
        print("✅ Config loaded successfully")
        return True
    except Exception as e:
        print(f"❌ Config failed: {e}")
        return False

def test_database():
    try:
        from app.database import test_connection
        result = test_connection()
        if result:
            print("✅ Database connection successful")
        else:
            print("❌ Database connection failed")
        return result
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_models():
    try:
        from app.models import User, Organization, Certificate
        print("✅ Models imported successfully")
        return True
    except Exception as e:
        print(f"❌ Models failed: {e}")
        return False

def test_services():
    try:
        from app.services.sih_demo_service import sih_demo_service
        print("✅ SIH Demo service loaded")
        return True
    except Exception as e:
        print(f"❌ Services failed: {e}")
        return False

def test_basic_app():
    try:
        # Create minimal FastAPI app without problematic routes
        from fastapi import FastAPI
        from app.config import get_settings
        
        settings = get_settings()
        
        app = FastAPI(
            title="Credify Test Server",
            version="1.0.0"
        )
        
        @app.get("/")
        def read_root():
            return {"message": "Credify server is running", "status": "ok"}
        
        @app.get("/health")
        def health_check():
            return {"status": "healthy", "timestamp": "2024-12-09"}
        
        print("✅ Basic FastAPI app created successfully")
        return app
    except Exception as e:
        print(f"❌ Basic app failed: {e}")
        return None

if __name__ == "__main__":
    print("🧪 Testing Credify Server Components...")
    print("=" * 50)
    
    # Test each component
    config_ok = test_config()
    database_ok = test_database()
    models_ok = test_models()
    services_ok = test_services()
    
    if all([config_ok, database_ok, models_ok, services_ok]):
        print("\n✅ All core components working!")
        
        # Try basic app
        app = test_basic_app()
        if app:
            print("\n🚀 Starting basic test server on port 8000...")
            print("Visit: http://localhost:8000")
            print("Health: http://localhost:8000/health")
            
            import uvicorn
            uvicorn.run(app, host="0.0.0.0", port=8000)
        else:
            print("\n❌ Could not create basic app")
    else:
        print("\n❌ Some components failed. Fix issues above first.")
