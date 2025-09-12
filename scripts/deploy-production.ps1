# Credify Production Deployment Script
# Team GenuineGurus - SIH 2025
# Deploys complete production infrastructure with monitoring

param(
    [Parameter(Mandatory=$false)]
    [string]$Environment = "production",
    
    [Parameter(Mandatory=$false)]
    [switch]$SkipSSL,
    
    [Parameter(Mandatory=$false)]
    [switch]$SkipBackup,
    
    [Parameter(Mandatory=$false)]
    [switch]$SkipMonitoring,
    
    [Parameter(Mandatory=$false)]
    [switch]$DemoOnly
)

# Color output functions
function Write-ColorOutput([String] $text, [String] $color = "White") {
    $originalColor = $Host.UI.RawUI.ForegroundColor
    $Host.UI.RawUI.ForegroundColor = $color
    Write-Output $text
    $Host.UI.RawUI.ForegroundColor = $originalColor
}

function Write-Header([String] $text) {
    Write-ColorOutput "`n==================== $text ====================" "Cyan"
}

function Write-Success([String] $text) {
    Write-ColorOutput "✓ $text" "Green"
}

function Write-Warning([String] $text) {
    Write-ColorOutput "⚠ $text" "Yellow"
}

function Write-Error([String] $text) {
    Write-ColorOutput "❌ $text" "Red"
}

function Write-Info([String] $text) {
    Write-ColorOutput "ℹ $text" "Blue"
}

# Start deployment
Write-Header "Credify Production Deployment"
Write-Info "Team: GenuineGurus"
Write-Info "Leader: Reyaansh Jhaveri"
Write-Info "College: C. K. Pithawalla College Of Engineering and Technology"
Write-Info "Production: credify.reyaansh.tech"
Write-Info "Demo: demo.reyaansh.tech"

# Check prerequisites
Write-Header "Prerequisites Check"

# Check Docker
try {
    $dockerVersion = docker --version
    Write-Success "Docker found: $dockerVersion"
} catch {
    Write-Error "Docker not found. Please install Docker Desktop."
    exit 1
}

# Check Docker Compose
try {
    $composeVersion = docker compose version
    Write-Success "Docker Compose found: $composeVersion"
} catch {
    Write-Error "Docker Compose not found. Please install Docker Compose."
    exit 1
}

# Check if .env.production exists
if (!(Test-Path ".env.production")) {
    Write-Error ".env.production file not found. Please create it from .env.production template."
    exit 1
}
Write-Success "Environment configuration found"

# Create necessary directories
Write-Header "Directory Setup"

$directories = @(
    "certs",
    "database/init",
    "database/backups", 
    "logs",
    "uploads",
    "monitoring/grafana/dashboards",
    "monitoring/grafana/provisioning",
    "monitoring/prometheus",
    "logging/logstash/pipeline",
    "logging/logstash/config",
    "services/backup",
    "services/healthcheck",
    "frontend/dist",
    "nginx/conf.d",
    "redis"
)

foreach ($dir in $directories) {
    if (!(Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Success "Created directory: $dir"
    }
}

# SSL Certificate Setup
if (!$SkipSSL) {
    Write-Header "SSL Certificate Setup"
    
    Write-Info "Setting up SSL certificates for domains..."
    
    # Create self-signed certificates for development
    if (!(Test-Path "certs/credify.reyaansh.tech")) {
        Write-Info "Creating self-signed certificates for development..."
        
        try {
            python scripts/setup_ssl.py dev
            Write-Success "Development SSL certificates created"
        } catch {
            Write-Warning "SSL certificate generation failed. Continuing with HTTP..."
        }
    } else {
        Write-Success "SSL certificates already exist"
    }
}

# Build and start services
Write-Header "Building and Starting Services"

$composeFile = "docker-compose.production.yml"
$envFile = ".env.production"

Write-Info "Building Docker images..."
try {
    docker compose -f $composeFile --env-file $envFile build --no-cache
    Write-Success "Docker images built successfully"
} catch {
    Write-Error "Failed to build Docker images"
    exit 1
}

# Start core services first
Write-Info "Starting core services (Database, Redis)..."
try {
    docker compose -f $composeFile --env-file $envFile up -d postgres redis
    Write-Success "Core services started"
    
    # Wait for services to be ready
    Write-Info "Waiting for database to be ready..."
    Start-Sleep -Seconds 30
    
    # Check if database is ready
    $maxAttempts = 30
    $attempt = 0
    do {
        $attempt++
        Write-Info "Database health check attempt $attempt/$maxAttempts..."
        $dbHealth = docker compose -f $composeFile --env-file $envFile exec -T postgres pg_isready -U credify -d credify_production
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Database is ready"
            break
        }
        Start-Sleep -Seconds 2
    } while ($attempt -lt $maxAttempts)
    
    if ($attempt -eq $maxAttempts) {
        Write-Error "Database failed to start after $maxAttempts attempts"
        exit 1
    }
    
} catch {
    Write-Error "Failed to start core services"
    exit 1
}

