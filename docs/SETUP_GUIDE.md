# Credify Platform Setup Guide
## Smart India Hackathon 2025 - Team GenuineGurus

### 📋 **Why Only One Requirements.txt?**

You asked about having two requirements.txt files. Here's what happened:

1. **Originally**: We had a separate `ADDITIONAL_REQUIREMENTS.txt` file for the new advanced authentication and health monitoring dependencies
2. **Now**: All dependencies have been **consolidated into one main `requirements.txt`** file in the backend directory
3. **Reason**: This follows Python best practices and makes deployment simpler - one file, one source of truth

**Current Structure**:
```
Credify/
├── backend/
│   └── requirements.txt    # ✅ ALL dependencies (consolidated)
├── .env.example            # ✅ Comprehensive configuration
└── docs/
    ├── SETUP_GUIDE.md     # ✅ This guide
    ├── AUTHENTICATION_SYSTEM.md
    └── HEALTH_CHECK_SYSTEM.md
```

---

## 🚀 **Quick Setup Guide**

### **1. Environment Setup**

#### **Step 1: Clone and Navigate**
```powershell
cd C:\Users\jhave\Projects\Credify
```

#### **Step 2: Create Virtual Environment**
```powershell
# Create virtual environment
python -m venv venv

# Activate it (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Or activate it (Windows Command Prompt)
venv\Scripts\activate
```

#### **Step 3: Install Dependencies**
```powershell
# Install all dependencies from the consolidated requirements.txt
pip install -r backend/requirements.txt
```

### **2. Environment Configuration**

#### **Step 1: Create Your .env File**
```powershell
# Copy the example file to create your actual .env
Copy-Item .env.example .env
```

#### **Step 2: Generate Required Keys**
```powershell
# Generate SECRET_KEY
python -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(32))"

# Generate JWT_SECRET_KEY  
python -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_hex(32))"
```

#### **Step 3: Configure Minimum Required Settings**

Edit your `.env` file with these **essential** settings for development:

```env
# REQUIRED - Application Settings
ENVIRONMENT=development
DEBUG=true
SECRET_KEY=your-generated-secret-key-here
JWT_SECRET_KEY=your-generated-jwt-secret-here

# REQUIRED - Database (see database setup below)
DATABASE_URL=postgresql://credify_user:your_password@localhost:5432/credify_dev

# OPTIONAL - Basic Settings (these have defaults)
APP_HOST=127.0.0.1
APP_PORT=8000
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### **3. Database Setup**

#### **Option A: Local PostgreSQL (Recommended for Development)**

1. **Install PostgreSQL**:
   - Download from: https://www.postgresql.org/download/windows/
   - Install with default settings (port 5432)
   - Remember the password you set for the `postgres` user

2. **Create Database and User**:
```powershell
# Open PostgreSQL command line (psql)
# You can find this in Start Menu -> PostgreSQL -> SQL Shell (psql)

# Connect as postgres user, then run these commands:
CREATE DATABASE credify_dev;
CREATE USER credify_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE credify_dev TO credify_user;
ALTER DATABASE credify_dev OWNER TO credify_user;
```

3. **Update .env file**:
```env
DATABASE_URL=postgresql://credify_user:your_secure_password@localhost:5432/credify_dev
```

#### **Option B: Cloud Database (For Production/Demo)**

**Supabase (Free Tier)**:
1. Go to https://supabase.com/
2. Create account and new project
3. Go to Settings > Database
4. Copy the connection string
5. Update `.env`:
```env
DATABASE_URL=postgresql://postgres:[YOUR-PASSWORD]@[YOUR-PROJECT-REF].supabase.co:5432/postgres
```

**Other Options**:
- **Neon**: https://neon.tech/ (Free PostgreSQL)
- **PlanetScale**: https://planetscale.com/ (MySQL alternative)
- **AWS RDS**: For production deployments

### **4. Optional Services Setup**

#### **Redis (For Caching - Optional)**

**Option A: Local Redis (Windows)**
```powershell
# Download Redis for Windows from:
# https://github.com/microsoftarchive/redis/releases

# Or use Docker:
docker run -d -p 6379:6379 redis:alpine

