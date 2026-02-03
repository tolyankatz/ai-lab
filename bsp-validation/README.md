# Omni-Target BSP Validation Framework

A scalable, agentless BSP (Board Support Package) validation framework using **Pytest** and **Testinfra** to execute validation logic over SSH against remote targets.

## Overview

This framework provides a Proof-of-Concept (MVP) for testing embedded Linux devices. For local development, it uses a **Docker container** to simulate a remote device (Device Under Test), allowing you to run the full validation suite on a single machine.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Test Host (Local)                        │
│  ┌─────────────────┐    ┌─────────────────┐    ┌──────────────┐ │
│  │   Pytest +      │    │   Framework     │    │   Inventory  │ │
│  │   Testinfra     │◄───│   (Fixtures,    │◄───│   (YAML)     │ │
│  │                 │    │   Locking)      │    │              │ │
│  └────────┬────────┘    └─────────────────┘    └──────────────┘ │
│           │                                                      │
│           │ SSH (Paramiko)                                       │
│           ▼                                                      │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │              Docker Container (mock-target-01)               ││
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌────────────────┐  ││
│  │  │  SSHD   │  │stress-ng│  │ iperf3  │  │ System Tools   │  ││
│  │  └─────────┘  └─────────┘  └─────────┘  └────────────────┘  ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

## Prerequisites

- Docker & Docker Compose
- Python 3.8+
- Git
- SSH client (for key generation)

## Project Structure

```
bsp-validation/
├── infrastructure/
│   ├── Dockerfile.mock-device    # Mock embedded device
│   └── docker-compose.yml        # Container orchestration
├── inventory/
│   └── local_lab.yaml            # Target definitions
├── framework/
│   ├── core/
│   │   ├── locking.py            # File-based resource locking
│   │   └── inventory_loader.py   # YAML inventory parser
│   └── fixtures/
│       └── conftest.py           # Pytest fixtures
├── tests/
│   ├── smoke/
│   │   └── test_boot_and_connect.py
│   └── regression/
│       └── test_system_performance.py
├── keys/                          # SSH keys (generated)
├── locks/                         # Resource locks (runtime)
├── results/                       # Test output logs
├── requirements.txt
├── pytest.ini
├── setup_and_run.sh
└── README.md
```

## Quick Start

### Option 1: Automated Setup (Linux/macOS)

```bash
# Clone and navigate to project
cd bsp-validation

# Make script executable and run
chmod +x setup_and_run.sh
./setup_and_run.sh
```

### Option 2: Manual Setup

```bash
# 1. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# or: .\venv\Scripts\activate  # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate SSH keys
mkdir -p keys
ssh-keygen -t rsa -b 4096 -f keys/id_rsa -N ""
cp keys/id_rsa.pub keys/authorized_keys

# 4. Start Docker container
cd infrastructure
docker-compose build
docker-compose up -d
cd ..

# 5. Run tests
pytest -v -m smoke --inventory=inventory/local_lab.yaml
```

## Running Tests

### Smoke Tests (Quick Sanity Checks)
```bash
pytest -v -m smoke --inventory=inventory/local_lab.yaml
```

### Regression Tests (Performance & Stress)
```bash
pytest -v -m regression --inventory=inventory/local_lab.yaml
```

### All Tests
```bash
pytest -v --inventory=inventory/local_lab.yaml
```

### With Specific Target
```bash
pytest -v -m smoke --inventory=inventory/local_lab.yaml --target-id=docker-mock-01
```

### Skip Resource Locking (Development)
```bash
pytest -v -m smoke --inventory=inventory/local_lab.yaml --skip-locking
```

## Test Markers

| Marker | Description |
|--------|-------------|
| `@pytest.mark.smoke` | Quick sanity checks (connectivity, identity, privileges) |
| `@pytest.mark.regression` | Deep functional tests (stress, monitoring, network) |
| `@pytest.mark.stress` | Long-running stress tests |

## Resource Locking

The framework implements advisory file locking to prevent concurrent access to shared targets:

- Locks are stored in `locks/{target_id}.lock`
- Each lock contains: user, hostname, timestamp, PID
- Locks are automatically acquired/released by the `target` fixture
- Use `--skip-locking` flag for single-user development

## Adding New Targets

Edit `inventory/local_lab.yaml`:

```yaml
targets:
  - id: "my-new-device"
    address: "192.168.1.100"
    port: 22
    user: "root"
    key_file: "./keys/device_rsa"
    tags: ["linux", "arm64", "production"]
    capabilities: ["ssh", "gpio"]
```

## Extending the Framework

### Adding New Tests

1. Create a new test file in the appropriate suite directory
2. Use the `host` fixture for SSH operations
3. Mark tests with appropriate markers

```python
import pytest

@pytest.mark.smoke
def test_my_check(host):
    result = host.run("echo 'hello'")
    assert result.rc == 0
```

### Custom Fixtures

Add fixtures to `framework/fixtures/conftest.py` or create module-specific `conftest.py` files.

## Troubleshooting

### SSH Connection Refused
```bash
# Check if container is running
docker ps | grep mock-target-01

# Check SSH logs in container
docker logs mock-target-01

# Verify SSH key permissions
chmod 600 keys/id_rsa
```

### Container Won't Start
```bash
# Check for port conflicts
netstat -tlnp | grep 2222

# Rebuild container
cd infrastructure
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

## License

MIT License - See LICENSE file for details.
