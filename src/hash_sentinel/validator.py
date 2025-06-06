"""Integrity validation and verification utilities."""

import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

from .hasher import FileHasher
from .snapshot import Snapshot, SnapshotManager
from .models import FileRecord, HashAlgorithm, VerificationResult, VerificationStatus
from .exceptions import HashSentinelError, ValidationError


class IntegrityValidator:
    """Validates file integrity against stored baselines."""
    
    def __init__(
        self,
        hasher: Optional[FileHasher] = None,
        snapshot_manager: Optional[SnapshotManager] = None,
        max_workers: int = 4
    ):
        self.hasher = hasher or FileHasher()
        self.snapshot_manager = snapshot_manager or SnapshotManager()
        self.max_workers = max_workers
    
    def verify_file(
        self,
        file_path: Path,
        expected_hash: str,
        algorithm: HashAlgorithm = HashAlgorithm.SHA256
    ) -> VerificationResult:
        """Verify a single file against an expected hash."""
        file_path = Path(file_path)
        
        if not file_path.exists():
            return VerificationResult(
                path=file_path,
                status=VerificationStatus.MISSING,
                expected_hash=expected_hash,
                actual_hash=None,
                algorithm=algorithm,
                message="File does not exist"
            )
        
        try:
            actual_hash = self.hasher.hash_file(file_path, algorithm)
            
            if actual_hash == expected_hash:
                return VerificationResult(
                    path=file_path,
                    status=VerificationStatus.VALID,
                    expected_hash=expected_hash,
                    actual_hash=actual_hash,
                    algorithm=algorithm,
                    message="File integrity verified"
                )
            else:
                return VerificationResult(
                    path=file_path,
                    status=VerificationStatus.MODIFIED,
                    expected_hash=expected_hash,
                    actual_hash=actual_hash,
                    algorithm=algorithm,
                    message="File has been modified"
                )
        except Exception as e:
            return VerificationResult(
                path=file_path,
                status=VerificationStatus.ERROR,
                expected_hash=expected_hash,
                actual_hash=None,
                algorithm=algorithm,
                message=f"Verification error: {str(e)}"
            )
    
    def verify_against_snapshot(
        self,
        snapshot: Snapshot,
        base_path: Optional[Path] = None
    ) -> List[VerificationResult]:
        """Verify all files in a snapshot."""
        results = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {}
            
            for record in snapshot.files:
                file_path = record.path
                if base_path:
                    file_path = base_path / file_path
                
                future = executor.submit(
                    self.verify_file,
                    file_path,
                    record.hash_value,
                    record.algorithm
                )
                futures[future] = record
            
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
        
        return results
    
    def verify_directory(
        self,
        directory: Path,
        snapshot_name: str
    ) -> Tuple[List[VerificationResult], List[Path]]:
        """Verify a directory against a named snapshot.
        
        Returns:
            Tuple of (verification results, new files not in snapshot)
        """
        snapshot = self.snapshot_manager.load_snapshot(snapshot_name)
        if not snapshot:
            raise ValidationError(f"Snapshot '{snapshot_name}' not found")
        
        directory = Path(directory)
        results = self.verify_against_snapshot(snapshot, directory)
        
        # Find new files not in snapshot
        snapshot_paths = {record.path for record in snapshot.files}
        current_files = set()
        
        for root, _, files in os.walk(directory):
            for file in files:
                file_path = Path(root) / file
                relative_path = file_path.relative_to(directory)
                current_files.add(relative_path)
        
        new_files = [directory / p for p in current_files - snapshot_paths]
        
        return results, new_files
    
    def quick_verify(
        self,
        file_path: Path,
        expected_hash: str
    ) -> bool:
        """Quick verification returning just True/False."""
        result = self.verify_file(file_path, expected_hash)
        return result.status == VerificationStatus.VALID
    
    def batch_verify(
        self,
        verifications: List[Tuple[Path, str, HashAlgorithm]]
    ) -> Dict[Path, VerificationResult]:
        """Verify multiple files in batch.
        
        Args:
            verifications: List of (file_path, expected_hash, algorithm) tuples
        
        Returns:
            Dictionary mapping file paths to verification results
        """
        results = {}
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(self.verify_file, path, hash_val, algo): path
                for path, hash_val, algo in verifications
            }
            
            for future in as_completed(futures):
                path = futures[future]
                results[path] = future.result()
        
        return results


class ChecksumValidator:
    """Validates files against checksum files (e.g., SHA256SUMS)."""
    
    def __init__(self, hasher: Optional[FileHasher] = None):
        self.hasher = hasher or FileHasher()
    
    def parse_checksum_file(
        self,
        checksum_file: Path
    ) -> Dict[Path, str]:
        """Parse a standard checksum file format."""
        checksums = {}
        checksum_file = Path(checksum_file)
        
        with open(checksum_file, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                # Handle both "hash  filename" and "hash *filename" formats
                parts = line.split(None, 1)
                if len(parts) == 2:
                    hash_value, filename = parts
                    # Remove leading * or space from filename
                    filename = filename.lstrip('* ')
                    checksums[Path(filename)] = hash_value
        
        return checksums
    
    def verify_checksum_file(
        self,
        checksum_file: Path,
        base_dir: Optional[Path] = None,
        algorithm: HashAlgorithm = HashAlgorithm.SHA256
    ) -> List[VerificationResult]:
        """Verify all files listed in a checksum file."""
        checksum_file = Path(checksum_file)
        base_dir = base_dir or checksum_file.parent
        
        checksums = self.parse_checksum_file(checksum_file)
        validator = IntegrityValidator(hasher=self.hasher)
        
        verifications = [
            (base_dir / path, hash_val, algorithm)
            for path, hash_val in checksums.items()
        ]
        
        results_dict = validator.batch_verify(verifications)
        return list(results_dict.values())
    
    def generate_checksum_file(
        self,
        files: List[Path],
        output_path: Path,
        algorithm: HashAlgorithm = HashAlgorithm.SHA256,
        relative_to: Optional[Path] = None
    ) -> None:
        """Generate a checksum file for a list of files."""
        lines = []
        
        for file_path in files:
            file_path = Path(file_path)
            if not file_path.exists():
                continue
            
            hash_value = self.hasher.hash_file(file_path, algorithm)
            
            display_path = file_path
            if relative_to:
                try:
                    display_path = file_path.relative_to(relative_to)
                except ValueError:
                    pass
            
            lines.append(f"{hash_value}  {display_path}")
        
        with open(output_path, 'w') as f:
            f.write('\n'.join(lines) + '\n')


def verify_file_integrity(
    file_path: Path,
    expected_hash: str,
    algorithm: HashAlgorithm = HashAlgorithm.SHA256
) -> bool:
    """Convenience function for quick file verification."""
    validator = IntegrityValidator()
    return validator.quick_verify(file_path, expected_hash)