# Update .env:
REDIS_URL=redis://localhost:6379/0
```

**Option B: Cloud Redis**
- **Redis Cloud**: https://redis.com/cloud/ (Free tier available)
- **Upstash**: https://upstash.com/ (Serverless Redis)

#### **Email Service (For User Verification - Optional)**

**Gmail SMTP (Easiest for Development)**:
1. Enable 2-factor authentication on your Gmail
2. Generate an App Password: https://support.google.com/accounts/answer/185833
3. Update `.env`:
```env
EMAIL_PROVIDER=smtp
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password-here
SMTP_USE_TLS=true
FROM_EMAIL=your-email@gmail.com
```

---

## 🔧 **Service-Specific Setup Guides**

### **AI/ML Services (Optional)**

#### **OpenAI API**
1. Go to https://platform.openai.com/api-keys
2. Create API key
3. Add to `.env`: `OPENAI_API_KEY=your-api-key`

#### **Google Cloud Vision (OCR)**
1. Go to Google Cloud Console: https://console.cloud.google.com/
2. Create new project or select existing
3. Enable Vision API
4. Create Service Account and download JSON key
5. Update `.env`: `GOOGLE_APPLICATION_CREDENTIALS=path/to/credentials.json`

#### **Hugging Face (NLP Models)**
1. Go to https://huggingface.co/settings/tokens
2. Create access token
3. Add to `.env`: `HUGGING_FACE_API_KEY=your-token`

### **Blockchain Services (Optional)**

#### **Infura (Ethereum/Polygon)**
1. Go to https://infura.io/
2. Create account and project
3. Get project ID from dashboard
4. Update `.env`:
```env
POLYGON_TESTNET_RPC_URL=https://polygon-mumbai.infura.io/v3/your-project-id
```

#### **Wallet Setup (For Testing Only)**
```powershell
# NEVER use real mainnet private keys in development!
# Use testnet faucets to get test tokens
BLOCKCHAIN_PRIVATE_KEY=your-testnet-private-key-only
```

### **File Storage (Optional)**

#### **Local Storage (Default)**
```env
STORAGE_PROVIDER=local
LOCAL_STORAGE_PATH=./uploads
MAX_FILE_SIZE=10485760  # 10MB
```

#### **AWS S3**
1. Create AWS account and S3 bucket
2. Create IAM user with S3 permissions
3. Update `.env`:
```env
STORAGE_PROVIDER=aws_s3
AWS_S3_BUCKET_NAME=your-bucket-name
AWS_S3_ACCESS_KEY_ID=your-access-key
AWS_S3_SECRET_ACCESS_KEY=your-secret-key
```

---

## 🏃‍♂️ **Running the Application**

### **Development Mode**
```powershell
# Make sure you're in the project root with virtual environment activated
cd C:\Users\jhave\Projects\Credify
.\venv\Scripts\Activate.ps1

# Run the FastAPI application
cd backend
python -m app.main

# Or using uvicorn directly
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### **Production Mode**
```powershell
# Update .env file:
ENVIRONMENT=production
DEBUG=false

# Run with production settings
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

---

## 🩺 **Testing Your Setup**

### **1. Basic Health Check**
```powershell
# Test basic API health
curl http://127.0.0.1:8000/api/health/ping

# Expected response: {"ping": "pong", "timestamp": "..."}
```

### **2. Database Connection Test**
```powershell
# Test database connectivity
curl http://127.0.0.1:8000/api/health/readiness

# Expected response: {"ready": true, ...}
```

### **3. Advanced Authentication Test**
```powershell
# Test role hierarchy endpoint
curl http://127.0.0.1:8000/api/auth/roles

# Expected response: {"roles": {...}, "description": "..."}
```

### **4. API Documentation**
Open your browser and visit:
- **Swagger UI**: http://127.0.0.1:8000/api/docs
- **ReDoc**: http://127.0.0.1:8000/api/redoc

---

## 🚨 **Troubleshooting Common Issues**

### **Database Connection Issues**

**Error**: `could not connect to server: Connection refused`
**Solution**:
1. Check if PostgreSQL is running: `Services.msc` → PostgreSQL service
2. Verify database exists: `psql -U postgres -l`
3. Check DATABASE_URL format in .env

**Error**: `password authentication failed`
**Solution**:
1. Reset PostgreSQL password
2. Update .env with correct credentials
3. Check pg_hba.conf file for authentication settings

### **Import Errors**

**Error**: `ModuleNotFoundError: No module named 'psycopg2'`
**Solution**:
```powershell
# Install psycopg2 separately if needed
pip install psycopg2-binary
```

**Error**: `ModuleNotFoundError: No module named 'pyotp'`
**Solution**:
```powershell
# Make sure you installed from requirements.txt
pip install -r backend/requirements.txt

