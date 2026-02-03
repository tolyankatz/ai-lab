# BSP Validation Framework - Installation Guide

## Prerequisites

Before installing the BSP Validation Framework, ensure you have the following software installed on your system:

### Required Software

| Software | Minimum Version | Purpose |
|----------|----------------|---------|
| **Python** | 3.8+ | Framework runtime |
| **Docker** | 20.10+ | Mock target containers |
| **Docker Compose** | 2.0+ | Container orchestration |
| **Git** | 2.30+ | Repository management |
| **SSH Client** | OpenSSH 7.0+ | Key generation and testing |

### Operating System Support

- ✅ **Linux** (Ubuntu 20.04+, Debian 11+, RHEL 8+, Fedora 35+)
- ✅ **macOS** (11.0 Big Sur or later)
- ✅ **Windows** (10/11 with WSL2 or native Docker Desktop)

---

## Installation Methods

### Method 1: Quick Start (Automated Setup)

This method uses the provided setup script to automate the entire installation process.

#### For Linux/macOS

```bash
# 1. Clone the repository
git clone https://github.com/your-org/bsp-validation.git
cd bsp-validation

# 2. Make setup script executable
chmod +x setup_and_run.sh

# 3. Run the automated setup
./setup_and_run.sh
```

The script will:
- Generate SSH keys
- Build Docker images
- Install Python dependencies
- Start the mock target
- Run smoke tests

#### For Windows (PowerShell)

```powershell
# 1. Clone the repository
git clone https://github.com/your-org/bsp-validation.git
cd bsp-validation

# 2. Follow Manual Setup (see below)
# Windows users should use the manual installation method
```

---

### Method 2: Manual Installation (Step-by-Step)

For users who prefer manual control or need to troubleshoot issues.

#### Step 1: Clone the Repository

```bash
git clone https://github.com/your-org/bsp-validation.git
cd bsp-validation
```

#### Step 2: Set Up Python Environment

**Option A: Using Virtual Environment (Recommended)**

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# Linux/macOS:
source venv/bin/activate

# Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# Windows (CMD):
.\venv\Scripts\activate.bat
```

**Option B: Using System Python**

```bash
# Ensure Python 3.8+ is installed
python3 --version
```

#### Step 3: Install Python Dependencies

```bash
# Install all required packages
pip install -r requirements.txt

# Verify installation
pip list | grep pytest
```

**Expected packages:**
```
pytest                 9.0.2
pytest-testinfra       10.2.2
paramiko               4.0.0
PyYAML                 6.0.3
pytest-sugar           1.1.1
pytest-cov             7.0.0
pytest-xdist           3.8.0
```

#### Step 4: Generate SSH Keys

```bash
# Create keys directory
mkdir -p keys

# Generate RSA key pair (4096-bit)
ssh-keygen -t rsa -b 4096 -f keys/id_rsa -N "" -C "bsp-validation@localhost"

# Create authorized_keys file
cp keys/id_rsa.pub keys/authorized_keys

# Set correct permissions (Linux/macOS)
chmod 700 keys
chmod 600 keys/id_rsa
chmod 644 keys/id_rsa.pub
chmod 600 keys/authorized_keys
```

**Windows Notes:**
- SSH keys work natively on Windows 10+
- Use `ssh-keygen` from PowerShell or Git Bash
- File permissions are handled automatically by Windows

#### Step 5: Build and Start Docker Container

```bash
# Navigate to infrastructure directory
cd infrastructure

# Build the Docker image
docker-compose build

# Start the container in detached mode
docker-compose up -d

# Verify container is running
docker ps --filter "name=mock-target-01"

# Return to project root
cd ..
```

**Expected output:**
```
NAMES            STATUS         PORTS
mock-target-01   Up X seconds   0.0.0.0:2222->22/tcp
```

#### Step 6: Verify Installation

```bash
# Wait for SSH to initialize (5 seconds)
sleep 5

# Test SSH connection (Linux/macOS)
ssh -o StrictHostKeyChecking=no \
    -o UserKnownHostsFile=/dev/null \
    -i keys/id_rsa \
    -p 2222 \
    testuser@127.0.0.1 "echo 'SSH connection successful'"

# Windows (PowerShell)
ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -i keys/id_rsa -p 2222 testuser@127.0.0.1 "echo 'SSH connection successful'"
```

**Expected output:**
```
Warning: Permanently added '[127.0.0.1]:2222' (ED25519) to the list of known hosts.
SSH connection successful
```

#### Step 7: Run Test Suite

```bash
# Run smoke tests
pytest -v -m smoke --inventory=inventory/local_lab.yaml --skip-locking