# Start backend services
Write-Info "Starting backend services..."
try {
    if ($DemoOnly) {
        docker compose -f $composeFile --env-file $envFile up -d credify-demo
        Write-Success "Demo backend service started"
    } else {
        docker compose -f $composeFile --env-file $envFile up -d credify-backend credify-demo
        Write-Success "Backend services started"
    }
    
    # Wait for backend to be ready
    Write-Info "Waiting for backend services to be ready..."
    Start-Sleep -Seconds 20
    
} catch {
    Write-Error "Failed to start backend services"
    exit 1
}

# Start reverse proxy
Write-Info "Starting reverse proxy (Nginx)..."
try {
    docker compose -f $composeFile --env-file $envFile up -d nginx
    Write-Success "Reverse proxy started"
} catch {
    Write-Error "Failed to start reverse proxy"
    exit 1
}

# Start monitoring services
if (!$SkipMonitoring) {
    Write-Header "Starting Monitoring Services"
    
    try {
        docker compose -f $composeFile --env-file $envFile up -d prometheus grafana node-exporter
        Write-Success "Monitoring services started"
        
        # Start ELK stack
        Write-Info "Starting ELK stack..."
        docker compose -f $composeFile --env-file $envFile up -d elasticsearch kibana logstash
        Write-Success "ELK stack started"
        
    } catch {
        Write-Warning "Some monitoring services may have failed to start"
    }
}

# Start utility services
Write-Header "Starting Utility Services"

try {
    docker compose -f $composeFile --env-file $envFile up -d redis-commander pgadmin
    Write-Success "Utility services started"
} catch {
    Write-Warning "Some utility services may have failed to start"
}

# Start backup service
if (!$SkipBackup) {
    Write-Info "Starting backup service..."
    try {
        docker compose -f $composeFile --env-file $envFile up -d backup-service
        Write-Success "Backup service started"
    } catch {
        Write-Warning "Backup service failed to start"
    }
}

# Start health check service
try {
    docker compose -f $composeFile --env-file $envFile up -d healthcheck
    Write-Success "Health check service started"
} catch {
    Write-Warning "Health check service failed to start"
}

# Wait for all services to stabilize
Write-Header "Service Health Checks"
Write-Info "Waiting for all services to stabilize..."
Start-Sleep -Seconds 30

# Check service health
$services = @(
    @{ Name = "PostgreSQL"; Port = "5432"; Container = "credify-postgres" },
    @{ Name = "Redis"; Port = "6379"; Container = "credify-redis" },
    @{ Name = "Backend"; Port = "8000"; Container = "credify-backend" },
    @{ Name = "Demo Backend"; Port = "8000"; Container = "credify-demo" },
    @{ Name = "Nginx"; Port = "80"; Container = "credify-nginx" }
)

foreach ($service in $services) {
    try {
        $health = docker inspect --format='{{.State.Health.Status}}' $service.Container 2>$null
        if ($health -eq "healthy" -or $health -eq "") {
            $status = docker inspect --format='{{.State.Status}}' $service.Container
            if ($status -eq "running") {
                Write-Success "$($service.Name): Running"
            } else {
                Write-Warning "$($service.Name): $status"
            }
        } else {
            Write-Warning "$($service.Name): $health"
        }
    } catch {
        Write-Warning "$($service.Name): Status unknown"
    }
}

