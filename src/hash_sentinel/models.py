"""Data models for hash-sentinel."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class HashAlgorithm(Enum):
    """Supported hash algorithms."""
    MD5 = "md5"
    SHA256 = "sha256"
    SHA512 = "sha512"
    
    @classmethod
    def from_string(cls, value: str) -> "HashAlgorithm":
        """Create HashAlgorithm from string."""
        value = value.lower().replace("-", "")
        for algo in cls:
            if algo.value == value:
                return algo
        raise ValueError(f"Unknown hash algorithm: {value}")


class ChangeType(Enum):
    """Types of file changes."""
    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"
    UNCHANGED = "unchanged"


class VerificationStatus(Enum):
    """Status of file verification."""
    VALID = "valid"
    MODIFIED = "modified"
    MISSING = "missing"
    ERROR = "error"


class AlertLevel(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class FileRecord:
    """Record of a file's hash and metadata."""
    path: Path
    hash_value: str
    algorithm: HashAlgorithm
    size: int
    modified_time: datetime
    permissions: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "path": str(self.path),
            "hash_value": self.hash_value,
            "algorithm": self.algorithm.value,
            "size": self.size,
            "modified_time": self.modified_time.isoformat(),
            "permissions": self.permissions,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FileRecord":
        """Create from dictionary."""
        return cls(
            path=Path(data["path"]),
            hash_value=data["hash_value"],
            algorithm=HashAlgorithm(data["algorithm"]),
            size=data["size"],
            modified_time=datetime.fromisoformat(data["modified_time"]),
            permissions=data.get("permissions"),
            metadata=data.get("metadata", {})
        )


@dataclass
class FileChange:
    """Represents a change to a file."""
    path: Path
    change_type: ChangeType
    old_record: Optional[FileRecord] = None
    new_record: Optional[FileRecord] = None
    detected_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "path": str(self.path),
            "change_type": self.change_type.value,
            "old_record": self.old_record.to_dict() if self.old_record else None,
            "new_record": self.new_record.to_dict() if self.new_record else None,
            "detected_at": self.detected_at.isoformat()
        }


@dataclass
class VerificationResult:
    """Result of file verification."""
    path: Path
    status: VerificationStatus
    expected_hash: str
    actual_hash: Optional[str]
    algorithm: HashAlgorithm
    message: str = ""
    verified_at: datetime = field(default_factory=datetime.now)
    
    @property
    def is_valid(self) -> bool:
        """Check if verification passed."""
        return self.status == VerificationStatus.VALID
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "path": str(self.path),
            "status": self.status.value,
            "expected_hash": self.expected_hash,
            "actual_hash": self.actual_hash,
            "algorithm": self.algorithm.value,
            "message": self.message,
            "verified_at": self.verified_at.isoformat()
        }


@dataclass
class Alert:
    """Alert notification."""
    id: str
    level: AlertLevel
    message: str
    source: str
    changes: List[FileChange] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "level": self.level.value,
            "message": self.message,
            "source": self.source,
            "changes": [c.to_dict() for c in self.changes],
            "timestamp": self.timestamp.isoformat(),
            "acknowledged": self.acknowledged,
            "metadata": self.metadata
        }


@dataclass
class MonitoringConfig:
    """Configuration for file monitoring."""
    paths: List[Path]
    algorithms: List[HashAlgorithm] = field(default_factory=lambda: [HashAlgorithm.SHA256])
    recursive: bool = True
    include_patterns: List[str] = field(default_factory=list)
    exclude_patterns: List[str] = field(default_factory=list)
    check_interval: int = 60  # seconds
    alert_threshold: int = 10  # number of changes before alerting
    enabled: bool = True