# Run all tests
pytest -v --inventory=inventory/local_lab.yaml --skip-locking
```

**Expected results:**
```
======================== 24 passed, 1 warning in ~10s ========================
```

---

## Installation Verification Checklist

After installation, verify each component:

- [ ] **Python Environment**
  ```bash
  python3 --version  # Should be 3.8+
  pip list | grep pytest  # Should show pytest packages
  ```

- [ ] **Docker Container**
  ```bash
  docker ps | grep mock-target-01  # Should show running container
  ```

- [ ] **SSH Keys**
  ```bash
  ls -la keys/  # Should show id_rsa, id_rsa.pub, authorized_keys
  ```

- [ ] **SSH Connection**
  ```bash
  ssh -i keys/id_rsa -p 2222 testuser@127.0.0.1 "whoami"  # Should return: testuser
  ```

- [ ] **Framework Imports**
  ```bash
  python3 -c "from framework.core import ResourceManager, InventoryLoader; print('OK')"
  ```

- [ ] **Test Execution**
  ```bash
  pytest --collect-only  # Should discover 24 tests
  ```

---

## Configuration

### Inventory Configuration

Edit `inventory/local_lab.yaml` to add or modify targets:

```yaml
targets:
  - id: "docker-mock-01"
    description: "Local Docker mock device"
    address: "127.0.0.1"
    port: 2222
    user: "testuser"
    key_file: "./keys/id_rsa"
    tags: ["linux", "mock", "x86"]
    capabilities: ["ssh", "stress-ng", "iperf3", "sudo"]
```

### Pytest Configuration

The `pytest.ini` file is pre-configured with:
- Test markers (smoke, regression, stress)
- Logging settings
- Test discovery patterns

**To customize:**
```ini
[pytest]
# Add custom markers
markers =
    smoke: Quick sanity checks
    regression: Deep functional tests
    hardware: Hardware-specific tests  # Add your own

