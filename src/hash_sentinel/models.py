"""Data models for hash_sentinel."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


class HashAlgorithm(Enum):
    """Supported hash algorithms."""
    MD5 = "md5"
    SHA256 = "sha256"
    SHA512 = "sha512"


class ChangeType(Enum):
    """Types of file changes detected."""
    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"
    PERMISSION_CHANGED = "permission_changed"


@dataclass
class FileRecord:
    """Represents a file's integrity information."""
    path: str
    size: int
    modified_time: datetime
    hashes: Dict[HashAlgorithm, str]
    permissions: str = "644"


@dataclass
class Snapshot:
    """Represents a baseline snapshot of files."""
    name: str
    created_at: datetime
    algorithms: List[HashAlgorithm]
    files: Dict[str, FileRecord]
    root_paths: List[str]
    errors: Optional[List[str]] = None
    
    @property
    def file_count(self) -> int:
        """Return the number of files in the snapshot."""
        return len(self.files)
    
    @property
    def total_size(self) -> int:
        """Return the total size of all files in bytes."""
        return sum(record.size for record in self.files.values())


@dataclass
class FileChange:
    """Represents a detected change in a file."""
    path: str
    change_type: ChangeType
    baseline_record: Optional[FileRecord] = None
    current_record: Optional[FileRecord] = None
    changed_hashes: List[HashAlgorithm] = field(default_factory=list)
    
    @property
    def description(self) -> str:
        """Generate a human-readable description of the change."""
        if self.change_type == ChangeType.ADDED:
            return f"New file: {self.path}"
        elif self.change_type == ChangeType.DELETED:
            return f"Deleted file: {self.path}"
        elif self.change_type == ChangeType.MODIFIED:
            algos = ', '.join(a.value for a in self.changed_hashes)
            return f"Modified file: {self.path} (hash changes: {algos})"
        elif self.change_type == ChangeType.PERMISSION_CHANGED:
            old_perm = self.baseline_record.permissions if self.baseline_record else '???'
            new_perm = self.current_record.permissions if self.current_record else '???'
            return f"Permission changed: {self.path} ({old_perm} -> {new_perm})"
        return f"Unknown change: {self.path}"


@dataclass
class DeltaReport:
    """Report of changes between two snapshots or a snapshot and current state."""
    baseline_snapshot: str
    comparison_time: datetime
    changes: List[FileChange]
    files_checked: int
    
    @property
    def has_changes(self) -> bool:
        """Return True if any changes were detected."""
        return len(self.changes) > 0
    
    @property
    def added_count(self) -> int:
        """Return count of added files."""
        return sum(1 for c in self.changes if c.change_type == ChangeType.ADDED)
    
    @property
    def modified_count(self) -> int:
        """Return count of modified files."""
        return sum(1 for c in self.changes if c.change_type == ChangeType.MODIFIED)
    
    @property
    def deleted_count(self) -> int:
        """Return count of deleted files."""
        return sum(1 for c in self.changes if c.change_type == ChangeType.DELETED)
