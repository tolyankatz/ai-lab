# Omni-Target BSP Validation Framework (Local MVP)

## Overview
This repository contains a Proof-of-Concept (MVP) for a scalable, agentless BSP validation framework. It uses **Pytest** and **Testinfra** to execute validation logic over SSH against remote targets.

For development purposes, this MVP uses a **Docker container** to simulate a remote Embedded Linux device (Target), allowing you to run the full validation suite on a single machine ("Test Host").

## Architecture
- **Controller**: Your local machine running Python + Pytest.
- **Transport**: SSH (Paramiko).
- **Target**: A Dockerized Ubuntu 22.04 container (`mock-device`) acting as the DUT (Device Under Test).
- **Logic**: 
  - **Inventory**: YAML-based definition of hardware.
  - **Locking**: File-based concurrency control.
  - **Suites**: Smoke (Sanity) and Regression capabilities.

## Prerequisites
- Docker & Docker Compose
- Python 3.8+
- Git

## Quick Start

1. **Setup Environment**:
   ```bash
   # Create virtual environment
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt