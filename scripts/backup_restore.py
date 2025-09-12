#!/usr/bin/env python3
"""
Backup and Restore Script for Credify Platform
Team GenuineGurus - SIH 2025
Handles database backups, file backups, and restoration
"""

import os
import sys
import subprocess
import shutil
import gzip
import json
from datetime import datetime
from pathlib import Path
import psycopg2
from urllib.parse import urlparse
import boto3
from botocore.exceptions import ClientError

# Configuration
BACKUP_DIR = Path(__file__).parent.parent / "backups"
TEAM_INFO = {
    "team": "GenuineGurus",
    "leader": "Reyaansh Jhaveri",
    "college": "C. K. Pithawalla College Of Engineering and Technology",
    "domain": "demo.reyaansh.tech"
}

class CredifyBackup:
    """Credify backup and restore manager"""
    
    def __init__(self):
        self.backup_dir = BACKUP_DIR
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.setup_directories()
        
    def setup_directories(self):
        """Create backup directories"""
        directories = ["database", "files", "configs", "logs"]
        for directory in directories:
            (self.backup_dir / directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ Backup directories created at: {self.backup_dir}")
    
    def get_database_url(self):
        """Get database URL from environment"""
        db_url = os.getenv("DATABASE_URL")
        if not db_url:
            print("❌ DATABASE_URL not found in environment")
            return None
        return db_url
    
    def backup_database(self):
        """Create PostgreSQL database backup"""
        print("\n📊 Creating database backup...")
        
        db_url = self.get_database_url()
        if not db_url:
            return False
        
        # Parse database URL
        parsed = urlparse(db_url)
        db_params = {
            'host': parsed.hostname,
            'port': parsed.port or 5432,
            'username': parsed.username,
            'password': parsed.password,
            'database': parsed.path[1:]  # Remove leading slash
        }
        
        # Create backup filename
        backup_file = self.backup_dir / "database" / f"credify_db_{self.timestamp}.sql"
        
        # Set environment variables for pg_dump
        env = os.environ.copy()
        env['PGPASSWORD'] = db_params['password']
        
        # Create pg_dump command
        cmd = [
            "pg_dump",
            "-h", db_params['host'],
            "-p", str(db_params['port']),
            "-U", db_params['username'],
            "-d", db_params['database'],
            "--verbose",
            "--clean",
            "--no-owner",
            "--no-privileges",
            "-f", str(backup_file)
        ]
        
        try:
            result = subprocess.run(cmd, env=env, check=True, capture_output=True, text=True)
            
            # Compress backup
            with open(backup_file, 'rb') as f_in:
                with gzip.open(f"{backup_file}.gz", 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # Remove uncompressed file
            backup_file.unlink()
            
            print(f"✓ Database backup created: {backup_file}.gz")
            
            # Create backup metadata
            metadata = {
                "timestamp": self.timestamp,
                "type": "database",
                "size": os.path.getsize(f"{backup_file}.gz"),
                "team": TEAM_INFO,
                "database": db_params['database'],
                "tables_included": self.get_table_list(db_url)
            }
            
            metadata_file = self.backup_dir / "database" / f"credify_db_{self.timestamp}.json"
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Database backup failed: {e}")
            print(f"Error output: {e.stderr}")
            return False
        except Exception as e:
            print(f"❌ Database backup failed: {e}")
            return False
    
    def get_table_list(self, db_url):
        """Get list of tables in database"""
        try:
            conn = psycopg2.connect(db_url)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT tablename FROM pg_tables 
                WHERE schemaname = 'public'
                ORDER BY tablename;
            """)
            tables = [row[0] for row in cursor.fetchall()]
            conn.close()
            return tables
        except Exception as e:
            print(f"Warning: Could not get table list: {e}")
            return []
    
    def backup_files(self):
        """Backup uploaded files and certificates"""
        print("\n📁 Creating file backup...")
        
        file_backup_dir = self.backup_dir / "files" / self.timestamp
        file_backup_dir.mkdir(exist_ok=True)
        
        # Directories to backup
        source_dirs = [
            Path(__file__).parent.parent / "uploads",
            Path(__file__).parent.parent / "certs",
            Path(__file__).parent.parent / "logs",
            Path(__file__).parent.parent / "frontend" / "build"  # If built
        ]
        
        backed_up = []
        for source_dir in source_dirs:
            if source_dir.exists():
                dest_dir = file_backup_dir / source_dir.name
                try:
                    shutil.copytree(source_dir, dest_dir)
                    backed_up.append(source_dir.name)
                    print(f"✓ Backed up: {source_dir.name}")
                except Exception as e:
                    print(f"⚠️  Failed to backup {source_dir.name}: {e}")
        
        # Create archive of file backup
        if backed_up:
            archive_path = self.backup_dir / "files" / f"files_{self.timestamp}.tar.gz"
            cmd = ["tar", "-czf", str(archive_path), "-C", str(file_backup_dir.parent), file_backup_dir.name]
            
            try:
                subprocess.run(cmd, check=True)
                shutil.rmtree(file_backup_dir)  # Remove uncompressed directory
                print(f"✓ File backup archived: {archive_path}")
                
                # Create metadata
                metadata = {
                    "timestamp": self.timestamp,
                    "type": "files",
                    "size": os.path.getsize(archive_path),
                    "team": TEAM_INFO,
                    "directories": backed_up
                }
                
                metadata_file = self.backup_dir / "files" / f"files_{self.timestamp}.json"
                with open(metadata_file, 'w') as f:
                    json.dump(metadata, f, indent=2)
                
                return True
            except subprocess.CalledProcessError as e:
                print(f"❌ File archive creation failed: {e}")
                return False
        
        print("ℹ️  No files to backup")
        return True
    
    def backup_configs(self):
        """Backup configuration files"""
        print("\n⚙️  Creating configuration backup...")
        
        config_backup_dir = self.backup_dir / "configs" / self.timestamp
        config_backup_dir.mkdir(exist_ok=True)
        
        # Configuration files to backup
        config_files = [
            ".env.production",
            "docker-compose.yml",
            "railway.json",
            "render.yaml",
            "vercel.json",
            "backend/requirements.txt",
            "backend/Dockerfile",
            "certs/nginx-ssl.conf"
        ]
        
        backed_up = []
        base_dir = Path(__file__).parent.parent
        
        for config_file in config_files:
            source_file = base_dir / config_file
            if source_file.exists():
                dest_file = config_backup_dir / config_file.replace("/", "_")
                try:
                    shutil.copy2(source_file, dest_file)
                    backed_up.append(config_file)
                    print(f"✓ Backed up: {config_file}")
                except Exception as e:
                    print(f"⚠️  Failed to backup {config_file}: {e}")
        
        if backed_up:
            # Create metadata
            metadata = {
                "timestamp": self.timestamp,
                "type": "configs",
                "team": TEAM_INFO,
                "files": backed_up
            }
            
            metadata_file = config_backup_dir / "metadata.json"
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            print(f"✓ Configuration backup created: {config_backup_dir}")
            return True
        
        print("ℹ️  No configuration files to backup")
        return True
    
    def upload_to_cloud(self, backup_type="all"):
        """Upload backups to cloud storage (AWS S3)"""
        print("\n☁️  Uploading backups to cloud storage...")
        
        # Check for AWS credentials
        try:
            s3_client = boto3.client('s3')
            bucket_name = os.getenv('BACKUP_S3_BUCKET', 'credify-backups')
            
            # Create bucket if it doesn't exist
            try:
                s3_client.head_bucket(Bucket=bucket_name)
            except ClientError:
                try:
                    s3_client.create_bucket(Bucket=bucket_name)
                    print(f"✓ Created S3 bucket: {bucket_name}")
                except ClientError as e:
                    print(f"❌ Failed to create S3 bucket: {e}")
                    return False
            
            # Upload files
            uploaded = []
            backup_types = ["database", "files", "configs"] if backup_type == "all" else [backup_type]
            
            for btype in backup_types:
                backup_path = self.backup_dir / btype
                if backup_path.exists():
                    for file_path in backup_path.rglob("*"):
                        if file_path.is_file():
                            key = f"credify/{btype}/{self.timestamp}/{file_path.name}"
                            try:
                                s3_client.upload_file(str(file_path), bucket_name, key)
                                uploaded.append(key)
                                print(f"✓ Uploaded: {key}")
                            except Exception as e:
                                print(f"❌ Failed to upload {file_path.name}: {e}")
            
            if uploaded:
                print(f"✓ Uploaded {len(uploaded)} files to S3 bucket: {bucket_name}")
                return True
            else:
                print("ℹ️  No files to upload")
                return True
                
        except Exception as e:
            print(f"❌ Cloud upload failed: {e}")
            print("Note: Make sure AWS credentials are configured")
            return False
    
    def restore_database(self, backup_file):
        """Restore database from backup"""
        print(f"\n🔄 Restoring database from: {backup_file}")
        
        db_url = self.get_database_url()
        if not db_url:
            return False
        
        # Parse database URL
        parsed = urlparse(db_url)
        db_params = {
            'host': parsed.hostname,
            'port': parsed.port or 5432,
            'username': parsed.username,
            'password': parsed.password,
            'database': parsed.path[1:]
        }
        
        # Decompress backup if needed
        if backup_file.endswith('.gz'):
            decompressed_file = backup_file.replace('.gz', '')
            with gzip.open(backup_file, 'rb') as f_in:
                with open(decompressed_file, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            backup_file = decompressed_file
            cleanup_decompressed = True
        else:
            cleanup_decompressed = False
        
        # Set environment variables for psql
        env = os.environ.copy()
        env['PGPASSWORD'] = db_params['password']
        
        # Create psql command
        cmd = [
            "psql",
            "-h", db_params['host'],
            "-p", str(db_params['port']),
            "-U", db_params['username'],
            "-d", db_params['database'],
            "-f", backup_file
        ]
        
        try:
            result = subprocess.run(cmd, env=env, check=True, capture_output=True, text=True)
            print("✓ Database restored successfully")
            
            # Cleanup decompressed file if created
            if cleanup_decompressed:
                os.remove(backup_file)
            
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Database restore failed: {e}")
            print(f"Error output: {e.stderr}")
            return False
    
    def list_backups(self):
        """List available backups"""
        print("\n📋 Available backups:")
        
        backup_types = ["database", "files", "configs"]
        for btype in backup_types:
            print(f"\n{btype.upper()} backups:")
            backup_path = self.backup_dir / btype
            if backup_path.exists():
                backups = list(backup_path.glob("*"))
                backups.sort(reverse=True)  # Most recent first
                
                if backups:
                    for backup in backups[:10]:  # Show last 10
                        if backup.is_file():
                            size = self.format_size(backup.stat().st_size)
                            timestamp = datetime.fromtimestamp(backup.stat().st_mtime)
                            print(f"  • {backup.name} ({size}) - {timestamp}")
                else:
                    print("  No backups found")
            else:
                print("  No backups found")
    
    def format_size(self, bytes_size):
        """Format file size in human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.1f}{unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.1f}TB"
    
    def cleanup_old_backups(self, keep_days=30):
        """Remove backups older than specified days"""
        print(f"\n🧹 Cleaning up backups older than {keep_days} days...")
        
        cutoff_time = datetime.now().timestamp() - (keep_days * 24 * 3600)
        removed = []
        
        for backup_type in ["database", "files", "configs"]:
            backup_path = self.backup_dir / backup_type
            if backup_path.exists():
                for backup in backup_path.rglob("*"):
                    if backup.is_file() and backup.stat().st_mtime < cutoff_time:
                        try:
                            backup.unlink()
                            removed.append(str(backup))
                        except Exception as e:
                            print(f"❌ Failed to remove {backup}: {e}")
        
        if removed:
            print(f"✓ Removed {len(removed)} old backup files")
        else:
            print("ℹ️  No old backups to remove")

def main():
    """Main backup/restore function"""
    print("💾 Credify Backup & Restore System")
    print(f"Team: {TEAM_INFO['team']}")
    print(f"Leader: {TEAM_INFO['leader']}")
    print(f"College: {TEAM_INFO['college']}")
    print("=" * 50)
    
    backup_manager = CredifyBackup()
    
    if len(sys.argv) > 1:
        action = sys.argv[1].lower()
    else:
        print("Available actions:")
        print("  backup     - Create full backup (database + files + configs)")
        print("  backup-db  - Backup database only")
        print("  backup-files - Backup files only")
        print("  restore-db <file> - Restore database from backup file")
        print("  list       - List available backups")
        print("  upload     - Upload backups to cloud storage")
        print("  cleanup    - Remove old backups")
        action = input("\nChoose action: ").lower()
    
    if action == "backup":
        print("\n🔄 Starting full backup...")
        success = True
        success &= backup_manager.backup_database()
        success &= backup_manager.backup_files()
        success &= backup_manager.backup_configs()
        
        if success:
            print("\n✅ Full backup completed successfully!")
            upload = input("Upload to cloud storage? (y/N): ").lower()
            if upload == 'y':
                backup_manager.upload_to_cloud()
        else:
            print("\n❌ Backup completed with errors")
    
    elif action == "backup-db":
        backup_manager.backup_database()
    
    elif action == "backup-files":
        backup_manager.backup_files()
    
    elif action == "restore-db":
        if len(sys.argv) > 2:
            backup_file = sys.argv[2]
            backup_manager.restore_database(backup_file)
        else:
            backup_manager.list_backups()
            backup_file = input("Enter backup file path: ")
            backup_manager.restore_database(backup_file)
    
    elif action == "list":
        backup_manager.list_backups()
    
    elif action == "upload":
        backup_manager.upload_to_cloud()
    
    elif action == "cleanup":
        days = int(input("Keep backups newer than how many days? (default: 30): ") or "30")
        backup_manager.cleanup_old_backups(days)
    
    else:
        print("❌ Invalid action")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
