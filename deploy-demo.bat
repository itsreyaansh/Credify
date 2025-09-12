@echo off
echo.
echo ==================== Credify Demo Deployment ====================
echo Team GenuineGurus - SIH 2025
echo Production: credify.reyaansh.tech
echo Demo: demo.reyaansh.tech
echo.

REM Check if Docker is running
docker ps >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running. Please start Docker Desktop.
    pause
    exit /b 1
)

echo ✓ Docker is running

REM Check if .env.production exists
if not exist ".env.production" (
    echo Error: .env.production file not found.
    echo Please create it from the template.
    pause
    exit /b 1
)

echo ✓ Environment configuration found

REM Create necessary directories
echo.
echo Creating directories...
if not exist "certs" mkdir "certs"
if not exist "frontend\dist" mkdir "frontend\dist"
if not exist "database\init" mkdir "database\init"
if not exist "database\backups" mkdir "database\backups"
if not exist "uploads" mkdir "uploads"
if not exist "logs" mkdir "logs"
echo ✓ Directories created

REM Stop any existing containers
echo.
echo Stopping existing containers...
docker compose -f docker-compose.production.yml down --remove-orphans

REM Start core services (Database, Redis)
echo.
echo Starting core services...
docker compose -f docker-compose.production.yml --env-file .env.production up -d postgres redis

REM Wait for database
echo.
echo Waiting for database to start (30 seconds)...
timeout 30 >nul

REM Start demo backend
echo.
echo Starting demo backend...
docker compose -f docker-compose.production.yml --env-file .env.production up -d credify-demo

REM Wait for backend
echo.
echo Waiting for backend to start (20 seconds)...
timeout 20 >nul

REM Start reverse proxy
echo.
echo Starting reverse proxy...
docker compose -f docker-compose.production.yml --env-file .env.production up -d nginx

REM Start monitoring (optional)
echo.
echo Starting monitoring services...
docker compose -f docker-compose.production.yml --env-file .env.production up -d prometheus grafana node-exporter

REM Start utility services
echo.
echo Starting utility services...
docker compose -f docker-compose.production.yml --env-file .env.production up -d pgadmin redis-commander

echo.
echo ==================== Deployment Complete! ====================
echo.
echo Access URLs:
echo   🎯 Demo Site: http://localhost
echo   📡 Demo API: http://localhost:8001
echo   📚 API Docs: http://localhost:8001/docs
echo   🎯 SIH Demo: http://localhost/sih-2025
echo   👨‍⚖️ Judge Challenge: http://localhost/api/sih-demo/judge-challenge
echo   📊 Monitoring: http://localhost:3001
echo   🗄️ Database Admin: http://localhost:8080
echo   🔄 Redis Admin: http://localhost:8081
echo.
echo Default Credentials:
echo   Grafana: admin / CredifyGrafana2025!
echo   PgAdmin: admin@credify.reyaansh.tech / CredifyPgAdmin2025!
echo.
echo Management Commands:
echo   View logs: docker compose -f docker-compose.production.yml logs -f
echo   Stop all: docker compose -f docker-compose.production.yml down
echo   Restart: docker compose -f docker-compose.production.yml restart
echo.
echo ✓ Ready for SIH 2025 demonstration!
echo Good luck, Team GenuineGurus!
echo.
pause
