"""Hash Sentinel - File integrity monitoring using cryptographic hashes."""

from .hasher import HashAlgorithm, compute_hash, compute_file_hash
from .models import FileRecord, FileChange, ChangeType
from .snapshot import Snapshot, SnapshotManager
from .delta import DeltaCalculator, DeltaReport
from .reporter import Reporter, ConsoleReporter, JSONReporter, HTMLReporter
from .alerts import (
    Alert,
    AlertSeverity,
    AlertThreshold,
    AlertHandler,
    AlertManager,
    LoggingAlertHandler,
    CallbackAlertHandler,
    FileAlertHandler
)
from .exceptions import (
    HashSentinelError,
    HashingError,
    SnapshotError,
    MonitorError
)

__version__ = "0.1.0"
__all__ = [
    # Hasher
    "HashAlgorithm",
    "compute_hash",
    "compute_file_hash",
    # Models
    "FileRecord",
    "FileChange",
    "ChangeType",
    # Snapshot
    "Snapshot",
    "SnapshotManager",
    # Delta
    "DeltaCalculator",
    "DeltaReport",
    # Reporter
    "Reporter",
    "ConsoleReporter",
    "JSONReporter",
    "HTMLReporter",
    # Alerts
    "Alert",
    "AlertSeverity",
    "AlertThreshold",
    "AlertHandler",
    "AlertManager",
    "LoggingAlertHandler",
    "CallbackAlertHandler",
    "FileAlertHandler",
    # Exceptions
    "HashSentinelError",
    "HashingError",
    "SnapshotError",
    "MonitorError",
]
