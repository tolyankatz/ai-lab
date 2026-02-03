# Validation Strategy & Methodology

## 1. The "Agentless" Philosophy
We do not install Python or Test Agents on the Target Board. We assume the board has a basic SSH server and standard shell utilities (busybox/bash). 
**Why?** This ensures we are testing the *product as shipped*, not a modified "test version" of the OS.

## 2. Test Suites

### Suite A: Smoke (Sanity)
*Marker: `@pytest.mark.smoke`*
**Goal:** Fail Fast.
**Checks:**
1. **Connectivity**: Can we establish an SSH session?
2. **Identity**: Is `hostname` correct? Is the user `testuser`?
3. **Privilege**: Do we have `sudo` access? (Crucial for hardware tests).
4. **Filesystem**: Is the root partition mounted R/W?

### Suite B: Regression
*Marker: `@pytest.mark.regression`*
**Goal:** Verify Stability and Performance.
**Checks:**
1. **Stress**: Run `stress-ng` to spike CPU load and verify no kernel panics occur.
2. **Network**: Check interface statistics and simulation of throughput.
3. **Services**: Verify critical daemons (SSHD, Systemd-journald) are active.

## 3. Concurrency & Locking
To prevent multiple CI jobs or developers from accessing the same board simultaneously, we implement **Advisory File Locking**.
- Before a test session starts, the framework checks `locks/{target_id}.lock`.
- If present: The test is skipped or queued (implementation dependent).
- If absent: A lock is written containing the User ID and Timestamp.
- On teardown (fixture finalizer): The lock is deleted.

## 4. Debugging
Failed tests will output the exact SSH command executed and the `stdout/stderr` returned.
Logs are stored in `results/` (if logging is configured in `pytest.ini`).