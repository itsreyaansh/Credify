#!/usr/bin/env python3
"""
SSL Certificate Setup Script
Team GenuineGurus - SIH 2025
Handles SSL certificate generation for development and production
"""

import os
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timedelta
import ssl
import socket
from urllib.request import urlopen
from urllib.parse import urlparse

# Configuration
DOMAIN = "demo.reyaansh.tech"
TEAM_LEADER = "Reyaansh Jhaveri"
COLLEGE = "C. K. Pithawalla College Of Engineering and Technology"
CERT_DIR = Path(__file__).parent.parent / "certs"

def create_directories():
    """Create necessary directories for SSL certificates"""
    CERT_DIR.mkdir(exist_ok=True)
    print(f"✓ Created certificate directory: {CERT_DIR}")

def generate_self_signed_cert():
    """Generate self-signed SSL certificate for development"""
    print("\n🔐 Generating self-signed SSL certificate for development...")
    
    # Generate private key
    key_path = CERT_DIR / "dev-key.pem"
    cert_path = CERT_DIR / "dev-cert.pem"
    
    # OpenSSL command to generate self-signed certificate
    cmd = [
        "openssl", "req", "-x509", "-newkey", "rsa:4096",
        "-keyout", str(key_path),
        "-out", str(cert_path),
        "-days", "365",
        "-nodes",
        "-subj", f"/C=IN/ST=Gujarat/L=Surat/O={COLLEGE}/OU=Team GenuineGurus/CN={DOMAIN}/emailAddress=contact@reyaansh.tech"
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"✓ Generated self-signed certificate: {cert_path}")
        print(f"✓ Generated private key: {key_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to generate self-signed certificate: {e}")
        return False
    except FileNotFoundError:
        print("❌ OpenSSL not found. Please install OpenSSL first.")
        return False