# Or install specific missing packages
pip install pyotp qrcode[pil] psutil
```

### **Port Already in Use**

**Error**: `[Errno 10048] Only one usage of each socket address`
**Solution**:
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process (replace PID with actual process ID)
taskkill /PID your-process-id /F

# Or use different port in .env
APP_PORT=8001
```

### **Permission Errors (Windows)**

**Error**: `Access is denied` or `PermissionError`
**Solution**:
```powershell
# Run PowerShell as Administrator
# Or change execution policy
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## 📦 **Deployment Options**

### **Local Development**
- ✅ Use the setup above
- ✅ SQLite for quick testing: `DATABASE_URL=sqlite:///./credify.db`
- ✅ Local file storage
- ✅ Mock external services

### **Docker Deployment**
```dockerfile
# Example Dockerfile (create if needed)
FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt
COPY backend/ .
COPY .env .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### **Cloud Deployment**
- **Railway**: https://railway.app/ (Easy Python deployment)
- **Render**: https://render.com/ (Free tier available)
- **Heroku**: https://heroku.com/ (Popular platform)
- **DigitalOcean**: https://digitalocean.com/ (App Platform)
- **AWS**: Elastic Beanstalk or ECS
- **Google Cloud**: Cloud Run or App Engine

---

## 🔒 **Security Checklist**

### **Development**
- ✅ Use strong, unique SECRET_KEY and JWT_SECRET_KEY
- ✅ Never commit .env file to version control
- ✅ Use localhost/127.0.0.1 for database in development
- ✅ Keep DEBUG=true only in development

### **Production**
- ✅ Set ENVIRONMENT=production and DEBUG=false
- ✅ Use HTTPS (USE_HTTPS=true)
- ✅ Use cloud database with SSL
- ✅ Enable rate limiting
- ✅ Configure proper CORS_ORIGINS
- ✅ Use cloud storage for files
- ✅ Enable monitoring and logging
- ✅ Regular security updates

---

## 🎯 **SIH 2025 Demo Setup**

### **Quick Demo Configuration**
```env
# Essential settings for SIH demo
ENVIRONMENT=production
DEBUG=false
DEMO_MODE=true
USE_MOCK_APIS=true
MOCK_EMAIL_SERVICE=true

# Use cloud database for reliability
DATABASE_URL=your-cloud-database-url

# Enable all demo features
ENABLE_BLOCKCHAIN_FEATURES=true
ENABLE_AI_FRAUD_DETECTION=true
ENABLE_ADVANCED_ANALYTICS=true
ENABLE_DEMO_ANALYTICS=true
```

### **Performance Optimization for Demo**
```env
# Optimized for demo performance
DEMO_CACHE_TIMEOUT=300
DEMO_MAX_CONCURRENT_USERS=100
DATABASE_POOL_SIZE=20
RATE_LIMIT_PER_MINUTE=120
```

---

## 📞 **Getting Help**

1. **Check Health Endpoints**: Visit `/api/health/` for system status
2. **Review Logs**: Check console output for error messages
3. **Documentation**: Refer to the comprehensive docs in `/docs/`
4. **Environment Variables**: Double-check your `.env` configuration
5. **Dependencies**: Ensure all packages from `requirements.txt` are installed

**Remember**: The `.env.example` file contains detailed comments explaining each configuration option. Use it as your comprehensive reference guide!

---

## 🎉 **Success Indicators**

Your setup is working correctly when:
- ✅ API starts without errors on http://127.0.0.1:8000
- ✅ Health check returns "healthy": http://127.0.0.1:8000/api/health/
- ✅ Database connection works: http://127.0.0.1:8000/api/health/readiness
- ✅ API documentation loads: http://127.0.0.1:8000/api/docs
- ✅ Authentication endpoints respond: http://127.0.0.1:8000/api/auth/roles

**You're now ready for the Smart India Hackathon 2025 demonstration! 🏆**
