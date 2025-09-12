#!/usr/bin/env python3
"""
Health Check Service for Credify Platform
Team GenuineGurus - SIH 2025
"""
import os
import time
import requests
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_service_health(url, service_name):
    """Check health of a service"""
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            logger.info(f"{service_name}: Healthy")
            return True
        else:
            logger.warning(f"{service_name}: Unhealthy - Status {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"{service_name}: Error - {e}")
        return False

def main():
    """Main health check service loop"""
    logger.info("Credify Health Check Service started")
    logger.info("Team: GenuineGurus")
    logger.info("Leader: Reyaansh Jhaveri")
    
    services = [
        {"url": "http://credify-backend:8000/health", "name": "Backend API"},
        {"url": "http://credify-demo:8000/health", "name": "Demo API"},
        {"url": "http://postgres:5432", "name": "Database"},  # This will fail but that's ok
    ]
    
    while True:
        logger.info("Running health checks...")
        
        for service in services:
            check_service_health(service["url"], service["name"])
        
        logger.info("Health check cycle complete")
        time.sleep(60)  # Check every minute

if __name__ == "__main__":
    main()
