# BSP Validation Framework - Architecture

## Overview

The BSP Validation Framework is a scalable, agentless testing solution designed to validate Board Support Packages (BSP) for embedded Linux devices. The framework enables automated testing of remote hardware targets over SSH without requiring test agents to be installed on the target devices.

## Architectural Principles

### 1. Agentless Design
- **No test agents** installed on target devices
- Only requires SSH server and standard shell utilities (bash/busybox)
- Tests the product "as shipped" without modifications
- Reduces attack surface and maintenance overhead

### 2. Declarative Configuration
- YAML-based inventory for target definitions
- Easy to add, remove, or modify targets
- Support for tags and capabilities for flexible filtering

### 3. Resource Management
- File-based advisory locking prevents concurrent access
- Multi-user and CI/CD friendly
- Automatic cleanup of stale locks

### 4. Modularity
- Clear separation between framework core, fixtures, and tests
- Easy to extend with new test suites
- Reusable components across different projects

---

## System Architecture

### High-Level Components

```
┌──────────────────────────────────────────────────────────────────────┐
│                          Test Controller (Host)                       │
│                                                                       │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────┐ │
│  │   Pytest    │  │  Framework   │  │  Inventory   │  │  Locks   │ │
│  │   Engine    │◄─┤  Core        │◄─┤  Loader      │  │  Manager │ │
│  └──────┬──────┘  └──────────────┘  └──────────────┘  └──────────┘ │
│         │                                                            │
│         │ Testinfra + Paramiko                                       │
│         ▼                                                            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    SSH Transport Layer                       │   │
│  └──────────────────────────────┬───────────────────────────────┘   │
└─────────────────────────────────┼───────────────────────────────────┘
                                  │
                         Network (SSH Port 22/2222)
                                  │
                ┌─────────────────┼─────────────────┐
                │                 ▼                 │
                │    ┌───────────────────────┐     │
                │    │   Target Device(s)    │     │
                │    │   - SSHD Server       │     │
                │    │   - Shell (bash)      │     │
                │    │   - System Utilities  │     │
                │    └───────────────────────┘     │
                │                                  │
                │  Docker / Physical Hardware /    │
                │  VM / Cloud Instance             │
                └──────────────────────────────────┘
```

---

## Component Architecture

### 1. Framework Core (`framework/core/`)

#### Resource Manager (`locking.py`)
```
┌─────────────────────────────────────────┐
│         ResourceManager                 │
├─────────────────────────────────────────┤
│ + acquire_lock(target_id) → bool        │
│ + release_lock(target_id) → bool        │
│ + is_locked(target_id) → bool           │
│ + get_lock_info(target_id) → LockInfo   │
│ + list_locks() → list[LockInfo]         │
│ + cleanup_stale_locks(hours) → int      │
└─────────────────────────────────────────┘
                  │
                  ▼
         ┌─────────────────┐
         │   locks/ dir    │
         │  {target}.lock  │
         │  (JSON files)   │
         └─────────────────┘
```

**Lock File Format:**
```json
{
  "target_id": "docker-mock-01",
  "user": "developer",
  "hostname": "workstation",
  "timestamp": "2026-02-03T14:00:00",
  "pid": 12345
}
```

#### Inventory Loader (`inventory_loader.py`)
```
┌─────────────────────────────────────────┐
│        InventoryLoader                  │
├─────────────────────────────────────────┤
│ + get_target(id) → Target               │
│ + get_first_target() → Target           │
│ + filter_by_tags([tags]) → [Target]    │
│ + filter_by_capability(cap) → [Target] │
│ + list_all_tags() → [str]               │
└─────────────────────────────────────────┘
                  │
                  ▼
         ┌─────────────────┐
         │  inventory/     │
         │  *.yaml files   │
         └─────────────────┘
```

**Target Data Model:**
```python
@dataclass
class Target:
    id: str                    # Unique identifier
    address: str               # IP or hostname
    port: int                  # SSH port
    user: str                  # SSH username
    key_file: str              # Path to private key
    tags: List[str]            # Filtering tags
    description: str           # Human description
    capabilities: List[str]    # Available features
```

---

### 2. Pytest Fixtures (`framework/fixtures/`)

#### Fixture Hierarchy
```
Session Scope (once per test run):
    ├── inventory_path          # CLI argument
    ├── inventory               # InventoryLoader instance
    ├── resource_manager        # ResourceManager instance
    ├── target_info             # Selected Target object
    └── target                  # Testinfra connection
         └── Locks acquired here
         └── SSH connection established
         └── Locks released on teardown

Function Scope (per test):
    └── host                    # Alias to target
```

