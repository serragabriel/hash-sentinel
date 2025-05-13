"""File hashing utilities with multi-algorithm support."""

import hashlib
from pathlib import Path
from typing import BinaryIO

from .exceptions import HashingError, FileAccessError
from .models import HashAlgorithm, FileHash


class FileHasher:
    """Computes cryptographic hashes for files."""
    
    ALGORITHMS = {
        HashAlgorithm.MD5: hashlib.md5,
        HashAlgorithm.SHA256: hashlib.sha256,
        HashAlgorithm.SHA512: hashlib.sha512,
    }
    
    DEFAULT_BUFFER_SIZE = 65536  # 64KB
    
    def __init__(self, algorithm: HashAlgorithm = HashAlgorithm.SHA256, buffer_size: int = None):
        """Initialize hasher with specified algorithm.
        
        Args:
            algorithm: Hash algorithm to use
            buffer_size: Size of read buffer in bytes
        """
        self.algorithm = algorithm
        self.buffer_size = buffer_size or self.DEFAULT_BUFFER_SIZE
        
        if algorithm not in self.ALGORITHMS:
            raise HashingError(f"Unsupported algorithm: {algorithm}")
    
    def hash_file(self, file_path: Path) -> FileHash:
        """Compute hash of a file.
        
        Args:
            file_path: Path to the file to hash
            
        Returns:
            FileHash object containing file metadata and hash
            
        Raises:
            FileAccessError: If file cannot be read due to permissions or missing file
            HashingError: If hashing fails for other reasons
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileAccessError(f"File not found: {path}")
        
        if not path.is_file():
            raise FileAccessError(f"Not a regular file: {path}")
        
        try:
            # Check read permission before attempting to hash
            if not self._can_read(path):
                raise FileAccessError(f"Permission denied: {path}")
            
            stat_info = path.stat()
            hash_value = self._compute_hash(path)
            
            return FileHash(
                path=path,
                algorithm=self.algorithm,
                hash_value=hash_value,
                size=stat_info.st_size,
                modified_time=stat_info.st_mtime
            )
        except PermissionError as e:
            raise FileAccessError(f"Permission denied: {path}") from e
        except OSError as e:
            raise FileAccessError(f"Cannot access file {path}: {e}") from e
        except Exception as e:
            if isinstance(e, FileAccessError):
                raise
            raise HashingError(f"Failed to hash {path}: {e}") from e
    
    def _can_read(self, path: Path) -> bool:
        """Check if file is readable.
        
        Args:
            path: Path to check
            
        Returns:
            True if file can be read, False otherwise
        """
        try:
            with open(path, 'rb'):
                return True
        except (PermissionError, OSError):
            return False
    
    def _compute_hash(self, path: Path) -> str:
        """Compute hash value for file.
        
        Args:
            path: Path to file
            
        Returns:
            Hexadecimal hash string
        """
        hasher = self.ALGORITHMS[self.algorithm]()
        
        with open(path, 'rb') as f:
            self._hash_stream(f, hasher)
        
        return hasher.hexdigest()
    
    def _hash_stream(self, stream: BinaryIO, hasher) -> None:
        """Update hasher with data from stream.
        
        Args:
            stream: Binary stream to read from
            hasher: Hashlib hasher instance
        """
        while True:
            data = stream.read(self.buffer_size)
            if not data:
                break
            hasher.update(data)
    
    def hash_bytes(self, data: bytes) -> str:
        """Compute hash of raw bytes.
        
        Args:
            data: Bytes to hash
            
        Returns:
            Hexadecimal hash string
        """
        hasher = self.ALGORITHMS[self.algorithm]()
        hasher.update(data)
        return hasher.hexdigest()
    
    def verify_file(self, file_path: Path, expected_hash: str) -> bool:
        """Verify file matches expected hash.
        
        Args:
            file_path: Path to file to verify
            expected_hash: Expected hash value
            
        Returns:
            True if hashes match, False otherwise
            
        Raises:
            FileAccessError: If file cannot be read
        """
        try:
            file_hash = self.hash_file(file_path)
            return file_hash.hash_value.lower() == expected_hash.lower()
        except FileAccessError:
            raise
        except HashingError:
            return False
