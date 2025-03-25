"""Hash Sentinel - File integrity monitoring library."""

from .hasher import FileHasher, HashAlgorithm
from .core import HashSentinel
from .models import FileRecord, Snapshot, DeltaType, DeltaEntry
from .snapshot import SnapshotManager
from .delta import DeltaComparer
from .reporter import Reporter, ReportFormat
from .alerts import Alert, AlertLevel, AlertManager
from .watcher import FileWatcher
from .config import Config, ConfigLoader, load_config, get_config
from .exceptions import (
    HashSentinelError,
    HashingError,
    SnapshotError,
    MonitorError,
)

__version__ = "0.1.0"
__all__ = [
    "FileHasher",
    "HashAlgorithm",
    "HashSentinel",
    "FileRecord",
    "Snapshot",
    "DeltaType",
    "DeltaEntry",
    "SnapshotManager",
    "DeltaComparer",
    "Reporter",
    "ReportFormat",
    "Alert",
    "AlertLevel",
    "AlertManager",
    "FileWatcher",
    "Config",
    "ConfigLoader",
    "load_config",
    "get_config",
    "HashSentinelError",
    "HashingError",
    "SnapshotError",
    "MonitorError",
]
