"""Multi-algorithm hash computation for file fingerprinting."""

import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Union
from enum import Enum


class HashAlgorithm(Enum):
    """Supported hash algorithms."""
    MD5 = "md5"
    SHA256 = "sha256"
    SHA512 = "sha512"


class FileHasher:
    """Compute cryptographic hashes for files using multiple algorithms."""
    
    DEFAULT_ALGORITHMS = [HashAlgorithm.SHA256]
    CHUNK_SIZE = 8192  # 8KB chunks for memory-efficient reading
    
    def __init__(
        self,
        algorithms: Optional[List[HashAlgorithm]] = None,
        chunk_size: int = CHUNK_SIZE
    ):
        """Initialize the FileHasher.
        
        Args:
            algorithms: List of hash algorithms to use. Defaults to SHA-256.
            chunk_size: Size of chunks to read from files.
        """
        self.algorithms = algorithms or self.DEFAULT_ALGORITHMS
        self.chunk_size = chunk_size
    
    def _get_hashlib_function(self, algorithm: HashAlgorithm):
        """Get the hashlib function for a given algorithm."""
        mapping = {
            HashAlgorithm.MD5: hashlib.md5,
            HashAlgorithm.SHA256: hashlib.sha256,
            HashAlgorithm.SHA512: hashlib.sha512,
        }
        return mapping[algorithm]
    
    def compute_hash(
        self,
        file_path: Union[str, Path],
        algorithm: HashAlgorithm
    ) -> str:
        """Compute a single hash for a file.
        
        Args:
            file_path: Path to the file to hash.
            algorithm: Hash algorithm to use.
            
        Returns:
            Hexadecimal hash digest string.
            
        Raises:
            FileNotFoundError: If the file doesn't exist.
            PermissionError: If the file can't be read.
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not file_path.is_file():
            raise ValueError(f"Path is not a file: {file_path}")
        
        hash_func = self._get_hashlib_function(algorithm)()
        
        with open(file_path, "rb") as f:
            while chunk := f.read(self.chunk_size):
                hash_func.update(chunk)
        
        return hash_func.hexdigest()
    
    def compute_hashes(
        self,
        file_path: Union[str, Path],
        algorithms: Optional[List[HashAlgorithm]] = None
    ) -> Dict[str, str]:
        """Compute multiple hashes for a file.
        
        Args:
            file_path: Path to the file to hash.
            algorithms: List of algorithms to use. Defaults to instance algorithms.
            
        Returns:
            Dictionary mapping algorithm names to hash digests.
        """
        file_path = Path(file_path)
        algorithms = algorithms or self.algorithms
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not file_path.is_file():
            raise ValueError(f"Path is not a file: {file_path}")
        
        # Create hash objects for all algorithms
        hashers = {
            algo: self._get_hashlib_function(algo)()
            for algo in algorithms
        }
        
        # Read file once and update all hashers
        with open(file_path, "rb") as f:
            while chunk := f.read(self.chunk_size):
                for hasher in hashers.values():
                    hasher.update(chunk)
        
        return {
            algo.value: hasher.hexdigest()
            for algo, hasher in hashers.items()
        }
    
    def compute_string_hash(
        self,
        data: Union[str, bytes],
        algorithm: HashAlgorithm = HashAlgorithm.SHA256
    ) -> str:
        """Compute hash of a string or bytes object.
        
        Args:
            data: String or bytes to hash.
            algorithm: Hash algorithm to use.
            
        Returns:
            Hexadecimal hash digest string.
        """
        if isinstance(data, str):
            data = data.encode("utf-8")
        
        hash_func = self._get_hashlib_function(algorithm)()
        hash_func.update(data)
        return hash_func.hexdigest()


def quick_hash(
    file_path: Union[str, Path],
    algorithm: HashAlgorithm = HashAlgorithm.SHA256
) -> str:
    """Convenience function for quick single-file hashing.
    
    Args:
        file_path: Path to the file to hash.
        algorithm: Hash algorithm to use. Defaults to SHA-256.
        
    Returns:
        Hexadecimal hash digest string.
    """
    hasher = FileHasher()
    return hasher.compute_hash(file_path, algorithm)
