"""Cryptographic hash computation module.

This module provides functionality for computing cryptographic hashes
of files using multiple algorithms (SHA-256, SHA-512, MD5).
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import BinaryIO, Literal, Union

from .exceptions import HashSentinelError, FileAccessError

# Type alias for supported hash algorithms
HashAlgorithm = Literal["sha256", "sha512", "md5"]

# Default buffer size for file reading (64KB)
DEFAULT_BUFFER_SIZE: int = 65536

# Supported hash algorithms mapping
SUPPORTED_ALGORITHMS: dict[str, type] = {
    "sha256": hashlib.sha256,
    "sha512": hashlib.sha512,
    "md5": hashlib.md5,
}


class FileHasher:
    """Computes cryptographic hashes for files.
    
    This class provides methods to compute hash digests of files using
    various cryptographic algorithms. It supports streaming large files
    to minimize memory usage.
    
    Attributes:
        algorithm: The hash algorithm to use (sha256, sha512, or md5).
        buffer_size: Size of chunks to read from files.
    
    Example:
        >>> hasher = FileHasher(algorithm="sha256")
        >>> digest = hasher.hash_file("/path/to/file.txt")
        >>> print(digest)
        'a3b2c1d4e5f6...'
    """
    
    def __init__(
        self,
        algorithm: HashAlgorithm = "sha256",
        buffer_size: int = DEFAULT_BUFFER_SIZE
    ) -> None:
        """Initialize the FileHasher.
        
        Args:
            algorithm: Hash algorithm to use. Defaults to "sha256".
            buffer_size: Size of buffer for reading files. Defaults to 64KB.
        
        Raises:
            HashSentinelError: If the algorithm is not supported.
        """
        if algorithm not in SUPPORTED_ALGORITHMS:
            raise HashSentinelError(
                f"Unsupported algorithm: {algorithm}. "
                f"Supported: {list(SUPPORTED_ALGORITHMS.keys())}"
            )
        self.algorithm: HashAlgorithm = algorithm
        self.buffer_size: int = buffer_size
    
    def hash_file(self, file_path: Union[str, Path]) -> str:
        """Compute the hash digest of a file.
        
        Args:
            file_path: Path to the file to hash.
        
        Returns:
            Hexadecimal string representation of the hash digest.
        
        Raises:
            FileAccessError: If the file cannot be read.
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileAccessError(f"File not found: {path}")
        
        if not path.is_file():
            raise FileAccessError(f"Not a file: {path}")
        
        try:
            with open(path, "rb") as f:
                return self._compute_hash(f)
        except PermissionError as e:
            raise FileAccessError(f"Permission denied: {path}") from e
        except OSError as e:
            raise FileAccessError(f"Error reading file {path}: {e}") from e
    
    def hash_bytes(self, data: bytes) -> str:
        """Compute the hash digest of bytes.
        
        Args:
            data: Bytes to hash.
        
        Returns:
            Hexadecimal string representation of the hash digest.
        """
        hasher = SUPPORTED_ALGORITHMS[self.algorithm]()
        hasher.update(data)
        return hasher.hexdigest()
    
    def _compute_hash(self, file_obj: BinaryIO) -> str:
        """Compute hash from a file object.
        
        Args:
            file_obj: Binary file object to read from.
        
        Returns:
            Hexadecimal string representation of the hash digest.
        """
        hasher = SUPPORTED_ALGORITHMS[self.algorithm]()
        
        while chunk := file_obj.read(self.buffer_size):
            hasher.update(chunk)
        
        return hasher.hexdigest()
    
    def verify_file(self, file_path: Union[str, Path], expected_hash: str) -> bool:
        """Verify a file against an expected hash.
        
        Args:
            file_path: Path to the file to verify.
            expected_hash: Expected hash digest.
        
        Returns:
            True if the file hash matches the expected hash, False otherwise.
        """
        actual_hash = self.hash_file(file_path)
        return actual_hash.lower() == expected_hash.lower()


def compute_hash(
    file_path: Union[str, Path],
    algorithm: HashAlgorithm = "sha256"
) -> str:
    """Convenience function to compute a file hash.
    
    Args:
        file_path: Path to the file to hash.
        algorithm: Hash algorithm to use. Defaults to "sha256".
    
    Returns:
        Hexadecimal string representation of the hash digest.
    
    Example:
        >>> hash_value = compute_hash("/path/to/file.txt", "sha256")
    """
    hasher = FileHasher(algorithm=algorithm)
    return hasher.hash_file(file_path)
