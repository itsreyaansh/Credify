#!/usr/bin/env python3
"""
Test script to validate SIH Demo functionality
"""
import time
import sys
import subprocess
from pathlib import Path

def test_server_imports():
    """Test if all required modules can be imported"""
    print("🔍 Testing imports...")
    try:
        from app.models import User, Organization, Certificate
        from app.api.sih_demo import router
        from app.services.sih_demo_service import sih_demo_service
        print("✅ All imports successful")
        return True
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

def test_database_setup():
    """Test database setup and demo data"""
    print("🔍 Testing database setup...")
    try:
        from app.database import test_connection, create_tables, seed_demo_data
        from app.database import SessionLocal
        from app.models import User
        
        # Test connection
        if not test_connection():
            print("❌ Database connection failed")
            return False
        
        # Test demo data
        db = SessionLocal()
        user_count = db.query(User).count()
        db.close()
        
        print(f"✅ Database connected, {user_count} demo users found")
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_sih_demo_service():
    """Test SIH demo service functions"""
    print("🔍 Testing SIH demo service...")
    try:
        import asyncio
        from app.services.sih_demo_service import sih_demo_service, DemoScenario
        
        # Test live stats
        async def test_live_stats():
            stats = await sih_demo_service.get_live_demo_statistics()
            return stats is not None
        
        # Test fraud simulation
        async def test_fraud_sim():
            result = await sih_demo_service.run_fraud_simulation(DemoScenario.FAKE_CERTIFICATE)
            return result is not None
        
        # Test impact metrics
        async def test_impact():
            impact = await sih_demo_service.calculate_impact_metrics(30)
            return impact is not None
        
        # Run tests
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        live_stats_ok = loop.run_until_complete(test_live_stats())
        fraud_sim_ok = loop.run_until_complete(test_fraud_sim())
        impact_ok = loop.run_until_complete(test_impact())
        
        loop.close()
        
        if all([live_stats_ok, fraud_sim_ok, impact_ok]):
            print("✅ All SIH demo services working")
            return True
        else:
            print("❌ Some SIH demo services failed")
            return False
        
    except Exception as e:
        print(f"❌ SIH demo service test failed: {e}")
        return False

def test_api_endpoints():
    """Test API endpoint structure"""
    print("🔍 Testing API endpoints...")
    try:
        from app.api.sih_demo import router
        
        # Count routes
        route_count = len(router.routes)
        print(f"✅ SIH Demo router has {route_count} routes")
        
        # Test route names
        route_names = [route.name for route in router.routes if hasattr(route, 'name') and route.name]
        print(f"✅ Demo endpoints: {', '.join(route_names[:5])}...")
        
        return True
        
    except Exception as e:
        print(f"❌ API endpoint test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🎯 CREDIFY SIH DEMO VALIDATION")
    print("=" * 50)
    
    tests = [
        ("Server Imports", test_server_imports),
        ("Database Setup", test_database_setup),
        ("SIH Demo Service", test_sih_demo_service),
        ("API Endpoints", test_api_endpoints),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n📋 {test_name}")
        print("-" * 30)
        result = test_func()
        results.append(result)
        
        if result:
            print(f"✅ {test_name} PASSED")
        else:
            print(f"❌ {test_name} FAILED")
    
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS")
    print(f"✅ Passed: {sum(results)}/{len(results)}")
    print(f"❌ Failed: {len(results) - sum(results)}/{len(results)}")
    
    if all(results):
        print("\n🎉 ALL TESTS PASSED! SIH Demo is ready for presentation!")
        print("\n🚀 You can now run: python start_server.py")
        print("📡 Demo will be available at: http://localhost:8000/api/sih-demo")
        return True
    else:
        print("\n⚠️  Some tests failed. Check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
