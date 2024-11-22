"""Custom exceptions for the hash_sentinel package."""


class HashSentinelError(Exception):
    """Base exception for all hash_sentinel errors."""
    pass


class HashingError(HashSentinelError):
    """Raised when file hashing operations fail."""
    pass


class MonitorError(HashSentinelError):
    """Raised when filesystem monitoring operations fail."""
    pass


class SnapshotError(HashSentinelError):
    """Raised when snapshot operations fail."""
    pass


class ConfigurationError(HashSentinelError):
    """Raised when configuration is invalid."""
    pass


class AlertError(HashSentinelError):
    """Raised when alert delivery fails."""
    pass
