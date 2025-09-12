#!/bin/bash

# Credify Deployment Script
# This script deploys the Credify application to production

set -e

echo "🚀 Starting Credify deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BACKEND_DIR="backend"
FRONTEND_DIR="frontend"
DOCKER_COMPOSE_FILE="docker-compose.prod.yml"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if Docker is installed
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check if Docker Compose is installed
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check if environment files exist
    if [ ! -f "$BACKEND_DIR/.env" ]; then
        log_warning "Backend .env file not found. Please create one from .env.example"
    fi
    
    if [ ! -f "$FRONTEND_DIR/.env.local" ]; then
        log_warning "Frontend .env.local file not found. Please create one from .env.example"
    fi
    
    log_success "Prerequisites check completed"
}

# Build backend
build_backend() {
    log_info "Building backend..."
    
    cd $BACKEND_DIR
    
    # Run tests
    if [ "$SKIP_TESTS" != "true" ]; then
        log_info "Running backend tests..."
        python -m pytest tests/ -v
        log_success "Backend tests passed"
    fi
    
    # Build Docker image
    docker build -t credify-backend:latest .
    
    cd ..
    log_success "Backend build completed"
}

# Build frontend
build_frontend() {
    log_info "Building frontend..."
    
    cd $FRONTEND_DIR
    
    # Install dependencies
    npm ci
    
    # Run linting
    if [ "$SKIP_LINT" != "true" ]; then
        log_info "Running frontend linting..."
        npm run lint
        log_success "Frontend linting passed"
    fi
    
    # Run type checking
    if [ "$SKIP_TYPECHECK" != "true" ]; then
        log_info "Running TypeScript type checking..."
        npm run type-check
        log_success "TypeScript type checking passed"
    fi
    
    # Build application
    npm run build
    
    # Build Docker image
    docker build -t credify-frontend:latest .
    
    cd ..
    log_success "Frontend build completed"
}

# Deploy application
deploy_application() {
    log_info "Deploying application..."
    
    # Stop existing containers
    if [ -f "$DOCKER_COMPOSE_FILE" ]; then
        docker-compose -f $DOCKER_COMPOSE_FILE down
    fi
    
    # Start new containers
    docker-compose -f $DOCKER_COMPOSE_FILE up -d
    
    # Wait for services to be ready
    log_info "Waiting for services to be ready..."
    sleep 30
    
    # Run database migrations
    log_info "Running database migrations..."
    docker-compose -f $DOCKER_COMPOSE_FILE exec backend alembic upgrade head
    
    log_success "Application deployment completed"
}

# Health check
health_check() {
    log_info "Performing health check..."
    
    # Check backend health
    BACKEND_HEALTH=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health || echo "000")
    if [ "$BACKEND_HEALTH" = "200" ]; then
        log_success "Backend is healthy"
    else
        log_error "Backend health check failed (HTTP $BACKEND_HEALTH)"
        exit 1
    fi
    
    # Check frontend health
    FRONTEND_HEALTH=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3000 || echo "000")
    if [ "$FRONTEND_HEALTH" = "200" ]; then
        log_success "Frontend is healthy"
    else
        log_error "Frontend health check failed (HTTP $FRONTEND_HEALTH)"
        exit 1
    fi
    
    log_success "All health checks passed"
}

# Cleanup
cleanup() {
    log_info "Cleaning up old Docker images..."
    
    # Remove unused images
    docker image prune -f
    
    # Remove unused volumes
    docker volume prune -f
    
    log_success "Cleanup completed"
}

# Main execution
main() {
    echo "🏆 Credify - National Certificate Verification Platform"
    echo "📅 $(date)"
    echo ""
    
    check_prerequisites
    
    if [ "$SKIP_BUILD" != "true" ]; then
        build_backend
        build_frontend
    fi
    
    deploy_application
    health_check
    
    if [ "$SKIP_CLEANUP" != "true" ]; then
        cleanup
    fi
    
    echo ""
    log_success "🎉 Deployment completed successfully!"
    echo ""
    echo "📍 Application URLs:"
    echo "   Frontend: http://localhost:3000"
    echo "   Backend API: http://localhost:8000"
    echo "   API Docs: http://localhost:8000/docs"
    echo ""
    echo "📊 Monitor with: docker-compose -f $DOCKER_COMPOSE_FILE logs -f"
}

# Handle script interruption
trap 'log_error "Deployment interrupted"; exit 1' INT TERM

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-tests)
            SKIP_TESTS="true"
            shift
            ;;
        --skip-lint)
            SKIP_LINT="true"
            shift
            ;;
        --skip-typecheck)
            SKIP_TYPECHECK="true"
            shift
            ;;
        --skip-build)
            SKIP_BUILD="true"
            shift
            ;;
        --skip-cleanup)
            SKIP_CLEANUP="true"
            shift
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --skip-tests      Skip running backend tests"
            echo "  --skip-lint       Skip frontend linting"
            echo "  --skip-typecheck  Skip TypeScript type checking"
            echo "  --skip-build      Skip building Docker images"
            echo "  --skip-cleanup    Skip cleanup of old Docker images"
            echo "  --help           Show this help message"
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            log_info "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Run main function
main
