"""
Framework Core Package.

This package contains core functionality for the BSP Validation Framework:
- Resource locking mechanism
- Inventory loading and parsing
"""

from .locking import ResourceManager, LockInfo
from .inventory_loader import InventoryLoader, Target

__all__ = [
    'ResourceManager',
    'LockInfo',
    'InventoryLoader',
    'Target',
]