# Adjust logging level
log_cli_level = DEBUG  # Change from INFO to DEBUG for more details
```

---

## Directory Structure After Installation

```
bsp-validation/
├── framework/                 # Framework core
│   ├── core/
│   │   ├── __init__.py
│   │   ├── locking.py
│   │   └── inventory_loader.py
│   └── fixtures/
│       ├── __init__.py
│       └── conftest.py
├── infrastructure/            # Docker configuration
│   ├── Dockerfile.mock-device
│   └── docker-compose.yml
├── inventory/                 # Target definitions
│   └── local_lab.yaml
├── tests/                     # Test suites
│   ├── conftest.py
│   ├── smoke/
│   │   └── test_boot_and_connect.py
│   └── regression/
│       └── test_system_performance.py
├── keys/                      # SSH keys (generated)
│   ├── id_rsa
│   ├── id_rsa.pub
│   └── authorized_keys
├── locks/                     # Resource locks (runtime)
├── results/                   # Test logs
├── venv/                      # Virtual environment (if used)
├── requirements.txt
├── pytest.ini
├── setup_and_run.sh
└── README.md
```

---

## Troubleshooting

### Issue: Docker Build Fails

**Symptoms:**
```
ERROR: failed to solve: process "/bin/sh ..." did not complete successfully
```

**Solutions:**
1. **Check Docker daemon:**
   ```bash
   docker info  # Should show server info
   ```

2. **Clear Docker cache:**
   ```bash
   docker system prune -a
   cd infrastructure
   docker-compose build --no-cache
   ```

3. **Check internet connection:**
   ```bash
   ping archive.ubuntu.com
   ```

---

### Issue: SSH Connection Refused

**Symptoms:**
```
Connection refused
ssh: connect to host 127.0.0.1 port 2222: Connection refused
```

**Solutions:**
1. **Verify container is running:**
   ```bash
   docker ps | grep mock-target-01
   ```

2. **Check container logs:**
   ```bash
   docker logs mock-target-01
   ```

3. **Restart container:**
   ```bash
   cd infrastructure
   docker-compose down
   docker-compose up -d
   sleep 5  # Wait for SSH to start
   ```

4. **Check port is not in use:**
   ```bash
   # Linux/macOS
   netstat -tuln | grep 2222
   
   # Windows
   netstat -ano | findstr :2222
   ```

---

### Issue: Permission Denied (SSH Key)

**Symptoms:**
```
Permission denied (publickey)
```

**Solutions:**
1. **Check key permissions:**
   ```bash
   chmod 600 keys/id_rsa
   chmod 644 keys/id_rsa.pub
   ```

2. **Verify authorized_keys in container:**
   ```bash
   docker exec mock-target-01 cat /home/testuser/.ssh/authorized_keys
   ```

3. **Recreate authorized_keys:**
   ```bash
   docker exec mock-target-01 bash -c "chmod 700 /home/testuser/.ssh && chmod 600 /home/testuser/.ssh/authorized_keys"
   ```

---

### Issue: Python Module Not Found

**Symptoms:**
```
ModuleNotFoundError: No module named 'yaml'
```

**Solutions:**
1. **Verify virtual environment is activated:**
   ```bash
   which python3  # Should point to venv/bin/python3
   ```

2. **Reinstall dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

---

### Issue: Pytest Tests Not Discovered

**Symptoms:**
```
collected 0 items
```

**Solutions:**
1. **Check current directory:**
   ```bash
   pwd  # Should be in project root
   ls pytest.ini  # Should exist
   ```

2. **Verify test files:**
   ```bash
   find tests -name "test_*.py"
   ```

3. **Check pytest configuration:**
   ```bash
   pytest --collect-only --verbose
   ```

---

## Advanced Installation

### Installing on Physical Hardware Test Lab

For production use with real hardware:

1. **Server Setup:**
   ```bash
   # Install on dedicated test server
   sudo apt-get update
   sudo apt-get install -y python3 python3-pip git
   
   git clone <repository>
   cd bsp-validation
   pip3 install -r requirements.txt
   ```

2. **Configure Hardware Inventory:**
   ```yaml
   # inventory/hardware_lab.yaml
   targets:
     - id: "board-rpi4-01"
       address: "192.168.1.100"
       port: 22
       user: "pi"
       key_file: "./keys/pi_rsa"
       tags: ["linux", "arm64", "raspberry"]
   ```

3. **Generate Keys for Each Board:**
   ```bash
   ssh-keygen -t rsa -b 4096 -f keys/pi_rsa -N ""
   ssh-copy-id -i keys/pi_rsa.pub pi@192.168.1.100
   ```

---

### CI/CD Integration

#### Jenkins Pipeline

```groovy
pipeline {
    agent any
    
    stages {
        stage('Setup') {
            steps {
                sh 'pip3 install -r requirements.txt'
                sh 'cd infrastructure && docker-compose up -d'
                sh 'sleep 10'
            }
        }
        
        stage('Test') {
            steps {
                sh 'pytest -v --inventory=inventory/local_lab.yaml --skip-locking --junitxml=results/junit.xml'
            }
        }
        
        stage('Cleanup') {
            steps {
                sh 'cd infrastructure && docker-compose down'
            }
        }
    }
    
    post {
        always {
            junit 'results/junit.xml'
        }
    }
}
```

#### GitLab CI

```yaml
# .gitlab-ci.yml
stages:
  - setup
  - test
  - cleanup

setup:
  stage: setup
  script:
    - pip install -r requirements.txt
    - cd infrastructure && docker-compose up -d
    - sleep 10

test:
  stage: test
  script:
    - pytest -v --inventory=inventory/local_lab.yaml --skip-locking --junitxml=junit.xml
  artifacts:
    reports:
      junit: junit.xml

cleanup:
  stage: cleanup
  script:
    - cd infrastructure && docker-compose down
  when: always
```

---

## Uninstallation

To remove the BSP Validation Framework:

```bash
# Stop and remove Docker containers
cd infrastructure
docker-compose down
docker rmi infrastructure-mock-target-01

# Deactivate virtual environment (if used)
deactivate

# Remove project directory
cd ../..
rm -rf bsp-validation

# Remove Docker network
docker network rm bsp-validation-network
```

---

## Next Steps

After successful installation:

1. ✅ Read the [User Guide](2-UserGuide.md) to learn how to use the framework
2. ✅ Review [Test Structure](4-TestStructure.md) to understand test organization
3. ✅ Explore [Technologies Used](5-Technologies.md) for technical details
4. ✅ Add your own hardware targets to the inventory
5. ✅ Create custom test suites for your specific BSP validation needs

---

## Support

For installation issues:
1. Check the [Architecture](1-Architecture.md) documentation
2. Review this troubleshooting section
3. Open an issue on GitHub
4. Contact the development team

Installation complete! 🎉
