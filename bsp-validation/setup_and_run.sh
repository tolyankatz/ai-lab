#!/bin/bash
# =============================================================================
# BSP Validation Framework - Setup and Run Script
# =============================================================================
# This script:
# 1. Generates SSH keypair for authentication
# 2. Builds and starts the Docker mock target
# 3. Configures SSH access
# 4. Installs Python dependencies
# 5. Runs the smoke test suite
#
# Usage: ./setup_and_run.sh [options]
# Options:
#   --skip-docker    Skip Docker build/start (if already running)
#   --skip-deps      Skip Python dependency installation
#   --all-tests      Run all tests (not just smoke)
# =============================================================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Parse command line arguments
SKIP_DOCKER=false
SKIP_DEPS=false
RUN_ALL_TESTS=false

for arg in "$@"; do
    case $arg in
        --skip-docker)
            SKIP_DOCKER=true
            shift
            ;;
        --skip-deps)
            SKIP_DEPS=true
            shift
            ;;
        --all-tests)
            RUN_ALL_TESTS=true
            shift
            ;;
        *)
            ;;
    esac
done

# -----------------------------------------------------------------------------
# Helper Functions
# -----------------------------------------------------------------------------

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

# -----------------------------------------------------------------------------
# Step 1: Generate SSH Keypair
# -----------------------------------------------------------------------------

generate_ssh_keys() {
    log_info "Step 1: Generating SSH keypair..."
    
    mkdir -p keys
    
    if [ -f "keys/id_rsa" ]; then
        log_warning "SSH keys already exist in ./keys/"
    else
        ssh-keygen -t rsa -b 4096 -f keys/id_rsa -N "" -C "bsp-validation@localhost"
        log_success "SSH keypair generated in ./keys/"
    fi
    
    # Create authorized_keys file
    cp keys/id_rsa.pub keys/authorized_keys
    chmod 600 keys/authorized_keys
    chmod 600 keys/id_rsa
    chmod 644 keys/id_rsa.pub
    
    log_success "authorized_keys file created"
}

# -----------------------------------------------------------------------------
# Step 2: Build and Start Docker Container
# -----------------------------------------------------------------------------

setup_docker() {
    log_info "Step 2: Building and starting Docker container..."
    
    cd infrastructure
    
    # Build the Docker image
    log_info "Building Docker image (this may take a few minutes)..."
    docker-compose build
    
    # Stop any existing container
    docker-compose down 2>/dev/null || true
    
    # Start the container
    docker-compose up -d
    
    cd ..
    
    log_success "Docker container 'mock-target-01' started"
    
    # Wait for SSH to be ready
    log_info "Waiting for SSH to be ready..."
    sleep 3
    
    # Verify container is running
    if docker ps | grep -q "mock-target-01"; then
        log_success "Container is running"
    else
        log_error "Container failed to start"
        exit 1
    fi
}

# -----------------------------------------------------------------------------
# Step 3: Configure SSH Access (Copy public key)
# -----------------------------------------------------------------------------

configure_ssh_access() {
    log_info "Step 3: Configuring SSH access..."
    
    # The docker-compose mounts ./keys to ~/.ssh, but we need to ensure
    # permissions are correct inside the container
    
    docker exec mock-target-01 bash -c "
        chown -R testuser:testuser /home/testuser/.ssh
        chmod 700 /home/testuser/.ssh
        chmod 600 /home/testuser/.ssh/authorized_keys 2>/dev/null || true
    "
    
    log_success "SSH access configured"
    
    # Test SSH connection
    log_info "Testing SSH connection..."
    
    # Wait a bit more for SSH daemon
    sleep 2
    
    # Test connection (with strict host key checking disabled for localhost)
    if ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
           -i keys/id_rsa -p 2222 testuser@127.0.0.1 "echo 'SSH connection successful'" 2>/dev/null; then
        log_success "SSH connection test passed"
    else
        log_warning "SSH connection test failed - container may need more time to start"
        log_info "Waiting additional 5 seconds..."
        sleep 5
    fi
}

# -----------------------------------------------------------------------------
# Step 4: Install Python Dependencies
# -----------------------------------------------------------------------------

install_dependencies() {
    log_info "Step 4: Installing Python dependencies..."
    
    # Check if we're in a virtual environment
    if [ -z "$VIRTUAL_ENV" ]; then
        log_warning "No virtual environment detected. Consider using: python -m venv venv && source venv/bin/activate"
    fi
    
    pip install -r requirements.txt
    
    log_success "Python dependencies installed"
}

# -----------------------------------------------------------------------------
# Step 5: Run Tests
# -----------------------------------------------------------------------------

run_tests() {
    log_info "Step 5: Running tests..."
    
    # Create results directory
    mkdir -p results
    
    if [ "$RUN_ALL_TESTS" = true ]; then
        log_info "Running ALL tests..."
        pytest -v --inventory=inventory/local_lab.yaml
    else
        log_info "Running SMOKE tests..."
        pytest -v -m smoke --inventory=inventory/local_lab.yaml
    fi
    
    log_success "Tests completed"
}

# -----------------------------------------------------------------------------
# Main Execution
# -----------------------------------------------------------------------------

echo ""
echo "=========================================="
echo "  BSP Validation Framework Setup"
echo "=========================================="
echo ""

# Step 1: Generate SSH keys
generate_ssh_keys

# Step 2 & 3: Docker setup
if [ "$SKIP_DOCKER" = true ]; then
    log_warning "Skipping Docker setup (--skip-docker flag)"
else
    setup_docker
    configure_ssh_access
fi

# Step 4: Install dependencies
if [ "$SKIP_DEPS" = true ]; then
    log_warning "Skipping dependency installation (--skip-deps flag)"
else
    install_dependencies
fi

# Step 5: Run tests
run_tests

echo ""
echo "=========================================="
echo "  Setup Complete!"
echo "=========================================="
echo ""
echo "To run tests manually:"
echo "  pytest -v -m smoke --inventory=inventory/local_lab.yaml"
echo "  pytest -v -m regression --inventory=inventory/local_lab.yaml"
echo "  pytest -v --inventory=inventory/local_lab.yaml  # All tests"
echo ""
echo "To stop the Docker container:"
echo "  cd infrastructure && docker-compose down"
echo ""
