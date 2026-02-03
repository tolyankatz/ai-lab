"""
Pytest Configuration and Fixtures for BSP Validation Framework.

This module defines:
- Custom pytest markers (smoke, regression)
- Command line options (--inventory)
- Session-scoped fixtures for target connections
- Resource locking integration
"""

import os
import sys
import pytest
from pathlib import Path
from typing import Generator, Any, Optional

# Add framework to Python path
framework_path = Path(__file__).parent.parent.parent
sys.path.insert(0, str(framework_path))

from framework.core.locking import ResourceManager
from framework.core.inventory_loader import InventoryLoader, Target

# Try to import testinfra, provide helpful error if missing
try:
    import testinfra
except ImportError:
    testinfra = None


# =============================================================================
# Pytest Hooks
# =============================================================================

def pytest_addoption(parser: pytest.Parser) -> None:
    """Add custom command line options."""
    parser.addoption(
        "--inventory",
        action="store",
        default="inventory/local_lab.yaml",
        help="Path to the inventory YAML file"
    )
    parser.addoption(
        "--target-id",
        action="store",
        default=None,
        help="Specific target ID to use (optional, uses first available if not set)"
    )
    parser.addoption(
        "--skip-locking",
        action="store_true",
        default=False,
        help="Skip resource locking (useful for single-user development)"
    )


def pytest_configure(config: pytest.Config) -> None:
    """Register custom markers."""
    config.addinivalue_line(
        "markers", "smoke: Quick sanity checks for boot and connectivity"
    )
    config.addinivalue_line(
        "markers", "regression: Deep functional and performance tests"
    )
    config.addinivalue_line(
        "markers", "stress: Long-running stress tests"
    )


def pytest_collection_modifyitems(
    config: pytest.Config, 
    items: list[pytest.Item]
) -> None:
    """Modify test collection based on markers."""
    # If running smoke tests, ensure they run first
    smoke_tests = []
    other_tests = []
    
    for item in items:
        if item.get_closest_marker("smoke"):
            smoke_tests.append(item)
        else:
            other_tests.append(item)
    
    items[:] = smoke_tests + other_tests


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture(scope="session")
def inventory_path(request: pytest.FixtureRequest) -> str:
    """Get the inventory file path from command line."""
    return request.config.getoption("--inventory")


@pytest.fixture(scope="session")
def inventory(inventory_path: str) -> InventoryLoader:
    """
    Load the inventory file.
    
    Returns:
        InventoryLoader instance with parsed targets.
    """
    # Resolve path relative to project root
    project_root = Path(__file__).parent.parent.parent
    full_path = project_root / inventory_path
    
    if not full_path.exists():
        pytest.fail(f"Inventory file not found: {full_path}")
    
    return InventoryLoader(str(full_path))


@pytest.fixture(scope="session")
def resource_manager() -> ResourceManager:
    """
    Create a resource manager for locking.
    
    Returns:
        ResourceManager instance.
    """
    project_root = Path(__file__).parent.parent.parent
    lock_dir = project_root / "locks"
    return ResourceManager(str(lock_dir))


@pytest.fixture(scope="session")
def target_info(
    request: pytest.FixtureRequest,
    inventory: InventoryLoader
) -> Target:
    """
    Get the target information from inventory.
    
    Returns:
        Target object with connection details.
    """
    target_id = request.config.getoption("--target-id")
    
    if target_id:
        target = inventory.get_target(target_id)
        if not target:
            pytest.fail(f"Target '{target_id}' not found in inventory")
    else:
        target = inventory.get_first_target()
        if not target:
            pytest.fail("No targets available in inventory")
    
    return target


@pytest.fixture(scope="session")
def target(
    request: pytest.FixtureRequest,
    target_info: Target,
    resource_manager: ResourceManager
) -> Generator[Any, None, None]:
    """
    Session-scoped fixture providing a Testinfra connection to the target.
    
    This fixture:
    1. Loads inventory
    2. Acquires resource lock (skips test if locked)
    3. Establishes SSH connection via Testinfra/Paramiko
    4. Yields the connection object
    5. Releases lock on teardown
    
    Yields:
        Testinfra host connection object.
    """
    if testinfra is None:
        pytest.fail(
            "pytest-testinfra is not installed. "
            "Install with: pip install pytest-testinfra"
        )
    
    skip_locking = request.config.getoption("--skip-locking")
    lock_acquired = False
    
    # Step 1: Attempt to acquire lock
    if not skip_locking:
        if resource_manager.is_locked(target_info.id):
            lock_info = resource_manager.get_lock_info(target_info.id)
            pytest.skip(
                f"Target '{target_info.id}' is locked by {lock_info.user} "
                f"since {lock_info.timestamp}"
            )
        
        lock_acquired = resource_manager.acquire_lock(target_info.id)
        if not lock_acquired:
            pytest.skip(f"Could not acquire lock for target '{target_info.id}'")
    
    # Step 2: Resolve key file path
    project_root = Path(__file__).parent.parent.parent
    key_file = project_root / target_info.key_file
    
    if not key_file.exists():
        if lock_acquired:
            resource_manager.release_lock(target_info.id)
        pytest.fail(f"SSH key file not found: {key_file}")
    
    # Step 3: Build connection string and create Testinfra host
    connection_string = (
        f"paramiko://{target_info.user}@{target_info.address}:{target_info.port}"
    )
    
    try:
        host = testinfra.get_host(
            connection_string,
            ssh_identity_file=str(key_file)
        )
        
        # Verify connection works
        result = host.run("echo 'connection_test'")
        if result.rc != 0:
            raise ConnectionError(f"Connection test failed: {result.stderr}")
        
    except Exception as e:
        if lock_acquired:
            resource_manager.release_lock(target_info.id)
        pytest.fail(
            f"Failed to connect to target '{target_info.id}' "
            f"at {target_info.address}:{target_info.port}: {e}"
        )
    
    # Step 4: Yield connection to tests
    try:
        yield host
    finally:
        # Step 5: Release lock on teardown
        if lock_acquired:
            resource_manager.release_lock(target_info.id)


@pytest.fixture(scope="function")
def host(target: Any) -> Any:
    """
    Alias for the target fixture for Testinfra compatibility.
    
    Many Testinfra examples use 'host' as the fixture name.
    
    Returns:
        The same Testinfra host connection object.
    """
    return target


# =============================================================================
# Helper Fixtures
# =============================================================================

@pytest.fixture(scope="session")
def target_id(target_info: Target) -> str:
    """Get the target ID."""
    return target_info.id


@pytest.fixture(scope="session")
def target_user(target_info: Target) -> str:
    """Get the target SSH user."""
    return target_info.user
