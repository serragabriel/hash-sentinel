"""Custom exceptions for hash-sentinel."""


class HashSentinelError(Exception):
    """Base exception for all hash-sentinel errors."""
    pass


class HashingError(HashSentinelError):
    """Raised when file hashing fails."""
    pass


class FileAccessError(HashSentinelError):
    """Raised when a file cannot be accessed due to permissions or missing file."""
    pass


class SnapshotError(HashSentinelError):
    """Raised when snapshot operations fail."""
    pass


class DeltaError(HashSentinelError):
    """Raised when delta comparison fails."""
    pass


class ConfigurationError(HashSentinelError):
    """Raised when configuration is invalid."""
    pass


class AlertError(HashSentinelError):
    """Raised when alert dispatch fails."""
    pass


class MonitorError(HashSentinelError):
    """Raised when monitoring operations fail."""
    pass


class WatcherError(HashSentinelError):
    """Raised when file watcher encounters an error."""
    pass
