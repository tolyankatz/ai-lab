"""
Inventory Loader Module for BSP Validation Framework.

Provides classes and utilities to load, parse, and filter
test target definitions from YAML inventory files.
"""

import yaml
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field


@dataclass
class Target:
    """
    Represents a test target (device under test).
    
    Attributes:
        id: Unique identifier for the target.
        address: IP address or hostname of the target.
        port: SSH port number.
        user: SSH username.
        key_file: Path to SSH private key file.
        tags: List of tags for filtering (e.g., ['linux', 'arm64']).
        description: Human-readable description of the target.
        capabilities: List of available capabilities on the target.
    """
    id: str
    address: str
    port: int
    user: str
    key_file: str
    tags: List[str] = field(default_factory=list)
    description: str = ""
    capabilities: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Target':
        """
        Create a Target from a dictionary.
        
        Args:
            data: Dictionary containing target properties.
            
        Returns:
            Target instance.
        """
        return cls(
            id=data['id'],
            address=data['address'],
            port=data.get('port', 22),
            user=data['user'],
            key_file=data['key_file'],
            tags=data.get('tags', []),
            description=data.get('description', ''),
            capabilities=data.get('capabilities', [])
        )

    def has_tag(self, tag: str) -> bool:
        """Check if target has a specific tag."""
        return tag.lower() in [t.lower() for t in self.tags]

    def has_capability(self, capability: str) -> bool:
        """Check if target has a specific capability."""
        return capability.lower() in [c.lower() for c in self.capabilities]


class InventoryLoader:
    """
    Loads and manages test target inventory from YAML files.
    
    This class provides methods to:
    - Load inventory from YAML files
    - Filter targets by tags
    - Retrieve specific targets by ID
    
    Attributes:
        inventory_path: Path to the inventory YAML file.
        targets: List of loaded Target objects.
    """

    def __init__(self, inventory_path: str) -> None:
        """
        Initialize the InventoryLoader.
        
        Args:
            inventory_path: Path to the YAML inventory file.
            
        Raises:
            FileNotFoundError: If inventory file doesn't exist.
            ValueError: If inventory file is malformed.
        """
        self.inventory_path = Path(inventory_path)
        self.targets: List[Target] = []
        self._raw_data: Dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        """Load and parse the inventory file."""
        if not self.inventory_path.exists():
            raise FileNotFoundError(
                f"Inventory file not found: {self.inventory_path}"
            )

        try:
            with open(self.inventory_path, 'r', encoding='utf-8') as f:
                self._raw_data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in inventory file: {e}")

        if not self._raw_data or 'targets' not in self._raw_data:
            raise ValueError("Inventory file must contain 'targets' key")

        self.targets = [
            Target.from_dict(target_data)
            for target_data in self._raw_data.get('targets', [])
        ]

    def reload(self) -> None:
        """Reload the inventory from disk."""
        self.targets.clear()
        self._load()

    def get_target(self, target_id: str) -> Optional[Target]:
        """
        Get a specific target by ID.
        
        Args:
            target_id: Unique identifier of the target.
            
        Returns:
            Target if found, None otherwise.
        """
        for target in self.targets:
            if target.id == target_id:
                return target
        return None

    def get_first_target(self) -> Optional[Target]:
        """
        Get the first available target.
        
        Returns:
            First Target in inventory, or None if empty.
        """
        return self.targets[0] if self.targets else None

    def filter_by_tags(
        self, 
        include_tags: Optional[List[str]] = None,
        exclude_tags: Optional[List[str]] = None
    ) -> List[Target]:
        """
        Filter targets by tags.
        
        Args:
            include_tags: Tags that must be present (all required).
            exclude_tags: Tags that must not be present (any excludes).
            
        Returns:
            List of matching Target objects.
        """
        results = self.targets.copy()

        if include_tags:
            results = [
                t for t in results
                if all(t.has_tag(tag) for tag in include_tags)
            ]

        if exclude_tags:
            results = [
                t for t in results
                if not any(t.has_tag(tag) for tag in exclude_tags)
            ]

        return results

    def filter_by_capability(self, capability: str) -> List[Target]:
        """
        Filter targets by capability.
        
        Args:
            capability: Required capability.
            
        Returns:
            List of targets with the specified capability.
        """
        return [t for t in self.targets if t.has_capability(capability)]

    def list_all_tags(self) -> List[str]:
        """
        Get all unique tags across all targets.
        
        Returns:
            Sorted list of unique tags.
        """
        tags_set = set()
        for target in self.targets:
            tags_set.update(target.tags)
        return sorted(tags_set)

    def __len__(self) -> int:
        """Return the number of targets in inventory."""
        return len(self.targets)

    def __iter__(self):
        """Iterate over targets."""
        return iter(self.targets)

    def __repr__(self) -> str:
        return f"InventoryLoader(path='{self.inventory_path}', targets={len(self.targets)})"
