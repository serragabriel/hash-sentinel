"""Custom exceptions for Hash Sentinel."""


class HashSentinelError(Exception):
    """Base exception for all Hash Sentinel errors."""
    pass


class FileAccessError(HashSentinelError):
    """Raised when a file cannot be accessed for hashing."""
    
    def __init__(self, filepath: str, reason: str = None):
        self.filepath = filepath
        self.reason = reason
        message = f"Cannot access file: {filepath}"
        if reason:
            message += f" - {reason}"
        super().__init__(message)


class InvalidAlgorithmError(HashSentinelError):
    """Raised when an unsupported hash algorithm is specified."""
    
    def __init__(self, algorithm: str, supported: list = None):
        self.algorithm = algorithm
        self.supported = supported or []
        message = f"Unsupported hash algorithm: {algorithm}"
        if supported:
            message += f". Supported algorithms: {', '.join(supported)}"
        super().__init__(message)


class BaselineNotFoundError(HashSentinelError):
    """Raised when a baseline snapshot cannot be found."""
    
    def __init__(self, baseline_path: str):
        self.baseline_path = baseline_path
        super().__init__(f"Baseline not found: {baseline_path}")


class BaselineCorruptedError(HashSentinelError):
    """Raised when a baseline snapshot is corrupted or invalid."""
    
    def __init__(self, baseline_path: str, reason: str = None):
        self.baseline_path = baseline_path
        self.reason = reason
        message = f"Baseline corrupted: {baseline_path}"
        if reason:
            message += f" - {reason}"
        super().__init__(message)


class MonitoringError(HashSentinelError):
    """Raised when filesystem monitoring encounters an error."""
    pass


class AlertThresholdExceededError(HashSentinelError):
    """Raised when alert thresholds are exceeded."""
    
    def __init__(self, threshold: int, actual: int):
        self.threshold = threshold
        self.actual = actual
        super().__init__(
            f"Alert threshold exceeded: {actual} changes detected (threshold: {threshold})"
        )
