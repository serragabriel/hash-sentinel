"""Hash Sentinel - File integrity monitoring library."""

from .core import HashSentinel
from .hasher import FileHasher, HashAlgorithm
from .monitor import IntegrityMonitor
from .snapshot import Snapshot, SnapshotManager
from .delta import DeltaCalculator, DeltaReport, ChangeType
from .reporter import Reporter, ReportFormat
from .alerts import Alert, AlertLevel, AlertManager, AlertHandler
from .watcher import FileWatcher, WatcherCallback
from .config import Config, load_config
from .scheduler import IntegrityScheduler, ScheduledTask, ScheduleInterval
from .exceptions import (
    HashSentinelError,
    FileAccessError,
    HashingError,
    SnapshotError,
    ConfigurationError,
)

__version__ = "0.1.0"
__all__ = [
    # Core
    "HashSentinel",
    "IntegrityMonitor",
    # Hashing
    "FileHasher",
    "HashAlgorithm",
    # Snapshots
    "Snapshot",
    "SnapshotManager",
    # Delta
    "DeltaCalculator",
    "DeltaReport",
    "ChangeType",
    # Reporting
    "Reporter",
    "ReportFormat",
    # Alerts
    "Alert",
    "AlertLevel",
    "AlertManager",
    "AlertHandler",
    # Watching
    "FileWatcher",
    "WatcherCallback",
    # Configuration
    "Config",
    "load_config",
    # Scheduling
    "IntegrityScheduler",
    "ScheduledTask",
    "ScheduleInterval",
    # Exceptions
    "HashSentinelError",
    "FileAccessError",
    "HashingError",
    "SnapshotError",
    "ConfigurationError",
]
