"""
Root conftest.py for BSP Validation Tests.

This file imports and exposes fixtures from the framework.
Pytest automatically discovers this file and uses it for all tests.
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import all fixtures from the framework
# This makes them available to all test modules
from framework.fixtures.conftest import (
    pytest_addoption,
    pytest_configure,
    pytest_collection_modifyitems,
    inventory_path,
    inventory,
    resource_manager,
    target_info,
    target,
    host,
    target_id,
    target_user,
)

# Re-export for pytest discovery
__all__ = [
    'pytest_addoption',
    'pytest_configure',
    'pytest_collection_modifyitems',
    'inventory_path',
    'inventory',
    'resource_manager',
    'target_info',
    'target',
    'host',
    'target_id',
    'target_user',
]