#### Fixture Workflow
```
Test Run Start
      │
      ▼
pytest_configure()
    - Register markers
      │
      ▼
pytest_addoption()
    - Add CLI options
      │
      ▼
inventory fixture
    - Load YAML inventory
      │
      ▼
target_info fixture
    - Select target by ID or first
      │
      ▼
target fixture (CRITICAL)
    │
    ├─► Acquire Lock?
    │     ├─ Locked? → Skip Test
    │     └─ Available → Proceed
    │
    ├─► Validate SSH Key
    │
    ├─► Create Testinfra Connection
    │     └─ Backend: paramiko://user@host:port
    │
    ├─► Test Connection
    │     └─ Run: echo 'test'
    │
    ├─► YIELD to Tests ◄──────────┐
    │                             │
    └─► Teardown:               Tests Execute Here
          └─ Release Lock
```

---

### 3. Test Suites (`tests/`)

#### Test Organization
```
tests/
├── conftest.py              # Imports framework fixtures
├── smoke/                   # Quick sanity checks
│   ├── __init__.py
│   └── test_boot_and_connect.py
│       ├── TestBootAndConnect
│       │   ├── test_ssh_connectivity
│       │   ├── test_hostname_matches_expected
│       │   ├── test_user_has_sudo_capabilities
│       │   └── ...
│       └── TestSystemIdentity
│           ├── test_os_is_linux
│           └── test_architecture
│
└── regression/              # Deep validation
    ├── __init__.py
    └── test_system_performance.py
        ├── TestLoadSimulation
        ├── TestSystemMonitoring
        ├── TestNetworkConfiguration
        └── TestCriticalServices
```

#### Test Execution Flow
```
Pytest Collection Phase
      │
      ├─► Discover test files (test_*.py)
      ├─► Import conftest.py (fixtures loaded)
      ├─► Apply markers (@pytest.mark.smoke)
      └─► Sort: Smoke tests first
      │
      ▼
Setup Phase
      │
      ├─► Session-scoped fixtures created
      │     └─ target fixture → SSH connection
      │
      ▼
Test Execution
      │
      ├─► For each test:
      │     ├─ host fixture → target connection
      │     ├─ Execute: host.run("command")
      │     ├─ Assert results
      │     └─ Collect output/logs
      │
      ▼
Teardown Phase
      │
      └─► Release locks
          └─ Close SSH connections
```

---

## Data Flow

### Test Execution Data Flow
```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│ Inventory│───▶│  Target  │───▶│   Lock   │───▶│   SSH    │───▶│  Test    │
│   YAML   │    │  Object  │    │ Manager  │    │Connection│    │ Execution│
└──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘
                      │                                                │
                      │                                                │
                      ▼                                                ▼
                 Filter by                                      host.run(cmd)
                 tags/caps                                            │
                                                                      ▼
                                                              ┌──────────────┐
                                                              │   Target     │
                                                              │   Device     │
                                                              │   (SSH)      │
                                                              └──────────────┘
                                                                      │
                                                                      ▼
                                                              stdout/stderr
                                                                      │
                                                                      ▼
                                                              ┌──────────────┐
                                                              │  Assertions  │
                                                              │  & Reporting │
                                                              └──────────────┘
```

---

## Concurrency Model

### File-Based Locking Strategy
```
Multiple Test Runners (CI Jobs / Developers)
         │
         ├─► Runner 1 ────┐
         ├─► Runner 2 ────┤
         └─► Runner 3 ────┤
                          │
                          ▼
               ┌──────────────────┐
               │  locks/ folder   │
               │  (Shared Storage)│
               └──────────────────┘
                          │
         ┌────────────────┼────────────────┐
         │                │                │
         ▼                ▼                ▼
    target1.lock     target2.lock     target3.lock
         │                │                │
         ▼                ▼                ▼
    ┌─────────┐      ┌─────────┐      ┌─────────┐
    │Target 1 │      │Target 2 │      │Target 3 │
    │(Locked) │      │(Locked) │      │(Locked) │
    └─────────┘      └─────────┘      └─────────┘

If lock exists → Test SKIPPED
If stale (>24h) → Can be force-acquired
If available → Lock acquired → Test runs
```

---

## Network Architecture

### SSH Connection Model
```
Test Host                    Network              Target Device
┌────────────┐               ┌───┐               ┌────────────┐
│            │               │   │               │            │
│  Testinfra ├──────────────►│SSH├──────────────►│  SSHD      │
│  (Client)  │   Paramiko    │   │   Port 22     │  Server    │
│            │               └───┘               │            │
│            │                                   │            │
│ - Uses     │                                   │ - Accepts  │
│   private  │                                   │   public   │
│   key      │                                   │   key auth │
│            │                                   │            │
│ - Executes │                                   │ - Returns  │
│   commands │◄──────────────────────────────────│   stdout/  │
│            │   stdout/stderr/exit_code         │   stderr   │
└────────────┘                                   └────────────┘
```

