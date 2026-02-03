# BSP Validation Framework - User Guide

## Table of Contents

1. [Getting Started](#getting-started)
2. [Running Tests](#running-tests)
3. [Managing Targets](#managing-targets)
4. [Writing Custom Tests](#writing-custom-tests)
5. [Advanced Features](#advanced-features)
6. [Best Practices](#best-practices)
7. [Common Workflows](#common-workflows)

---

## Getting Started

### First Time Setup

After installation, verify the framework is ready:

```bash
# Navigate to project directory
cd bsp-validation

# Activate virtual environment (if used)
source venv/bin/activate

# Verify container is running
docker ps | grep mock-target-01

# Run a quick test
pytest tests/smoke/test_boot_and_connect.py::TestBootAndConnect::test_ssh_connectivity -v
```

If successful, you're ready to start testing!

---

## Running Tests

### Basic Test Execution

#### Run All Tests

```bash
pytest -v --inventory=inventory/local_lab.yaml
```

#### Run Specific Test Suite

```bash
# Smoke tests only
pytest -v -m smoke --inventory=inventory/local_lab.yaml

# Regression tests only
pytest -v -m regression --inventory=inventory/local_lab.yaml
```

#### Run Individual Test File

```bash
pytest -v tests/smoke/test_boot_and_connect.py
```

#### Run Specific Test Class or Method

```bash
# Specific class
pytest -v tests/smoke/test_boot_and_connect.py::TestBootAndConnect

# Specific test method
pytest -v tests/smoke/test_boot_and_connect.py::TestBootAndConnect::test_ssh_connectivity
```

### Command Line Options

| Option | Description | Example |
|--------|-------------|---------|
| `--inventory` | Path to inventory file | `--inventory=inventory/lab.yaml` |
| `--target-id` | Specific target to test | `--target-id=docker-mock-01` |
| `--skip-locking` | Disable resource locking | `--skip-locking` |
| `-v` | Verbose output | `-v` or `-vv` for more detail |
| `-m` | Run tests with specific marker | `-m smoke` or `-m regression` |
| `-k` | Run tests matching expression | `-k "ssh or network"` |
| `-x` | Stop on first failure | `-x` |
| `--maxfail=N` | Stop after N failures | `--maxfail=3` |

### Example Commands

```bash
# Run smoke tests on specific target
pytest -v -m smoke --inventory=inventory/local_lab.yaml --target-id=docker-mock-01

# Run tests matching "network" in name
pytest -v -k "network" --inventory=inventory/local_lab.yaml

# Run with detailed output, stop on first failure
pytest -vv -x --inventory=inventory/local_lab.yaml

# Run tests in parallel (requires pytest-xdist)
pytest -n auto -m smoke --inventory=inventory/local_lab.yaml
```

### Output and Logging

#### Console Output

By default, pytest displays:
- Test collection summary
- Live log output (configured in `pytest.ini`)
- Test results (PASSED/FAILED/SKIPPED)
- Final summary statistics

```
======================== test session starts ========================
collected 24 items

tests/smoke/test_boot_and_connect.py::test_ssh_connectivity PASSED [ 4%]
tests/smoke/test_boot_and_connect.py::test_hostname_matches PASSED [ 8%]
...
======================= 24 passed in 10.23s =======================
```

#### Log Files

Logs are saved to `results/test.log` (configured in `pytest.ini`):

```bash
# View recent logs
tail -f results/test.log

# Search logs for failures
grep FAILED results/test.log

# Filter by timestamp
grep "2026-02-03" results/test.log
```

#### Generate HTML Report

```bash
# Install pytest-html plugin
pip install pytest-html

# Run tests with HTML output
pytest --html=results/report.html --self-contained-html

# Open report
open results/report.html  # macOS
xdg-open results/report.html  # Linux
start results/report.html  # Windows
```

---

## Managing Targets

### Inventory File Structure

Inventory files define available test targets in YAML format.

**Location:** `inventory/*.yaml`

**Example:**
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
  
  - id: "rpi4-board-01"
    description: "Raspberry Pi 4 Model B"
    address: "192.168.1.100"
    port: 22
    user: "pi"
    key_file: "./keys/pi_rsa"
    tags: ["linux", "arm64", "raspberry", "production"]
    capabilities: ["ssh", "gpio", "i2c", "spi"]
```

### Adding a New Target

1. **Generate SSH key for the target:**
   ```bash
   ssh-keygen -t rsa -b 4096 -f keys/new_device_rsa -N ""
   ```

2. **Copy public key to target:**
   ```bash
   ssh-copy-id -i keys/new_device_rsa.pub user@device-ip
   ```

3. **Add target to inventory:**
   ```yaml
   - id: "new-device-01"
     description: "My New Device"
     address: "192.168.1.200"
     port: 22
     user: "root"
     key_file: "./keys/new_device_rsa"
     tags: ["linux", "production"]
     capabilities: ["ssh"]
   ```

4. **Test connection:**
   ```bash
   pytest -v -m smoke --target-id=new-device-01 --inventory=inventory/local_lab.yaml
   ```

### Target Selection

#### Automatic Selection (First Available)

```bash
pytest -v --inventory=inventory/local_lab.yaml
# Uses first target in inventory
```

#### Explicit Target

```bash
pytest -v --target-id=rpi4-board-01 --inventory=inventory/local_lab.yaml
```

#### Filter by Tags (Future Enhancement)

```python
# In conftest.py, extend target selection logic
def pytest_generate_tests(metafunc):
    if 'target' in metafunc.fixturenames:
        inventory = InventoryLoader('inventory/local_lab.yaml')
        targets = inventory.filter_by_tags(include_tags=['production'])
        metafunc.parametrize('target_info', targets, indirect=True)
```

---

## Writing Custom Tests

### Test Template

```python
"""
Custom Test Suite Description.

This module contains tests for [specific functionality].
"""

import pytest


@pytest.mark.smoke  # or @pytest.mark.regression
class TestMyFeature:
    """Tests for my custom feature."""

    def test_basic_functionality(self, host):
        """
        Test basic functionality.
        
        This test verifies [specific behavior].
        """
        # Execute command on target
        result = host.run("command to execute")
        
        # Assert exit code
        assert result.rc == 0, f"Command failed: {result.stderr}"
        
        # Assert output contains expected text
        assert "expected text" in result.stdout, (
            f"Output missing expected text: {result.stdout}"
        )
    
    def test_file_exists(self, host):
        """Test that a specific file exists."""
        file_path = "/path/to/file"
        file_obj = host.file(file_path)
        
        assert file_obj.exists, f"File not found: {file_path}"
        assert file_obj.is_file, f"Not a file: {file_path}"
    
    def test_service_running(self, host):
        """Test that a service is running."""
        service = host.service("sshd")
        
        assert service.is_running, "Service is not running"
        assert service.is_enabled, "Service is not enabled"
    
    def test_package_installed(self, host):
        """Test that a package is installed."""
        package = host.package("stress-ng")
        
        assert package.is_installed, "Package not installed"
```

### Available Testinfra Modules

The `host` fixture provides access to various Testinfra modules:

| Module | Usage | Example |
|--------|-------|---------|
| `host.run()` | Execute command | `host.run("ls -la")` |
| `host.file()` | File operations | `host.file("/etc/hosts")` |
| `host.package()` | Package queries | `host.package("vim")` |
| `host.service()` | Service status | `host.service("sshd")` |
| `host.user()` | User info | `host.user("testuser")` |
| `host.group()` | Group info | `host.group("sudo")` |
| `host.process()` | Process info | `host.process.get(comm="sshd")` |
| `host.socket()` | Socket info | `host.socket("tcp://22")` |

### Command Execution Examples

```python
# Simple command
result = host.run("whoami")
assert result.stdout.strip() == "testuser"

# Command with sudo
result = host.run("sudo cat /etc/shadow")
assert result.rc == 0

# Command with environment variables
result = host.run("MY_VAR=value env | grep MY_VAR")
assert "MY_VAR=value" in result.stdout

# Multi-line command
result = host.run("""
    if [ -f /etc/os-release ]; then
        cat /etc/os-release
    fi
""")

# Check exit code
result = host.run("false")
assert result.rc != 0, "Command should have failed"
```

### File Operation Examples

```python
# Check file exists
f = host.file("/etc/passwd")
assert f.exists
assert f.is_file

# Check file permissions
assert f.mode == 0o644

# Check file owner
assert f.user == "root"
assert f.group == "root"

# Check file content
assert f.contains("root:x:0:0")

# Check directory
d = host.file("/var/log")
assert d.exists
assert d.is_directory

# Check symlink
link = host.file("/usr/bin/python3")
assert link.is_symlink
```

### Creating Test Files

1. **Create test file:**
   ```bash
   # tests/custom/test_my_feature.py
   mkdir -p tests/custom
   touch tests/custom/__init__.py
   touch tests/custom/test_my_feature.py
   ```

2. **Add tests (see template above)**

3. **Run new tests:**
   ```bash
   pytest -v tests/custom/test_my_feature.py
   ```

---

## Advanced Features

### Resource Locking

Resource locking prevents concurrent access to shared hardware.

#### Enable Locking (Default)

```bash
# Locking is enabled by default
pytest -v --inventory=inventory/local_lab.yaml
```

If target is locked, test will be **SKIPPED** with message:
```
SKIPPED [1] Target 'device-01' is locked by user123 since 2026-02-03T14:00:00
```

#### Disable Locking (Development)

```bash
# For single-user development
pytest -v --inventory=inventory/local_lab.yaml --skip-locking
```

#### Check Lock Status

```python
from framework.core import ResourceManager

rm = ResourceManager("locks")

# Check if locked
if rm.is_locked("docker-mock-01"):
    info = rm.get_lock_info("docker-mock-01")
    print(f"Locked by {info.user} at {info.timestamp}")

# List all locks
for lock in rm.list_locks():
    print(f"{lock.target_id}: {lock.user} @ {lock.timestamp}")

# Clean up stale locks (older than 24 hours)
removed = rm.cleanup_stale_locks(max_age_hours=24)
print(f"Removed {removed} stale locks")
```

### Parallel Test Execution

Run tests in parallel using `pytest-xdist`:

```bash
# Auto-detect number of CPUs
pytest -n auto -m smoke --inventory=inventory/local_lab.yaml

# Specific number of workers
pytest -n 4 --inventory=inventory/local_lab.yaml

# Parallel with load distribution
pytest -n 4 --dist loadscope --inventory=inventory/local_lab.yaml
```

**Note:** Resource locking prevents conflicts when multiple workers access same target.

### Test Coverage

Measure code coverage using `pytest-cov`:

```bash
# Run with coverage
pytest --cov=framework --cov-report=html

# Open coverage report
open htmlcov/index.html
```

### Custom Markers

Add custom markers for specialized test categorization:

**In `pytest.ini`:**
```ini
[pytest]
markers =
    smoke: Quick sanity checks
    regression: Deep functional tests
    hardware: Hardware-specific tests
    slow: Tests that take > 10 seconds
    network: Tests requiring network access
```

**In tests:**
```python
@pytest.mark.hardware
@pytest.mark.slow
def test_gpio_functionality(host):
    # Hardware GPIO test
    pass
```

**Run custom marker:**
```bash
pytest -v -m hardware
pytest -v -m "hardware and not slow"
```

---

## Best Practices

### Test Design

✅ **DO:**
- Write atomic tests (test one thing)
- Use descriptive test names
- Add docstrings explaining what's tested
- Check exit codes and output
- Clean up any test artifacts

❌ **DON'T:**
- Make tests dependent on execution order
- Hardcode IP addresses or paths (use inventory)
- Leave processes running after tests
- Modify system state without cleanup

### Example Good Test

```python
def test_disk_usage_under_threshold(self, host):
    """
    Verify root partition disk usage is below 90%.
    
    High disk usage can cause system instability and test failures.
    This test ensures adequate free space is available.
    """
    result = host.run("df -h / | tail -1 | awk '{print $5}' | sed 's/%//'")
    assert result.rc == 0, f"Failed to check disk usage: {result.stderr}"
    
    try:
        usage = int(result.stdout.strip())
    except ValueError:
        pytest.fail(f"Could not parse disk usage: {result.stdout}")
    
    assert usage < 90, (
        f"Root partition at {usage}% capacity (threshold: 90%)"
    )
```

### Error Handling

```python
def test_with_error_handling(self, host):
    """Test with comprehensive error handling."""
    
    # Check prerequisite
    if not host.file("/usr/bin/stress-ng").exists:
        pytest.skip("stress-ng not installed")
    
    # Run command with timeout (if using subprocess)
    result = host.run("timeout 30 stress-ng --cpu 2 --timeout 5s")
    
    # Check for specific errors
    if result.rc == 124:  # timeout exit code
        pytest.fail("Command timed out after 30 seconds")
    elif result.rc != 0:
        pytest.fail(
            f"Command failed with exit code {result.rc}. "
            f"stderr: {result.stderr}"
        )
    
    # Verify expected output
    assert result.stdout, "No output from command"
```

### Test Organization

```
tests/
├── smoke/              # < 2 seconds each
│   └── test_boot_and_connect.py
├── regression/         # < 10 seconds each
│   └── test_system_performance.py
├── stress/             # > 10 seconds
│   └── test_long_running.py
└── hardware/           # Hardware-specific
    ├── test_gpio.py
    ├── test_i2c.py
    └── test_spi.py
```

---

## Common Workflows

### Workflow 1: Daily Development Testing

```bash
# 1. Start container
cd infrastructure && docker-compose up -d && cd ..

# 2. Run smoke tests (quick validation)
pytest -v -m smoke --skip-locking

# 3. If smoke passes, run full suite
pytest -v --skip-locking

# 4. Stop container when done
cd infrastructure && docker-compose down && cd ..
```

### Workflow 2: CI/CD Pipeline

```bash
#!/bin/bash
# ci_test.sh

set -e

# Setup
pip install -r requirements.txt
cd infrastructure && docker-compose up -d && cd ..
sleep 10

# Test
pytest -v --inventory=inventory/local_lab.yaml \
       --skip-locking \
       --junitxml=results/junit.xml \
       --html=results/report.html \
       --self-contained-html

# Cleanup
cd infrastructure && docker-compose down
```

### Workflow 3: Hardware Lab Testing

```bash
# 1. Check available targets
pytest --collect-only --inventory=inventory/hardware_lab.yaml

# 2. Test specific board
pytest -v --target-id=rpi4-board-01 \
       --inventory=inventory/hardware_lab.yaml \
       -m smoke

# 3. Test all boards in parallel
pytest -v --inventory=inventory/hardware_lab.yaml \
       -n auto \
       -m regression
```

### Workflow 4: Creating New Test Suite

```bash
# 1. Create test directory
mkdir -p tests/myfeature
touch tests/myfeature/__init__.py

# 2. Create test file from template
cat > tests/myfeature/test_myfeature.py << 'EOF'
import pytest

@pytest.mark.regression
class TestMyFeature:
    def test_basic(self, host):
        result = host.run("echo test")
        assert result.rc == 0
EOF

# 3. Run new test
pytest -v tests/myfeature/

# 4. Add to specific suite marker
pytest -v -m regression  # Will include myfeature tests
```

---

## Tips and Tricks

### Quick Commands

```bash
# Collect tests without running
pytest --collect-only

# Run last failed tests only
pytest --lf

# Run until first failure
pytest -x

# Drop into debugger on failure
pytest --pdb

# Increase verbosity
pytest -vv

# Show local variables on failure
pytest -l

# Quiet mode (minimal output)
pytest -q
```

### SSH Debugging

```bash
# Manual SSH connection
ssh -i keys/id_rsa -p 2222 testuser@127.0.0.1

# SSH with verbose output
ssh -vvv -i keys/id_rsa -p 2222 testuser@127.0.0.1

# Check SSH logs in container
docker logs mock-target-01 | grep sshd
```

### Docker Debugging

```bash
# Enter running container
docker exec -it mock-target-01 bash

# Check container resource usage
docker stats mock-target-01

# View container processes
docker top mock-target-01

# Inspect container configuration
docker inspect mock-target-01
```

---

## Next Steps

- Explore [Test Structure](4-TestStructure.md) for detailed test organization
- Review [Technologies Used](5-Technologies.md) to understand the stack
- Check [Architecture](1-Architecture.md) for system design details
- Consult [Changes Required](6-ChangesRequired.md) for integration needs

Happy Testing! 🚀
