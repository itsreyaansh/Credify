# 🚀 Credify Production Deployment Guide

**Team GenuineGurus - SIH 2025**  
**Team Leader:** Reyaansh Jhaveri  
**College:** C. K. Pithawalla College Of Engineering and Technology  
**Domain:** demo.reyaansh.tech

---

## 📋 Table of Contents

1. [Quick Start](#quick-start)
2. [Free Hosting Deployment](#free-hosting-deployment)
3. [Database Setup](#database-setup)
4. [SSL Configuration](#ssl-configuration)
5. [Environment Configuration](#environment-configuration)
6. [Monitoring & Backups](#monitoring--backups)
7. [Troubleshooting](#troubleshooting)

---

## 🚀 Quick Start

### Prerequisites
- Git installed
- Python 3.9+ 
- Node.js 16+ (for frontend)
- PostgreSQL account (free tier available)
- Redis account (free tier available)

### 1. Clone Repository
```bash
git clone https://github.com/your-username/credify.git
cd credify
```

### 2. Environment Setup
```bash
# Copy environment template
cp .env.external.template .env.production

# Edit with your database credentials
nano .env.production
```

### 3. Deploy to Platform
```bash
# Railway
railway login
railway new credify
railway up

# Render
# Connect GitHub repository in Render dashboard

# Vercel
vercel --prod
```

---

## 🌐 Free Hosting Deployment

### Option 1: Railway (Recommended)
- **Database:** Free PostgreSQL (500MB)
- **Redis:** Free Redis cache (25MB)
- **Deployment:** Automatic from GitHub

```yaml
# railway.json included
{
  "build": {
    "builder": "NIXPACKS"
  },
  "deploy": {
    "startCommand": "python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT",
    "healthcheckPath": "/health"
  }
}
```

**Steps:**
1. Connect GitHub repository
2. Add environment variables in Railway dashboard
3. Deploy automatically

### Option 2: Render
- **Database:** Free PostgreSQL (1GB)
- **Redis:** Free Redis (25MB)  
- **Deployment:** From GitHub

```yaml
# render.yaml included
services:
  - type: web
    name: credify-backend
    env: python
    plan: free
```

**Steps:**
1. Connect GitHub repository
2. Configure environment variables
3. Deploy with one click

### Option 3: Vercel + External DB
- **Backend:** Vercel Functions (Free)
- **Database:** Supabase/Neon (Free tier)
- **Frontend:** Vercel Static Hosting

```json
// vercel.json included
{
  "version": 2,
  "builds": [
    {
      "src": "backend/app/main.py",
      "use": "@vercel/python"
    }
  ]
}
```

---

## 🗄️ Database Setup

### PostgreSQL Options

#### 1. Railway PostgreSQL (Free)
```bash
# Automatic provisioning through railway.json
DATABASE_URL=postgresql://postgres:password@containers-us-west-xxx.railway.app:5432/railway
```

#### 2. Render PostgreSQL (Free)
```bash
DATABASE_URL=postgres://user:pass@dpg-xxxxxx-a.oregon-postgres.render.com/database_name
```

#### 3. Supabase (Free - 500MB)
```bash
DATABASE_URL=postgresql://postgres.projectref:password@aws-0-region.pooler.supabase.com:6543/postgres
```

#### 4. Neon (Free - 512MB)
```bash
DATABASE_URL=postgresql://username:password@ep-name.region.neon.tech/database_name?sslmode=require
```

#### 5. ElephantSQL (Free - 20MB)
```bash
DATABASE_URL=postgres://username:password@hostname:5432/database_name
```

### Redis Options

#### 1. Railway Redis (Free)
```bash
REDIS_URL=redis://:password@containers-us-west-xxx.railway.app:6379
```

#### 2. Render Redis (Free)
```bash
REDIS_URL=redis://:password@red-xxxxxx-a.oregon-redis.render.com:6379
```

#### 3. Upstash Redis (Free - 10K commands/day)
```bash
REDIS_URL=redis://:password@global-sharing-12345.upstash.io:6379
```

---

## 🔐 SSL Configuration

### Development SSL (Self-Signed)
```bash
# Generate development certificates
python scripts/setup_ssl.py dev
```

### Production SSL (Let's Encrypt)
```bash
# Setup Let's Encrypt certificates
python scripts/setup_ssl.py prod
```

### Nginx Configuration
```nginx
# Generated nginx-ssl.conf
server {
    listen 443 ssl http2;
    server_name demo.reyaansh.tech;
    
    ssl_certificate /etc/letsencrypt/live/demo.reyaansh.tech/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/demo.reyaansh.tech/privkey.pem;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000";
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
}
```

---

## ⚙️ Environment Configuration

### Required Variables
```env
# Database
DATABASE_URL=postgresql://user:pass@host:port/db

# Security
SECRET_KEY=your-secret-key-32-chars-min
JWT_SECRET=your-jwt-secret-key

# Team Info
DOMAIN=demo.reyaansh.tech
TEAM_LEADER=Reyaansh Jhaveri
COLLEGE_NAME=C. K. Pithawalla College Of Engineering and Technology

# Demo Mode
DEMO_MODE=true
SIH_DEMO_ENABLED=true
PRIORITY_STATES=Gujarat,Maharashtra,Jharkhand,Delhi
```

### Platform-Specific Setup

#### Railway
```bash
# Set environment variables
railway variables set DATABASE_URL="postgresql://..."
railway variables set SECRET_KEY="your-secret-key"
railway variables set REDIS_URL="redis://..."
```

#### Render
Add variables in Render dashboard:
- Go to Environment tab
- Add key-value pairs
- Deploy automatically updates

#### Vercel
```bash
# Set environment variables
vercel env add DATABASE_URL
vercel env add SECRET_KEY
vercel env add REDIS_URL
```

---

## 📊 Monitoring & Backups

### Automated Backups
```bash
# Create database backup
python scripts/backup_restore.py backup

# Upload to cloud storage
python scripts/backup_restore.py upload

# Setup automated backups (cron)
0 2 * * * /path/to/credify/scripts/backup_restore.py backup
```

### Health Monitoring
```bash
# Test deployment health
curl https://demo.reyaansh.tech/health

# Expected response
{
  "status": "healthy",
  "database": "connected",
  "redis": "connected",
  "team": "GenuineGurus",
  "leader": "Reyaansh Jhaveri"
}
```

### Performance Monitoring
- **Database:** Built-in PostgreSQL monitoring
- **Application:** `/metrics` endpoint for Prometheus
- **Logs:** Structured JSON logging
- **Alerts:** Email notifications for critical issues

---

## 🐛 Troubleshooting

### Common Issues

#### Database Connection Failed
```bash
# Check DATABASE_URL format
echo $DATABASE_URL

# Test connection
python -c "
import psycopg2
conn = psycopg2.connect('$DATABASE_URL')
print('Connected successfully!')
conn.close()
"
```

#### Redis Connection Failed
```bash
# Check REDIS_URL format
echo $REDIS_URL

# Test connection
python -c "
import redis
r = redis.from_url('$REDIS_URL')
r.ping()
print('Redis connected!')
"
```

#### SSL Certificate Issues
```bash
# Test SSL certificate
openssl s_client -servername demo.reyaansh.tech -connect demo.reyaansh.tech:443

# Renew Let's Encrypt certificate
python scripts/setup_ssl.py prod
```

#### Application Won't Start
```bash
# Check logs
railway logs  # Railway
# or check Render dashboard logs

# Test locally
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Environment-Specific Issues

#### Railway
```bash
# Check service status
railway status

# View logs
railway logs --tail

# Redeploy
railway up --detach
```

#### Render
- Check build logs in dashboard
- Verify environment variables
- Check resource usage limits

#### Vercel
```bash
# Check deployment status
vercel logs

# Test function locally
vercel dev
```

---

## 📞 Support & Contact

**Team GenuineGurus**
- **Leader:** Reyaansh Jhaveri
- **Email:** contact@reyaansh.tech
- **College:** C. K. Pithawalla College Of Engineering and Technology
- **Domain:** demo.reyaansh.tech

### Quick Links
- 📖 [API Documentation](./API_DOCUMENTATION.md)
- 🔧 [Setup Guide](./README.md)
- 🏥 [Health Check](https://demo.reyaansh.tech/health)
- 📊 [Demo Dashboard](https://demo.reyaansh.tech/api/sih-demo/dashboard)

---

## 🎯 Next Steps

1. **Configure External Databases**
   - Set up PostgreSQL account
   - Configure Redis cache
   - Update environment variables

2. **Domain Setup**
   - Point demo.reyaansh.tech to deployment
   - Configure SSL certificates
   - Test HTTPS access

3. **Monitoring Setup**
   - Configure backup schedules
   - Set up health monitoring  
   - Enable error tracking

4. **Demo Preparation**
   - Load demo data for priority states
   - Test SIH demo scenarios
   - Prepare judge interaction mode

---

*Last updated: January 2025*  
*SIH 2025 - Problem Statement: National Certificate Verification Platform*