def setup_letsencrypt():
    """Setup Let's Encrypt SSL certificate for production"""
    print("\n🌐 Setting up Let's Encrypt SSL certificate...")
    
    # Check if certbot is installed
    try:
        subprocess.run(["certbot", "--version"], check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Certbot not found. Please install certbot first:")
        print("   Ubuntu/Debian: sudo apt install certbot python3-certbot-nginx")
        print("   CentOS/RHEL: sudo yum install certbot python3-certbot-nginx")
        print("   macOS: brew install certbot")
        return False
    
    # Generate certificate using webroot method
    webroot_path = Path(__file__).parent.parent / "frontend"
    cmd = [
        "certbot", "certonly",
        "--webroot",
        "-w", str(webroot_path),
        "-d", DOMAIN,
        "--email", "contact@reyaansh.tech",
        "--agree-tos",
        "--non-interactive"
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✓ Let's Encrypt certificate generated successfully!")
        print(f"Certificate location: /etc/letsencrypt/live/{DOMAIN}/")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to generate Let's Encrypt certificate: {e}")
        print("Note: Make sure your domain points to this server and port 80 is accessible")
        return False

def create_nginx_ssl_config():
    """Create nginx SSL configuration"""
    nginx_config = f'''
# SSL Configuration for Credify Platform
# Team GenuineGurus - SIH 2025

server {{
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name {DOMAIN};

    # SSL Certificate paths (update based on your setup)
    ssl_certificate /etc/letsencrypt/live/{DOMAIN}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/{DOMAIN}/privkey.pem;
    
    # For development (self-signed certificates)
    # ssl_certificate {CERT_DIR}/dev-cert.pem;
    # ssl_certificate_key {CERT_DIR}/dev-key.pem;

    # SSL Security Configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    
    # HSTS
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    
    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Referrer-Policy "strict-origin-when-cross-origin";
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';";

    # Backend API proxy
    location /api/ {{
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Port $server_port;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }}

    # Frontend static files
    location / {{
        root /var/www/credify/frontend;
        index index.html;
        try_files $uri $uri/ /index.html;
        
        # Cache static assets
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg)$ {{
            expires 1y;
            add_header Cache-Control "public, immutable";
        }}
    }}

    # Health check endpoint
    location /health {{
        access_log off;
        return 200 "healthy\\n";
        add_header Content-Type text/plain;
    }}
}}

# Redirect HTTP to HTTPS
server {{
    listen 80;
    listen [::]:80;
    server_name {DOMAIN};
    return 301 https://$server_name$request_uri;
}}
'''
    
    config_path = CERT_DIR / "nginx-ssl.conf"
    with open(config_path, 'w') as f:
        f.write(nginx_config)
    
    print(f"✓ Created nginx SSL configuration: {config_path}")
    print("  Copy this to /etc/nginx/sites-available/credify")
    print("  Then: sudo ln -s /etc/nginx/sites-available/credify /etc/nginx/sites-enabled/")

def create_ssl_renewal_script():
    """Create SSL certificate renewal script"""
    renewal_script = f'''#!/bin/bash
# SSL Certificate Renewal Script
# Team GenuineGurus - SIH 2025

# Renew Let's Encrypt certificates
certbot renew --quiet

# Restart nginx if certificate was renewed
if [ $? -eq 0 ]; then
    systemctl reload nginx
    echo "$(date): SSL certificates renewed and nginx reloaded" >> /var/log/ssl-renewal.log
fi

# Test SSL configuration
echo "Testing SSL configuration for {DOMAIN}..."
echo | openssl s_client -servername {DOMAIN} -connect {DOMAIN}:443 2>/dev/null | openssl x509 -noout -dates
'''
    
    script_path = CERT_DIR / "renew-ssl.sh"
    with open(script_path, 'w') as f:
        f.write(renewal_script)
    
    os.chmod(script_path, 0o755)
    print(f"✓ Created SSL renewal script: {script_path}")
    print("  Add to crontab: 0 12 * * * /path/to/renew-ssl.sh")

def test_ssl_certificate(domain, port=443):
    """Test SSL certificate validity"""
    try:
        context = ssl.create_default_context()
        with socket.create_connection((domain, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
                
                print(f"✓ SSL connection successful to {domain}:{port}")
                print(f"  Subject: {cert.get('subject')}")
                print(f"  Issuer: {cert.get('issuer')}")
                print(f"  Valid from: {cert.get('notBefore')}")
                print(f"  Valid until: {cert.get('notAfter')}")
                
                return True
    except Exception as e:
        print(f"❌ SSL test failed for {domain}:{port}: {e}")
        return False

def main():
    """Main SSL setup function"""
    print("🔐 Credify SSL Certificate Setup")
    print(f"Team: GenuineGurus")
    print(f"Leader: {TEAM_LEADER}")
    print(f"College: {COLLEGE}")
    print(f"Domain: {DOMAIN}")
    print("=" * 50)
    
    # Create directories
    create_directories()
    
    # Check command line arguments
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
    else:
        print("Available options:")
        print("  dev    - Generate self-signed certificate for development")
        print("  prod   - Setup Let's Encrypt certificate for production")
        print("  test   - Test SSL certificate")
        print("  config - Generate nginx configuration")
        mode = input("\nChoose setup mode (dev/prod/test/config): ").lower()
    
    if mode == "dev":
        generate_self_signed_cert()
        create_nginx_ssl_config()
    elif mode == "prod":
        setup_letsencrypt()
        create_nginx_ssl_config()
        create_ssl_renewal_script()
    elif mode == "test":
        test_ssl_certificate(DOMAIN)
    elif mode == "config":
        create_nginx_ssl_config()
        create_ssl_renewal_script()
    else:
        print("❌ Invalid mode. Use: dev, prod, test, or config")
        return 1
    
    print("\n🎉 SSL setup completed!")
    print("\nNext steps:")
    print("1. Copy nginx configuration to /etc/nginx/sites-available/")
    print("2. Enable the site: sudo ln -s /etc/nginx/sites-available/credify /etc/nginx/sites-enabled/")
    print("3. Test nginx config: sudo nginx -t")
    print("4. Reload nginx: sudo systemctl reload nginx")
    print("5. Test SSL: python3 scripts/setup_ssl.py test")
    
    return 0

if __name__ == "__main__":
    exit(main())
