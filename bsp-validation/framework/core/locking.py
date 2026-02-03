"""
Resource Locking Module for BSP Validation Framework.

Implements a file-based advisory locking mechanism to prevent
concurrent access to shared test targets (hardware boards).
"""

import json
import os
import getpass
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass, asdict


@dataclass
class LockInfo:
    """Information stored in a lock file."""
    target_id: str
    user: str
    hostname: str
    timestamp: str
    pid: int

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LockInfo':
        """Create LockInfo from dictionary."""
        return cls(**data)


class ResourceManager:
    """
    Manages resource locking for test targets using file-based locks.
    
    This prevents multiple test sessions or CI jobs from accessing
    the same hardware target simultaneously.
    
    Attributes:
        lock_dir: Path to the directory where lock files are stored.
    """

    def __init__(self, lock_dir: str = "locks") -> None:
        """
        Initialize the ResourceManager.
        
        Args:
            lock_dir: Directory path for storing lock files.
                     Created if it doesn't exist.
        """
        self.lock_dir = Path(lock_dir)
        self._ensure_lock_dir()

    def _ensure_lock_dir(self) -> None:
        """Create the lock directory if it doesn't exist."""
        self.lock_dir.mkdir(parents=True, exist_ok=True)

    def _get_lock_path(self, target_id: str) -> Path:
        """
        Get the full path for a target's lock file.
        
        Args:
            target_id: Unique identifier for the target.
            
        Returns:
            Path object for the lock file.
        """
        # Sanitize target_id to prevent path traversal
        safe_id = target_id.replace("/", "_").replace("\\", "_")
        return self.lock_dir / f"{safe_id}.lock"

    def _create_lock_info(self, target_id: str) -> LockInfo:
        """
        Create lock information for the current session.
        
        Args:
            target_id: Unique identifier for the target.
            
        Returns:
            LockInfo object with current session details.
        """
        import socket
        return LockInfo(
            target_id=target_id,
            user=getpass.getuser(),
            hostname=socket.gethostname(),
            timestamp=datetime.now().isoformat(),
            pid=os.getpid()
        )

    def is_locked(self, target_id: str) -> bool:
        """
        Check if a target is currently locked.
        
        Args:
            target_id: Unique identifier for the target.
            
        Returns:
            True if locked, False otherwise.
        """
        lock_path = self._get_lock_path(target_id)
        return lock_path.exists()

    def get_lock_info(self, target_id: str) -> Optional[LockInfo]:
        """
        Get information about an existing lock.
        
        Args:
            target_id: Unique identifier for the target.
            
        Returns:
            LockInfo if locked, None otherwise.
        """
        lock_path = self._get_lock_path(target_id)
        if not lock_path.exists():
            return None
        
        try:
            with open(lock_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return LockInfo.from_dict(data)
        except (json.JSONDecodeError, KeyError, FileNotFoundError):
            return None

    def acquire_lock(self, target_id: str, force: bool = False) -> bool:
        """
        Attempt to acquire a lock on a target.
        
        Args:
            target_id: Unique identifier for the target.
            force: If True, forcefully acquire lock even if exists.
            
        Returns:
            True if lock was acquired, False if already locked.
        """
        lock_path = self._get_lock_path(target_id)
        
        # Check if already locked
        if lock_path.exists() and not force:
            return False
        
        # Create lock file with session information
        lock_info = self._create_lock_info(target_id)
        
        try:
            with open(lock_path, 'w', encoding='utf-8') as f:
                json.dump(lock_info.to_dict(), f, indent=2)
            return True
        except IOError as e:
            print(f"Error acquiring lock for {target_id}: {e}")
            return False

    def release_lock(self, target_id: str) -> bool:
        """
        Release a lock on a target.
        
        Args:
            target_id: Unique identifier for the target.
            
        Returns:
            True if lock was released, False if lock didn't exist.
        """
        lock_path = self._get_lock_path(target_id)
        
        if not lock_path.exists():
            return False
        
        try:
            lock_path.unlink()
            return True
        except IOError as e:
            print(f"Error releasing lock for {target_id}: {e}")
            return False

    def list_locks(self) -> list[LockInfo]:
        """
        List all current locks.
        
        Returns:
            List of LockInfo objects for all active locks.
        """
        locks = []
        for lock_file in self.lock_dir.glob("*.lock"):
            try:
                with open(lock_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    locks.append(LockInfo.from_dict(data))
            except (json.JSONDecodeError, KeyError):
                continue
        return locks

    def cleanup_stale_locks(self, max_age_hours: int = 24) -> int:
        """
        Remove locks older than specified age.
        
        Args:
            max_age_hours: Maximum age of locks in hours.
            
        Returns:
            Number of stale locks removed.
        """
        removed = 0
        now = datetime.now()
        
        for lock_file in self.lock_dir.glob("*.lock"):
            try:
                with open(lock_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    lock_time = datetime.fromisoformat(data['timestamp'])
                    age_hours = (now - lock_time).total_seconds() / 3600
                    
                    if age_hours > max_age_hours:
                        lock_file.unlink()
                        removed += 1
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
        
        return removed
