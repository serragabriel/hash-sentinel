"""Data models for Hash Sentinel.

This module defines the core data structures used throughout the library
for representing file information, snapshots, and change events.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Optional, Union


class ChangeType(Enum):
    """Types of file changes that can be detected.
    
    Attributes:
        ADDED: A new file was added.
        MODIFIED: An existing file was modified.
        DELETED: A file was deleted.
        RENAMED: A file was renamed (if detectable).
    """
    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"
    RENAMED = "renamed"


class AlertSeverity(Enum):
    """Severity levels for alerts.
    
    Attributes:
        LOW: Minor changes, informational.
        MEDIUM: Notable changes that may need attention.
        HIGH: Significant changes requiring review.
        CRITICAL: Critical changes requiring immediate action.
    """
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class FileRecord:
    """Represents a file's metadata and hash information.
    
    Attributes:
        path: Absolute or relative path to the file.
        hash_value: Cryptographic hash digest of the file.
        algorithm: Hash algorithm used (e.g., "sha256").
        size: File size in bytes.
        modified_time: Last modification timestamp.
        created_time: Creation timestamp (if available).
        permissions: File permissions (Unix-style).
    """
    path: str
    hash_value: str
    algorithm: str = "sha256"
    size: int = 0
    modified_time: Optional[datetime] = None
    created_time: Optional[datetime] = None
    permissions: Optional[int] = None
    
    def to_dict(self) -> dict[str, Any]:
        """Convert the record to a dictionary.
        
        Returns:
            Dictionary representation of the file record.
        """
        data = asdict(self)
        if self.modified_time:
            data["modified_time"] = self.modified_time.isoformat()
        if self.created_time:
            data["created_time"] = self.created_time.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FileRecord:
        """Create a FileRecord from a dictionary.
        
        Args:
            data: Dictionary containing file record data.
        
        Returns:
            A new FileRecord instance.
        """
        if isinstance(data.get("modified_time"), str):
            data["modified_time"] = datetime.fromisoformat(data["modified_time"])
        if isinstance(data.get("created_time"), str):
            data["created_time"] = datetime.fromisoformat(data["created_time"])
        return cls(**data)


@dataclass
class FileChange:
    """Represents a detected change to a file.
    
    Attributes:
        path: Path to the changed file.
        change_type: Type of change detected.
        old_record: Previous file record (if applicable).
        new_record: New file record (if applicable).
        detected_at: Timestamp when the change was detected.
    """
    path: str
    change_type: ChangeType
    old_record: Optional[FileRecord] = None
    new_record: Optional[FileRecord] = None
    detected_at: datetime = field(default_factory=datetime.now)
    
    @property
    def is_content_change(self) -> bool:
        """Check if this change involves file content modification."""
        return self.change_type == ChangeType.MODIFIED and (
            self.old_record is not None and 
            self.new_record is not None and
            self.old_record.hash_value != self.new_record.hash_value
        )
    
    def to_dict(self) -> dict[str, Any]:
        """Convert the change to a dictionary."""
        return {
            "path": self.path,
            "change_type": self.change_type.value,
            "old_record": self.old_record.to_dict() if self.old_record else None,
            "new_record": self.new_record.to_dict() if self.new_record else None,
            "detected_at": self.detected_at.isoformat(),
        }


@dataclass
class Snapshot:
    """A point-in-time snapshot of file hashes.
    
    Attributes:
        id: Unique identifier for the snapshot.
        created_at: Timestamp when the snapshot was created.
        root_path: Root directory that was scanned.
        algorithm: Hash algorithm used for all files.
        files: Dictionary mapping file paths to FileRecords.
        metadata: Additional metadata about the snapshot.
    """
    id: str
    created_at: datetime
    root_path: str
    algorithm: str = "sha256"
    files: dict[str, FileRecord] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    
    @property
    def file_count(self) -> int:
        """Return the number of files in the snapshot."""
        return len(self.files)
    
    @property
    def total_size(self) -> int:
        """Return the total size of all files in bytes."""
        return sum(f.size for f in self.files.values())
    
    def to_json(self, indent: int = 2) -> str:
        """Serialize the snapshot to JSON.
        
        Args:
            indent: JSON indentation level.
        
        Returns:
            JSON string representation.
        """
        data = {
            "id": self.id,
            "created_at": self.created_at.isoformat(),
            "root_path": self.root_path,
            "algorithm": self.algorithm,
            "files": {path: record.to_dict() for path, record in self.files.items()},
            "metadata": self.metadata,
        }
        return json.dumps(data, indent=indent)
    
    @classmethod
    def from_json(cls, json_str: str) -> Snapshot:
        """Deserialize a snapshot from JSON.
        
        Args:
            json_str: JSON string to parse.
        
        Returns:
            A new Snapshot instance.
        """
        data = json.loads(json_str)
        data["created_at"] = datetime.fromisoformat(data["created_at"])
        data["files"] = {
            path: FileRecord.from_dict(record)
            for path, record in data["files"].items()
        }
        return cls(**data)


@dataclass
class Alert:
    """An alert generated from file changes.
    
    Attributes:
        id: Unique identifier for the alert.
        severity: Alert severity level.
        message: Human-readable alert message.
        changes: List of file changes that triggered the alert.
        created_at: Timestamp when the alert was created.
        acknowledged: Whether the alert has been acknowledged.
    """
    id: str
    severity: AlertSeverity
    message: str
    changes: list[FileChange] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    
    def acknowledge(self) -> None:
        """Mark the alert as acknowledged."""
        self.acknowledged = True
    
    def to_dict(self) -> dict[str, Any]:
        """Convert the alert to a dictionary."""
        return {
            "id": self.id,
            "severity": self.severity.value,
            "message": self.message,
            "changes": [c.to_dict() for c in self.changes],
            "created_at": self.created_at.isoformat(),
            "acknowledged": self.acknowledged,
        }
