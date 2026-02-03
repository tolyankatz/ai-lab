# BSP Validation Framework - Technologies Used

## Core Technologies

### 1. Python
*   **Role:** The primary programming language for the framework.
*   **Version:** 3.8+
*   **Reasoning:** Vast ecosystem, standard in DevOps/QA, excellent library support for system interaction.

### 2. Pytest
*   **Role:** The testing runner and framework.
*   **Version:** 7.0+
*   **Reasoning:**
    *   **Fixtures:** Powerful dependency injection system (used for `host`, `inventory`).
    *   **Markers:** Easy test categorization (`@pytest.mark.smoke`).
    *   **Plugins:** Rich ecosystem (`pytest-xdist`, `pytest-html`).
    *   **Output:** Clear, readable test failure reporting.

### 3. Testinfra
*   **Role:** The infrastructure testing library.
*   **Backend:** Paramiko (SSH).
*   **Reasoning:**
    *   Provides a Pythonic API to interact with system resources (`host.file`, `host.user`).
    *   Abstracts the underlying shell commands, making tests more readable and robust.
    *   Native integration with Pytest.

### 4. Paramiko
*   **Role:** Python implementation of SSHv2.
*   **Reasoning:**
    *   Used by Testinfra as the connection backend.
    *   Allows handling SSH keys programmatically.
    *   Platform-independent (works on Windows/Linux/Mac).

### 5. Docker
*   **Role:** Infrastructure simulation.
*   **Reasoning:**
    *   Creates isolated, reproducible test targets.
    *   Simulates "Remote Linux Devices" locally without physical hardware.
    *   Easy to spin up/tear down for CI pipelines.

### 6. Docker Compose
*   **Role:** Multi-container orchestration (local use).
*   **Reasoning:** Simplifies the configuration of the network, volumes (ssh keys), and container runtime arguments.

### 7. YAML
*   **Role:** Configuration format.
*   **Reasoning:** Standard format for DevOps configuration. Readable and writeable by humans and machines. Used for Inventory definitions.

---

## Target Tools (Inside the Mock Device)

These tools act as the "BSP" utilities we are validating.

### 1. OpenSSH Server (`openssh-server`)
*   **Role:** Remote access provider.
*   **Crucial Config:** `PubkeyAuthentication yes`, `PasswordAuthentication no`.

### 2. stress-ng
*   **Role:** Workload generator.
*   **Usage:** Simulates high CPU, memory, and IO pressure to validate kernel stability.

### 3. iperf3
*   **Role:** Network performance tool.
*   **Usage:** Validates network throughput and jitter.

### 4. Sysstat (sar, iostat)
*   **Role:** System monitoring.
*   **Usage:** capturing historical performance data.

### 5. Htop
*   **Role:** Interactive process viewer.
*   **Usage:** Validating presence of standard diagnostics tools.

### 6. Iproute2 (`ip`) & Net-tools
*   **Role:** Network configuration.
*   **Usage:** Verifying interface settings and routing tables.
