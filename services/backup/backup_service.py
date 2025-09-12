#!/usr/bin/env python3
"""
Minimal Backup Service for Credify Platform
Team GenuineGurus - SIH 2025
"""
import os
import time
import schedule
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def backup_database():
    """Perform database backup"""
    try:
        postgres_host = os.environ.get('POSTGRES_HOST', 'postgres')
        postgres_user = os.environ.get('POSTGRES_USER', 'credify')
        postgres_password = os.environ.get('POSTGRES_PASSWORD')
        postgres_db = os.environ.get('POSTGRES_DB', 'credify_production')
        
        if not postgres_password:
            logger.error("POSTGRES_PASSWORD not set")
            return False
            
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        backup_file = f"/backups/credify_backup_{timestamp}.sql"
        
        # Set PGPASSWORD environment variable
        env = os.environ.copy()
        env['PGPASSWORD'] = postgres_password
        
        # Create backup using pg_dump
        import subprocess
        cmd = [
            'pg_dump',
            '-h', postgres_host,
            '-U', postgres_user,
            '-d', postgres_db,
            '-f', backup_file
        ]
        
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info(f"Backup created successfully: {backup_file}")
            return True
        else:
            logger.error(f"Backup failed: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"Backup error: {e}")
        return False

def main():
    """Main backup service loop"""
    logger.info("Credify Backup Service started")
    logger.info("Team: GenuineGurus")
    logger.info("Leader: Reyaansh Jhaveri")
    
    # Schedule daily backup at 2 AM
    schedule.every().day.at("02:00").do(backup_database)
    
    # Also run backup on startup
    backup_database()
    
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    main()
