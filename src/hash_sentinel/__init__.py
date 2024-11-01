"""Hash Sentinel - File integrity monitoring using cryptographic hashes."""

from hash_sentinel.exceptions import (
    HashSentinelError,
    FileAccessError,
    InvalidAlgorithmError,
    BaselineNotFoundError,
    BaselineCorruptedError,
    MonitoringError,
    AlertThresholdExceededError,
)
from hash_sentinel.models import (
    ChangeType,
    FileRecord,
    FileChange,
    Baseline,
    DeltaReport,
)

__version__ = "0.1.0"
__all__ = [
    # Exceptions
    "HashSentinelError",
    "FileAccessError",
    "InvalidAlgorithmError",
    "BaselineNotFoundError",
    "BaselineCorruptedError",
    "MonitoringError",
    "AlertThresholdExceededError",
    # Models
    "ChangeType",
    "FileRecord",
    "FileChange",
    "Baseline",
    "DeltaReport",
]
