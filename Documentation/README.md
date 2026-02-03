# BSP Validation Framework - Documentation

This directory contains comprehensive documentation for the Omni-Target BSP Validation Framework.

## Index

1.  **[Architecture](1-Architecture.md)**
    *   System design, components, and data flow.
    *   Explanation of the agentless philosophy and concurrency model.

2.  **[Installation Guide](2-InstallGuide.md)**
    *   Prerequisites and supported OSs.
    *   Step-by-step installation instructions (Automated & Manual).
    *   Troubleshooting common issues.

3.  **[User Guide](3-UserGuide.md)**
    *   How to run tests (Smoke, Regression).
    *   How to manage the Inventory.
    *   Writing custom tests and using markers.

4.  **[Test Structure](4-TestStructure.md)**
    *   Detailed breakdown of Test Suites (Smoke vs Regression).
    *   Explanation of Pytest fixtures and implementation patterns.

5.  **[Technologies Used](5-Technologies.md)**
    *   Stack overview: Python, Pytest, Testinfra, Docker.
    *   Description of system tools: stress-ng, iperf3, htop.

6.  **[Changes Required for Production](6-ChangesRequired.md)**
    *   Transitioning from MVP to real hardware.
    *   CI/CD integration and Network Security changes.

7.  **[Gaps & Limitations](7-Gaps.md)**
    *   Known limitations (e.g., lack of power control, serial logs).
    *   Planned improvements and remediation strategies.

## Quick Links

*   [Project Root README](../bsp-validation/README.md)
*   [Setup Script](../bsp-validation/setup_and_run.sh)
