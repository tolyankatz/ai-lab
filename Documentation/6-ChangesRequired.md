# BSP Validation Framework - Required Changes

This document outlines changes and configurations required to transition the framework from this MVP (Proof of Concept) to a Production-Ready environment for real hardware.

## 1. Inventory Management Changes

### Current State
*   Static `inventory/local_lab.yaml` pointing to `127.0.0.1:2222`.

### Required Changes for Production
*   **Real IP Addresses:** Update inventory with static IPs of physical boards.
*   **Secrets Management:** Do NOT store private SSH keys in the repo.
    *   *Solution:* Use environment variables or a Vault (e.g., HashiCorp Vault) to inject key paths or contents at runtime.
*   **Dynamic Inventory:** For large labs, implement an inventory plugin that fetches active targets from a database or a lab management system (e.g., LAVA).

## 2. Infrastructure Changes

### Current State
*   Docker container acting as specific hardware.

### Required Changes for Production
*   **Physical Hardware:** Connect actual boards (Raspberry Pi, NVIDIA Jetson, custom PCBs) to the network.
*   **Power Control:** Integrate PDU (Power Distribution Unit) control.
    *   *Why?* To hard-reboot devices if SSH hangs.
    *   *Impl:* Add `pdu_host` and `pdu_port` to inventory config. Implement `reboot()` fixture.
*   **Serial Console Access:** SSH might fail early in boot.
    *   *impl:* Integrate `pyserial` or `ser2net` to capture boot logs and kernel panics via UART.

## 3. Test Suite Expansion

### Current State
*   Generic Linux tests (Filesystem, CPU, Network).

### Required Changes for Production
*   **Hardware Specific Tests:**
    *   GPIO toggling validation.
    *   I2C/SPI bus probing.
    *   GPU/NPU inference benchmarks.
    *   Watchdog timer Verification.
*   **Firmware Updates:**
    *   Test OTA (Over-The-Air) update flows.
    *   Test A/B partition switching.

## 4. CI/CD Integration

### Current State
*   Manual `setup_and_run.sh`.

### Required Changes for Production
*   **Jenkins/GitLab CI:** Create pipelines that:
    1.  Flash the latest OS image to the board.
    2.  Run the test suite.
    3.  Archive logs and generate HTML reports.
*   **Artifact Retention:** Store `pytest-html` reports and `dmesg` logs in S3/Artifactory.

## 5. Network Security

### Current State
*   Docker network bridge.

### Required Changes for Production
*   **Isolated VLAN:** Move test hardware to a separate VLAN to prevent network storms from `iperf` affecting the office network.
*   **Firewall Rules:** Allow SSH ingress only from the Test Controller.
