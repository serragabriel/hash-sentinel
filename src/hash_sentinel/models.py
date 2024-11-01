"""Data models for Hash Sentinel."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


class ChangeType(Enum):
    """Types of file changes detected."""
    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"
    UNCHANGED = "unchanged"


@dataclass
class FileRecord:
    """Represents a single file's hash record."""
    filepath: str
    hash_value: str
    algorithm: str
    size: int
    modified_time: float
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "filepath": self.filepath,
            "hash_value": self.hash_value,
            "algorithm": self.algorithm,
            "size": self.size,
            "modified_time": self.modified_time,
            "created_at": self.created_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "FileRecord":
        """Create from dictionary."""
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
        return cls(
            filepath=data["filepath"],
            hash_value=data["hash_value"],
            algorithm=data["algorithm"],
            size=data["size"],
            modified_time=data["modified_time"],
            created_at=created_at or datetime.utcnow()
        )


@dataclass
class FileChange:
    """Represents a detected change in a file."""
    filepath: str
    change_type: ChangeType
    old_hash: Optional[str] = None
    new_hash: Optional[str] = None
    old_size: Optional[int] = None
    new_size: Optional[int] = None
    detected_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "filepath": self.filepath,
            "change_type": self.change_type.value,
            "old_hash": self.old_hash,
            "new_hash": self.new_hash,
            "old_size": self.old_size,
            "new_size": self.new_size,
            "detected_at": self.detected_at.isoformat()
        }


@dataclass
class Baseline:
    """Represents a baseline snapshot of file hashes."""
    name: str
    created_at: datetime
    algorithm: str
    root_path: str
    records: Dict[str, FileRecord] = field(default_factory=dict)
    metadata: Dict[str, str] = field(default_factory=dict)
    
    @property
    def file_count(self) -> int:
        """Return the number of files in the baseline."""
        return len(self.records)
    
    def add_record(self, record: FileRecord) -> None:
        """Add a file record to the baseline."""
        self.records[record.filepath] = record
    
    def get_record(self, filepath: str) -> Optional[FileRecord]:
        """Get a file record by path."""
        return self.records.get(filepath)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "name": self.name,
            "created_at": self.created_at.isoformat(),
            "algorithm": self.algorithm,
            "root_path": self.root_path,
            "records": {k: v.to_dict() for k, v in self.records.items()},
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Baseline":
        """Create from dictionary."""
        records = {
            k: FileRecord.from_dict(v) 
            for k, v in data.get("records", {}).items()
        }
        return cls(
            name=data["name"],
            created_at=datetime.fromisoformat(data["created_at"]),
            algorithm=data["algorithm"],
            root_path=data["root_path"],
            records=records,
            metadata=data.get("metadata", {})
        )


@dataclass
class DeltaReport:
    """Report of changes between baseline and current state."""
    baseline_name: str
    scan_time: datetime
    changes: List[FileChange] = field(default_factory=list)
    
    @property
    def added_files(self) -> List[FileChange]:
        """Return list of added files."""
        return [c for c in self.changes if c.change_type == ChangeType.ADDED]
    
    @property
    def modified_files(self) -> List[FileChange]:
        """Return list of modified files."""
        return [c for c in self.changes if c.change_type == ChangeType.MODIFIED]
    
    @property
    def deleted_files(self) -> List[FileChange]:
        """Return list of deleted files."""
        return [c for c in self.changes if c.change_type == ChangeType.DELETED]
    
    @property
    def has_changes(self) -> bool:
        """Return True if any changes were detected."""
        return len(self.changes) > 0
    
    @property
    def total_changes(self) -> int:
        """Return total number of changes."""
        return len(self.changes)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "baseline_name": self.baseline_name,
            "scan_time": self.scan_time.isoformat(),
            "summary": {
                "total_changes": self.total_changes,
                "added": len(self.added_files),
                "modified": len(self.modified_files),
                "deleted": len(self.deleted_files)
            },
            "changes": [c.to_dict() for c in self.changes]
        }
