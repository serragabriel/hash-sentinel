"""File hashing utilities with multi-algorithm support."""

import hashlib
from pathlib import Path
from typing import Union


class FileHasher:
    """Compute cryptographic hashes for files."""

    CHUNK_SIZE = 8192  # Read files in 8KB chunks

    def __init__(self, algorithm: str = 'sha256'):
        """
        Initialize hasher with specified algorithm.

        Args:
            algorithm: Hash algorithm ('md5', 'sha256', 'sha512')
        """
        self.algorithm = algorithm.lower()
        self._validate_algorithm()

    def _validate_algorithm(self) -> None:
        """Validate that the algorithm is supported by hashlib."""
        try:
            hashlib.new(self.algorithm)
        except ValueError as e:
            raise ValueError(f"Unsupported hash algorithm: {self.algorithm}") from e

    def _create_hasher(self):
        """Create a new hash object for the configured algorithm."""
        return hashlib.new(self.algorithm)

    def hash_file(self, file_path: Union[str, Path]) -> str:
        """
        Compute hash of a file.

        Args:
            file_path: Path to the file to hash

        Returns:
            Hexadecimal hash string

        Raises:
            IOError: If file cannot be read
        """
        file_path = Path(file_path)
        hasher = self._create_hasher()

        with open(file_path, 'rb') as f:
            while chunk := f.read(self.CHUNK_SIZE):
                hasher.update(chunk)

        return hasher.hexdigest()

    def hash_bytes(self, data: bytes) -> str:
        """
        Compute hash of bytes data.

        Args:
            data: Bytes to hash

        Returns:
            Hexadecimal hash string
        """
        hasher = self._create_hasher()
        hasher.update(data)
        return hasher.hexdigest()

    def hash_string(self, text: str, encoding: str = 'utf-8') -> str:
        """
        Compute hash of a string.

        Args:
            text: String to hash
            encoding: Text encoding to use

        Returns:
            Hexadecimal hash string
        """
        return self.hash_bytes(text.encode(encoding))
