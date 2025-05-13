"""Snapshot management for file integrity baselines."""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set

from .exceptions import SnapshotError, FileAccessError
from .hasher import FileHasher
from .models import HashAlgorithm, FileHash, Snapshot


logger = logging.getLogger(__name__)


class SnapshotManager:
    """Creates and manages file integrity snapshots."""
    
    def __init__(self, hasher: Optional[FileHasher] = None):
        """Initialize snapshot manager.
        
        Args:
            hasher: FileHasher instance to use for hashing
        """
        self.hasher = hasher or FileHasher()
        self._skipped_files: List[Dict] = []
    
    @property
    def skipped_files(self) -> List[Dict]:
        """Get list of files skipped during last snapshot operation."""
        return self._skipped_files.copy()
    
    def create_snapshot(
        self,
        paths: List[Path],
        name: Optional[str] = None,
        recursive: bool = True,
        exclude_patterns: Optional[List[str]] = None,
        fail_on_error: bool = False
    ) -> Snapshot:
        """Create a snapshot of files at given paths.
        
        Args:
            paths: List of files or directories to include
            name: Optional snapshot name
            recursive: Whether to recurse into directories
            exclude_patterns: Glob patterns to exclude
            fail_on_error: If True, raise on file access errors; if False, skip and log
            
        Returns:
            Snapshot containing file hashes
            
        Raises:
            SnapshotError: If snapshot creation fails
            FileAccessError: If fail_on_error is True and a file cannot be accessed
        """
        self._skipped_files = []
        exclude_patterns = exclude_patterns or []
        file_hashes: Dict[str, FileHash] = {}
        
        try:
            all_files = self._collect_files(paths, recursive, exclude_patterns)
            
            for file_path in all_files:
                try:
                    file_hash = self.hasher.hash_file(file_path)
                    file_hashes[str(file_path.absolute())] = file_hash
                except FileAccessError as e:
                    if fail_on_error:
                        raise
                    logger.warning(f"Skipping file due to access error: {e}")
                    self._skipped_files.append({
                        'path': str(file_path),
                        'error': str(e),
                        'error_type': 'access_error'
                    })
                except Exception as e:
                    if fail_on_error:
                        raise SnapshotError(f"Failed to hash {file_path}: {e}") from e
                    logger.warning(f"Skipping file due to error: {file_path} - {e}")
                    self._skipped_files.append({
                        'path': str(file_path),
                        'error': str(e),
                        'error_type': 'hashing_error'
                    })
            
            return Snapshot(
                name=name or f"snapshot_{datetime.now().isoformat()}",
                created_at=datetime.now(),
                algorithm=self.hasher.algorithm,
                files=file_hashes,
                skipped_count=len(self._skipped_files)
            )
        except FileAccessError:
            raise
        except SnapshotError:
            raise
        except Exception as e:
            raise SnapshotError(f"Failed to create snapshot: {e}") from e
    
    def _collect_files(
        self,
        paths: List[Path],
        recursive: bool,
        exclude_patterns: List[str]
    ) -> Set[Path]:
        """Collect all files from paths.
        
        Args:
            paths: Starting paths
            recursive: Whether to recurse into directories
            exclude_patterns: Patterns to exclude
            
        Returns:
            Set of file paths
        """
        files = set()
        
        for path in paths:
            path = Path(path)
            
            if not path.exists():
                logger.warning(f"Path does not exist, skipping: {path}")
                self._skipped_files.append({
                    'path': str(path),
                    'error': 'Path does not exist',
                    'error_type': 'not_found'
                })
                continue
            
            if path.is_file():
                if not self._is_excluded(path, exclude_patterns):
                    files.add(path)
            elif path.is_dir():
                try:
                    dir_files = self._scan_directory(path, recursive, exclude_patterns)
                    files.update(dir_files)
                except PermissionError:
                    logger.warning(f"Permission denied for directory: {path}")
                    self._skipped_files.append({
                        'path': str(path),
                        'error': 'Permission denied',
                        'error_type': 'access_error'
                    })
        
        return files
    
    def _scan_directory(
        self,
        directory: Path,
        recursive: bool,
        exclude_patterns: List[str]
    ) -> Set[Path]:
        """Scan directory for files.
        
        Args:
            directory: Directory to scan
            recursive: Whether to recurse
            exclude_patterns: Patterns to exclude
            
        Returns:
            Set of file paths
        """
        files = set()
        
        try:
            if recursive:
                iterator = directory.rglob('*')
            else:
                iterator = directory.glob('*')
            
            for item in iterator:
                try:
                    if item.is_file() and not self._is_excluded(item, exclude_patterns):
                        files.add(item)
                except PermissionError:
                    logger.warning(f"Permission denied: {item}")
                    self._skipped_files.append({
                        'path': str(item),
                        'error': 'Permission denied',
                        'error_type': 'access_error'
                    })
                except OSError as e:
                    logger.warning(f"OS error accessing {item}: {e}")
                    self._skipped_files.append({
                        'path': str(item),
                        'error': str(e),
                        'error_type': 'os_error'
                    })
        except PermissionError:
            raise
        
        return files
    
    def _is_excluded(self, path: Path, patterns: List[str]) -> bool:
        """Check if path matches any exclude pattern.
        
        Args:
            path: Path to check
            patterns: Glob patterns
            
        Returns:
            True if path should be excluded
        """
        for pattern in patterns:
            if path.match(pattern):
                return True
        return False
    
    def save_snapshot(self, snapshot: Snapshot, output_path: Path) -> None:
        """Save snapshot to file.
        
        Args:
            snapshot: Snapshot to save
            output_path: Path to save to
            
        Raises:
            SnapshotError: If save fails
        """
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            data = {
                'name': snapshot.name,
                'created_at': snapshot.created_at.isoformat(),
                'algorithm': snapshot.algorithm.value,
                'skipped_count': getattr(snapshot, 'skipped_count', 0),
                'files': {
                    path: {
                        'hash_value': fh.hash_value,
                        'size': fh.size,
                        'modified_time': fh.modified_time
                    }
                    for path, fh in snapshot.files.items()
                }
            }
            
            with open(output_path, 'w') as f:
                json.dump(data, f, indent=2)
                
        except PermissionError as e:
            raise SnapshotError(f"Permission denied writing to {output_path}") from e
        except Exception as e:
            raise SnapshotError(f"Failed to save snapshot: {e}") from e
    
    def load_snapshot(self, input_path: Path) -> Snapshot:
        """Load snapshot from file.
        
        Args:
            input_path: Path to load from
            
        Returns:
            Loaded snapshot
            
        Raises:
            SnapshotError: If load fails
        """
        try:
            input_path = Path(input_path)
            
            if not input_path.exists():
                raise SnapshotError(f"Snapshot file not found: {input_path}")
            
            with open(input_path, 'r') as f:
                data = json.load(f)
            
            files = {}
            for path, file_data in data['files'].items():
                files[path] = FileHash(
                    path=Path(path),
                    algorithm=HashAlgorithm(data['algorithm']),
                    hash_value=file_data['hash_value'],
                    size=file_data['size'],
                    modified_time=file_data['modified_time']
                )
            
            return Snapshot(
                name=data['name'],
                created_at=datetime.fromisoformat(data['created_at']),
                algorithm=HashAlgorithm(data['algorithm']),
                files=files,
                skipped_count=data.get('skipped_count', 0)
            )
        except PermissionError as e:
            raise SnapshotError(f"Permission denied reading {input_path}") from e
        except json.JSONDecodeError as e:
            raise SnapshotError(f"Invalid snapshot file format: {e}") from e
        except SnapshotError:
            raise
        except Exception as e:
            raise SnapshotError(f"Failed to load snapshot: {e}") from e