### Port Mapping (Docker Example)
```
Host Machine                           Docker Container
┌────────────────┐                    ┌────────────────┐
│                │                    │                │
│  localhost     │    Port Mapping    │  Container     │
│  127.0.0.1     │                    │  Internal IP   │
│                │                    │                │
│  Port 2222  ───┼────────────────────┼──► Port 22     │
│  (External)    │                    │    (Internal)  │
│                │                    │                │
└────────────────┘                    └────────────────┘
```

---

## Security Architecture

### Authentication Flow
```
┌────────────────────────────────────────────────────────┐
│  1. Test starts                                        │
│     └─► Load SSH private key from ./keys/id_rsa       │
│                                                        │
│  2. Testinfra connection                              │
│     └─► paramiko://user@host:port                    │
│         └─► Uses specified private key                │
│                                                        │
│  3. SSH handshake                                     │
│     ├─► Client offers public key                     │
│     ├─► Server checks ~/.ssh/authorized_keys         │
│     └─► If match: Authentication successful          │
│                                                        │
│  4. Session established                               │
│     └─► Commands executed with user privileges       │
│         └─► sudo available for elevated operations   │
└────────────────────────────────────────────────────────┘
```

### Security Considerations
- **Key-based authentication only** (password auth disabled)
- **Minimum privilege principle** (testuser with sudo)
- **No root SSH access** (PermitRootLogin no)
- **SSH key permissions** (600 for private, 644 for public)
- **Container isolation** (Docker network segmentation)

---

## Scalability Model

### Horizontal Scaling
```
                    Inventory
                    (N Targets)
                        │
        ┌───────────────┼───────────────┐
        │               │               │
        ▼               ▼               ▼
   ┌─────────┐    ┌─────────┐    ┌─────────┐
   │ Target1 │    │ Target2 │    │ TargetN │
   └────┬────┘    └────┬────┘    └────┬────┘
        │              │              │
        │              │              │
   ┌────▼───────────┬──▼──────────┬──▼────┐
   │ Pytest Runner  │  CI Job 1   │  CI   │
   │ (Local Dev)    │  (Jenkins)  │  Job N│
   └────────────────┴─────────────┴───────┘

   - Each runner can target different devices
   - Resource locking prevents conflicts
   - Parallel execution with pytest-xdist
```

### Vertical Scaling (Parallel Tests)
```
pytest -n auto (use all CPU cores)
        │
        ├─► Worker 1 → Target Group A
        ├─► Worker 2 → Target Group B
        ├─► Worker 3 → Target Group C
        └─► Worker N → Target Group N
```

---

## Extension Points

### Adding New Components

1. **New Test Suites:**
   - Create directory under `tests/`
   - Add test files following `test_*.py` pattern
   - Use existing fixtures (`host`, `target_info`)
   - Add custom markers if needed

2. **Custom Fixtures:**
   - Add to `framework/fixtures/conftest.py`
   - Use session/function scope appropriately
   - Leverage dependency injection

3. **New Backends:**
   - Testinfra supports: local, ssh, docker, ansible
   - Modify `target` fixture to use different backend
   - Example: `docker://container_name`

4. **Inventory Extensions:**
   - Add properties to Target dataclass
   - Update YAML schema
   - Modify InventoryLoader filtering methods

---

## Deployment Architectures

### 1. Local Development
```
Developer Laptop
├── Framework Code
├── Docker (Mock Targets)
└── Test Execution (pytest)
```

### 2. CI/CD Pipeline
```
Jenkins/GitLab CI
├── Pull Repository
├── Build Docker Images
├── Run Test Suite
├── Collect Results
└── Generate Reports
```

### 3. Hardware Test Lab
```
Test Server (Controller)
├── Framework Installation
└── SSH → Physical Devices
    ├── Board 1 (ARM)
    ├── Board 2 (x86)
    └── Board N (RISC-V)
```

### 4. Hybrid Cloud
```
Local Runner
├── SSH → On-Premise Devices
└── SSH → Cloud Instances
    ├── AWS EC2
    ├── Azure VM
    └── GCP Compute
```

---

## Performance Characteristics

| Metric | Value | Notes |
|--------|-------|-------|
| Smoke Test Suite | ~1 second | 9 tests |
| Regression Suite | ~9 seconds | 15 tests |
| Full Suite | ~10 seconds | 24 tests total |
| Parallel Execution | Linear scaling | With pytest-xdist |
| SSH Overhead | ~100-200ms | Per connection |
| Lock Acquisition | <50ms | File system dependent |

---

## Summary

The BSP Validation Framework provides a robust, scalable architecture for testing embedded Linux devices:

- **Agentless** → Minimal target requirements
- **Modular** → Easy to extend and maintain
- **Concurrent** → Multi-user with resource locking
- **Standards-based** → Pytest, SSH, YAML
- **Flexible** → Works with Docker, VMs, physical hardware
- **Secure** → Key-based authentication only

This architecture enables teams to efficiently validate BSPs across diverse hardware platforms with minimal setup overhead.