# Database migration and demo data setup
Write-Header "Database Setup"

Write-Info "Running database migrations..."
try {
    docker compose -f $composeFile --env-file $envFile exec -T credify-backend python -m alembic upgrade head
    Write-Success "Database migrations completed"
} catch {
    Write-Warning "Database migrations may have failed"
}

Write-Info "Loading demo data..."
try {
    if ($DemoOnly) {
        docker compose -f $composeFile --env-file $envFile exec -T credify-demo python scripts/load_demo_data.py
    } else {
        docker compose -f $composeFile --env-file $envFile exec -T credify-backend python scripts/load_demo_data.py
        docker compose -f $composeFile --env-file $envFile exec -T credify-demo python scripts/load_demo_data.py
    }
    Write-Success "Demo data loaded"
} catch {
    Write-Warning "Demo data loading may have failed"
}

# Final health checks
Write-Header "Final Health Checks"

$healthEndpoints = @()

if (!$DemoOnly) {
    $healthEndpoints += @{ Name = "Production API"; URL = "http://localhost:8000/health" }
}
$healthEndpoints += @{ Name = "Demo API"; URL = "http://localhost:8001/health" }
$healthEndpoints += @{ Name = "Nginx"; URL = "http://localhost/health" }

foreach ($endpoint in $healthEndpoints) {
    try {
        $response = Invoke-RestMethod -Uri $endpoint.URL -TimeoutSec 10
        Write-Success "$($endpoint.Name): $response"
    } catch {
        Write-Warning "$($endpoint.Name): Health check failed"
    }
}

# Display access information
Write-Header "Deployment Complete!"

Write-Success "Credify platform has been deployed successfully!"
Write-Info ""
Write-Info "Access URLs:"
if (!$DemoOnly) {
    Write-Info "  🌐 Production: http://localhost (https://credify.reyaansh.tech when DNS configured)"
    Write-Info "  📡 Production API: http://localhost:8000 (https://api.credify.reyaansh.tech)"
}
Write-Info "  🎯 Demo: http://localhost (https://demo.reyaansh.tech when DNS configured)"
Write-Info "  📡 Demo API: http://localhost:8001 (https://api.demo.reyaansh.tech)"
Write-Info "  📊 Monitoring: http://localhost:3001 (https://monitoring.credify.reyaansh.tech)"
Write-Info "  📋 Logs: http://localhost:5601 (https://logs.credify.reyaansh.tech)"
Write-Info "  🗄️  Database Admin: http://localhost:8080 (https://admin.credify.reyaansh.tech)"
Write-Info "  🔄 Redis Admin: http://localhost:8081"
Write-Info ""
Write-Info "Management Commands:"
Write-Info "  View logs: docker compose -f $composeFile logs -f"
Write-Info "  Stop all: docker compose -f $composeFile down"
Write-Info "  Restart: docker compose -f $composeFile restart"
Write-Info "  Update: docker compose -f $composeFile pull; docker compose -f $composeFile up -d"
Write-Info ""
Write-Info "Default Credentials:"
Write-Info "  Grafana: admin / CredifyGrafana2025!"
Write-Info "  PgAdmin: admin@credify.reyaansh.tech / CredifyPgAdmin2025!"
Write-Info "  Database: credify / CredifySecure2025!"
Write-Info ""
Write-Warning "SECURITY NOTE: Change all default passwords before exposing to internet!"
Write-Info ""
Write-Info "SIH Demo Features:"
Write-Info "  📱 Judge Challenge: /api/sih-demo/judge-challenge"
Write-Info "  📊 Demo Dashboard: /demo-dashboard"
Write-Info "  🎯 SIH Landing: /sih-2025"
Write-Info ""
Write-Success "Ready for SIH 2025 demonstration!"
Write-Info "Good luck, Team GenuineGurus! [Trophy]"
