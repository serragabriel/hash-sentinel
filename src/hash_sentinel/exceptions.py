"""Custom exceptions for Hash Sentinel.

This module defines all custom exceptions used throughout the library,
providing specific error types for different failure scenarios.
"""

from __future__ import annotations

from typing import Optional, Any


class HashSentinelError(Exception):
    """Base exception for all Hash Sentinel errors.
    
    All custom exceptions in this library inherit from this class,
    allowing for easy catching of any library-specific error.
    
    Attributes:
        message: Human-readable error message.
        details: Optional dictionary with additional error details.
    
    Example:
        >>> try:
        ...     raise HashSentinelError("Something went wrong")
        ... except HashSentinelError as e:
        ...     print(f"Error: {e}")
    """
    
    def __init__(
        self,
        message: str,
        details: Optional[dict[str, Any]] = None
    ) -> None:
        """Initialize the exception.
        
        Args:
            message: Human-readable error message.
            details: Optional dictionary with additional context.
        """
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def __str__(self) -> str:
        """Return string representation of the error."""
        if self.details:
            return f"{self.message} (details: {self.details})"
        return self.message


class FileAccessError(HashSentinelError):
    """Raised when a file cannot be accessed.
    
    This exception is raised when file operations fail due to
    permissions, missing files, or other I/O issues.
    
    Attributes:
        file_path: Path to the file that couldn't be accessed.
    """
    
    def __init__(
        self,
        message: str,
        file_path: Optional[str] = None,
        details: Optional[dict[str, Any]] = None
    ) -> None:
        """Initialize the exception.
        
        Args:
            message: Human-readable error message.
            file_path: Path to the problematic file.
            details: Optional dictionary with additional context.
        """
        super().__init__(message, details)
        self.file_path = file_path


class SnapshotError(HashSentinelError):
    """Raised when snapshot operations fail.
    
    This includes errors during snapshot creation, loading,
    saving, or comparison operations.
    """
    pass


class ConfigurationError(HashSentinelError):
    """Raised when configuration is invalid or missing.
    
    This exception indicates problems with configuration files,
    missing required settings, or invalid configuration values.
    """
    pass


class ValidationError(HashSentinelError):
    """Raised when validation fails.
    
    This exception is raised when input validation fails,
    such as invalid file paths, unsupported algorithms, etc.
    
    Attributes:
        field: The field or parameter that failed validation.
        value: The invalid value that was provided.
    """
    
    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        value: Optional[Any] = None,
        details: Optional[dict[str, Any]] = None
    ) -> None:
        """Initialize the exception.
        
        Args:
            message: Human-readable error message.
            field: Name of the field that failed validation.
            value: The invalid value.
            details: Optional dictionary with additional context.
        """
        super().__init__(message, details)
        self.field = field
        self.value = value


class AlertError(HashSentinelError):
    """Raised when alert operations fail.
    
    This includes errors during alert creation, delivery,
    or acknowledgment operations.
    """
    pass


class DatabaseError(HashSentinelError):
    """Raised when database operations fail.
    
    This exception indicates problems with the snapshot database,
    including connection issues, query failures, or data corruption.
    """
    pass


class MonitorError(HashSentinelError):
    """Raised when filesystem monitoring fails.
    
    This exception is raised when the filesystem watcher encounters
    errors during monitoring operations.
    """
    pass


class BackupError(HashSentinelError):
    """Raised when backup operations fail.
    
    This includes errors during backup creation, restoration,
    or verification operations.
    """
    pass
