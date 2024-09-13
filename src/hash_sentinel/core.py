"""Core functionality for hash-based file integrity monitoring."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union

from .hasher import FileHasher


class HashSentinel:
    """Main class for file integrity monitoring using cryptographic hashes."""

    SUPPORTED_ALGORITHMS = ('md5', 'sha256', 'sha512')

    def __init__(self, algorithm: str = 'sha256'):
        """
        Initialize HashSentinel with specified hash algorithm.

        Args:
            algorithm: Hash algorithm to use ('md5', 'sha256', 'sha512')
        """
        algorithm = algorithm.lower()
        if algorithm not in self.SUPPORTED_ALGORITHMS:
            raise ValueError(
                f"Unsupported algorithm: {algorithm}. "
                f"Supported: {self.SUPPORTED_ALGORITHMS}"
            )
        self.algorithm = algorithm
        self.hasher = FileHasher(algorithm)

    def create_baseline(
        self,
        path: Union[str, Path],
        output_file: Union[str, Path],
        exclude_patterns: Optional[List[str]] = None
    ) -> Dict:
        """
        Create a baseline snapshot of file hashes.

        Args:
            path: File or directory to snapshot
            output_file: Path to save the baseline JSON
            exclude_patterns: List of glob patterns to exclude

        Returns:
            Dictionary containing baseline data
        """
        path = Path(path)
        exclude_patterns = exclude_patterns or []

        baseline = {
            'created_at': datetime.utcnow().isoformat(),
            'algorithm': self.algorithm,
            'root_path': str(path.absolute()),
            'files': {}
        }

        files = self._collect_files(path, exclude_patterns)
        for file_path in files:
            try:
                file_hash = self.hasher.hash_file(file_path)
                stat = file_path.stat()
                baseline['files'][str(file_path)] = {
                    'hash': file_hash,
                    'size': stat.st_size,
                    'mtime': stat.st_mtime
                }
            except (IOError, OSError) as e:
                baseline['files'][str(file_path)] = {
                    'error': str(e)
                }

        with open(output_file, 'w') as f:
            json.dump(baseline, f, indent=2)

        return baseline

    def compare_baseline(
        self,
        path: Union[str, Path],
        baseline_file: Union[str, Path]
    ) -> List[Dict]:
        """
        Compare current state against a baseline snapshot.

        Args:
            path: File or directory to check
            baseline_file: Path to baseline JSON file

        Returns:
            List of change records with status and details
        """
        path = Path(path)

        with open(baseline_file, 'r') as f:
            baseline = json.load(f)

        # Verify algorithm matches
        if baseline['algorithm'] != self.algorithm:
            raise ValueError(
                f"Algorithm mismatch: baseline uses {baseline['algorithm']}, "
                f"but sentinel configured with {self.algorithm}"
            )

        changes = []
        baseline_files = set(baseline['files'].keys())
        current_files = set(str(p) for p in self._collect_files(path, []))

        # Check for modified and unchanged files
        for file_path_str in baseline_files & current_files:
            file_path = Path(file_path_str)
            baseline_data = baseline['files'][file_path_str]

            if 'error' in baseline_data:
                continue

            try:
                current_hash = self.hasher.hash_file(file_path)
                if current_hash != baseline_data['hash']:
                    changes.append({
                        'status': 'modified',
                        'path': file_path_str,
                        'old_hash': baseline_data['hash'],
                        'new_hash': current_hash
                    })
            except (IOError, OSError) as e:
                changes.append({
                    'status': 'error',
                    'path': file_path_str,
                    'message': str(e)
                })

        # Check for deleted files
        for file_path_str in baseline_files - current_files:
            changes.append({
                'status': 'deleted',
                'path': file_path_str
            })

        # Check for new files
        for file_path_str in current_files - baseline_files:
            file_path = Path(file_path_str)
            try:
                current_hash = self.hasher.hash_file(file_path)
                changes.append({
                    'status': 'added',
                    'path': file_path_str,
                    'hash': current_hash
                })
            except (IOError, OSError):
                changes.append({
                    'status': 'added',
                    'path': file_path_str,
                    'hash': None
                })

        return changes

    def _collect_files(
        self,
        path: Path,
        exclude_patterns: List[str]
    ) -> List[Path]:
        """Collect all files from path, respecting exclusions."""
        files = []

        if path.is_file():
            return [path]

        for root, _, filenames in os.walk(path):
            root_path = Path(root)
            for filename in filenames:
                file_path = root_path / filename
                
                # Check exclusion patterns
                excluded = False
                for pattern in exclude_patterns:
                    if file_path.match(pattern):
                        excluded = True
                        break
                
                if not excluded:
                    files.append(file_path)

        return sorted(files)
