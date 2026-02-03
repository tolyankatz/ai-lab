# BSP Validation Framework - Test Structure

## Overview

This document details the organization, categorization, and implementation of tests within the BSP Validation Framework. The framework uses a modular structure allowing for easy expansion and maintenance.

## Directory Layout

```
tests/
├── conftest.py              # Global fixtures and configuration
├── __init__.py
├── smoke/                   # Smoke Test Suite
│   ├── __init__.py
│   └── test_boot_and_connect.py
└── regression/              # Regression Test Suite
    ├── __init__.py
    └── test_system_performance.py
```

## Test Suites

### 1. Smoke Suite (`tests/smoke/`)

**Purpose:** Fail fast. Verify basic connectivity and health before running deep tests.
**Marker:** `@pytest.mark.smoke`

| Test File | Class | Test Method | Description |
|-----------|-------|-------------|-------------|
| `test_boot_and_connect.py` | `TestBootAndConnect` | `test_ssh_connectivity` | Verifies SSH connection reaches the target. |
| | | `test_hostname_matches_expected` | Checks if `hostname` matches inventory ID. |
| | | `test_user_exists` | Confirms the test user exists. |
| | | `test_user_has_sudo_capabilities` | Verifies `sudo` access (UID 0). |
| | | `test_disk_usage_under_threshold` | Ensures root partition usage < 90%. |
| | | `test_filesystem_is_writable` | Checks for Read/Write access to `/tmp`. |
| | | `test_essential_commands_available` | Checks for `bash`, `cat`, `grep`, etc. |
| | `TestSystemIdentity` | `test_os_is_linux` | Verifies OS kernel name. |
| | | `test_architecture` | Verifies CPU architecture. |

### 2. Regression Suite (`tests/regression/`)

**Purpose:** Comprehensive validation. Stress testing, performance metrics, and service checks.
**Marker:** `@pytest.mark.regression`

| Test File | Class | Test Method | Description |
|-----------|-------|-------------|-------------|
| `test_system_performance.py` | `TestLoadSimulation` | `test_stressng_is_available` | Prerequisite check for `stress-ng`. |
| | | `test_cpu_stress_simulation` | Runs CPU stress (2 workers, 5s). |
| | | `test_memory_stress_simulation` | Runs VM stress (1 worker, 64MB). |
| | | `test_no_kernel_panic_after_stress` | Checks `dmesg` for panic signatures. |
| | `TestSystemMonitoring` | `test_htop_is_available` | Prerequisite check for `htop`. |
| | | `test_sysstat_tools_available` | Prerequisite check for `sar`, `iostat`. |
| | | `test_can_read_cpu_stats` | Validates `/proc/stat` readability. |
| | | `test_can_read_memory_info` | Validates `/proc/meminfo` structure. |
| | | `test_uptime_available` | Verifies `uptime` command execution. |
| | `TestNetworkConfiguration` | `test_network_interface_exists` | Checks for non-loopback interfaces. |
| | | `test_interface_has_ip_address` | Verifies IPv4 address assignment. |
| | | `test_can_resolve_dns` | Checks name resolution (localhost). |
| | | `test_iperf3_is_available` | Prerequisite check for `iperf3`. |
| | `TestCriticalServices` | `test_sshd_is_running` | Verifies SSHD process exists. |
| | | `test_can_check_service_status` | Checks service manager interaction. |

## Test Implementation Details

### The `host` Fixture

All tests use the `host` fixture (from `pytest-testinfra`). It provides a connection object to interact with the target system.

**Key capabilities used:**
- `host.run(command)`: Execute shell commands.
- `host.user(name)`: Inspect user accounts.
- `host.file(path)`: Inspect files and directories.
- `host.service(name)`: Inspect system services.
- `host.package(name)`: Inspect installed packages.

### Markers

Markers allow selecting specific subsets of tests to run.

- `smoke`: Sanity checks. Run these first.
- `regression`: Full validation. Run these for releases.
- `stress`: (Planned) Long running stability tests.

**Usage:**
```bash
pytest -m smoke
pytest -m "smoke or regression"
pytest -m "not stress"
```

## Adding New Tests

1.  **Identify the Category:**
    *   Is it a quick check? -> `smoke`
    *   Is it a performance or logic check? -> `regression`
    *   Is it hardware specific? -> Create a new `hardware` suite.

2.  **Create/Edit File:**
    *   Add to existing `test_*.py` if relevant.
    *   Create new `test_feature_name.py` for new features.

3.  **Use the Template:**
    ```python
    import pytest

    @pytest.mark.regression
    class TestNewFeature:
        def test_feature_works(self, host):
            assert host.run("my-command").rc == 0
    ```

## Best Practices

*   **Idempotency:** Tests should be repeatable without side effects.
*   **Isolation:** Tests should not depend on the state left by other tests.
*   ** Clarity:** Assertions should have clear failure messages.
    *   *Bad:* `assert result.rc == 0`
    *   *Good:* `assert result.rc == 0, f"Command failed: {result.stderr}"`
*   **Cleanup:** If a test creates a file, it should ideally remove it (though the container environment is often ephemeral).
