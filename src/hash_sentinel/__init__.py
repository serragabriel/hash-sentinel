"""Hash Sentinel - File integrity monitoring library."""

from .hasher import FileHasher, HashAlgorithm
from .models import FileRecord, HashResult
from .exceptions import (
    HashSentinelError,
    FileAccessError,
    HashingError,
    SnapshotError,
    ConfigurationError,
)
from .snapshot import Snapshot, SnapshotManager
from .delta import DeltaComparator, DeltaReport, FileChange, ChangeType
from .reporter import (
    BaseReporter,
    TextReporter,
    JSONReporter,
    CSVReporter,
    create_reporter,
)

__version__ = "0.1.0"
__all__ = [
    # Hasher
    "FileHasher",
    "HashAlgorithm",
    # Models
    "FileRecord",
    "HashResult",
    # Exceptions
    "HashSentinelError",
    "FileAccessError",
    "HashingError",
    "SnapshotError",
    "ConfigurationError",
    # Snapshot
    "Snapshot",
    "SnapshotManager",
    # Delta
    "DeltaComparator",
    "DeltaReport",
    "FileChange",
    "ChangeType",
    # Reporter
    "BaseReporter",
    "TextReporter",
    "JSONReporter",
    "CSVReporter",
    "create_reporter",
]
