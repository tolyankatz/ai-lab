# BSP Validation Framework - Gaps & Limitations

This document identifies known limitations and gaps in the current MVP implementation that should be addressed in future iterations.

## 1. Hardware Control Gaps

### Lack of Hard Reset
*   **Gap:** If a test causes a kernel panic or the SSH daemon freezes, the framework cannot recover the device.
*   **Impact:** Manual intervention is required to reboot the target.
*   **Remediation:** Integrate smart PDU (Power Distribution Unit) control or Relay control to physical inventory definitions.

### Lack of Serial/UART Capture
*   **Gap:** The framework relies entirely on SSH. Bootloader (U-Boot) logs and early kernel logs are invisible.
*   **Impact:** Cannot debug boot failures or issues occurring before `sshd` starts.
*   **Remediation:** Add Serial Port Server integration (e.g., capturing `/dev/ttyUSB0`) to log boot sequences.

## 2. Test Logic Gaps

### Limited Resource Locking Scope
*   **Gap:** Resource locking is file-based on the local machine. It does not synchronize across distributed CI runners on different physical machines.
*   **Impact:** Two different CI servers could try to access the same board.
*   **Remediation:** Implement a centralized locking server (Redis/Database) or use a Lab Management tool (LAVA/LabGrid).

### No "Flash/Provision" Step
*   **Gap:** The framework assumes the target is already running an OS.
*   **Impact:** Cannot validate the installation process itself or test fresh builds automatically.
*   **Remediation:** Create a `provision` stage using tools like `fastboot`, `ums`, or SD card muxers to flash new images before testing.

## 3. Reporting Gaps

### Basic Logging
*   **Gap:** Logs are currently simple text files.
*   **Impact:** hard to analyze trends over time (e.g., "Is boot time increasing?").
*   **Remediation:** Integrate with a metrics database (InfluxDB/Prometheus) or a Test Management System to track pass rates and performance metrics over weeks/months.

## 4. Platform Support Gaps

### Windows Controller Limitations
*   **Gap:** `setup_and_run.sh` is a Bash script.
*   **Impact:** Windows users rely on WSL or manual setup steps.
*   **Remediation:** Create a `setup.ps1` PowerShell script equivalent or fully specific Python setup tooling.

## 5. Scalability Gaps

### Static Inventory
*   **Gap:** Adding a board requires editing a YAML file and committing code.
*   **Impact:** Slow to scale in dynamic environments where devices come and go.
*   **Remediation:** Implement dynamic inventory discovery.
