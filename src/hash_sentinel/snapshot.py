"""Baseline snapshot creation and management for file integrity monitoring."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set

from .exceptions import SnapshotError, HashSentinelError
from .hasher import FileHasher
from .models import FileRecord, Snapshot, HashAlgorithm


class SnapshotManager:
    """Manages baseline snapshots for file integrity monitoring."""
    
    def __init__(self, hasher: Optional[FileHasher] = None):
        """Initialize the snapshot manager.
        
        Args:
            hasher: FileHasher instance to use. Creates default if not provided.
        """
        self.hasher = hasher or FileHasher()
    
    def create_snapshot(
        self,
        paths: List[Path],
        name: Optional[str] = None,
        algorithms: Optional[List[HashAlgorithm]] = None,
        recursive: bool = True,
        exclude_patterns: Optional[List[str]] = None
    ) -> Snapshot:
        """Create a new baseline snapshot of specified paths.
        
        Args:
            paths: List of file or directory paths to include.
            name: Optional name for the snapshot.
            algorithms: Hash algorithms to use. Defaults to SHA-256.
            recursive: Whether to recursively scan directories.
            exclude_patterns: Glob patterns for files to exclude.
            
        Returns:
            Snapshot object containing all file records.
            
        Raises:
            SnapshotError: If snapshot creation fails.
        """
        if algorithms is None:
            algorithms = [HashAlgorithm.SHA256]
        
        if exclude_patterns is None:
            exclude_patterns = []
        
        files: Dict[str, FileRecord] = {}
        errors: List[str] = []
        
        for path in paths:
            path = Path(path).resolve()
            
            if not path.exists():
                errors.append(f"Path does not exist: {path}")
                continue
            
            if path.is_file():
                record = self._create_file_record(path, algorithms)
                if record:
                    files[str(path)] = record
            elif path.is_dir():
                dir_files = self._scan_directory(
                    path, algorithms, recursive, exclude_patterns
                )
                files.update(dir_files)
        
        snapshot = Snapshot(
            name=name or f"snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            created_at=datetime.now(),
            algorithms=algorithms,
            files=files,
            root_paths=[str(p) for p in paths],
            errors=errors if errors else None
        )
        
        return snapshot
    
    def _scan_directory(
        self,
        directory: Path,
        algorithms: List[HashAlgorithm],
        recursive: bool,
        exclude_patterns: List[str]
    ) -> Dict[str, FileRecord]:
        """Scan a directory and create file records.
        
        Args:
            directory: Directory path to scan.
            algorithms: Hash algorithms to use.
            recursive: Whether to scan recursively.
            exclude_patterns: Patterns to exclude.
            
        Returns:
            Dictionary mapping file paths to FileRecord objects.
        """
        files: Dict[str, FileRecord] = {}
        
        try:
            if recursive:
                file_iter = directory.rglob('*')
            else:
                file_iter = directory.glob('*')
            
            for file_path in file_iter:
                if not file_path.is_file():
                    continue
                
                if self._should_exclude(file_path, exclude_patterns):
                    continue
                
                record = self._create_file_record(file_path, algorithms)
                if record:
                    files[str(file_path)] = record
                    
        except PermissionError as e:
            raise SnapshotError(f"Permission denied scanning {directory}: {e}")
        except OSError as e:
            raise SnapshotError(f"Error scanning {directory}: {e}")
        
        return files
    
    def _create_file_record(
        self,
        file_path: Path,
        algorithms: List[HashAlgorithm]
    ) -> Optional[FileRecord]:
        """Create a FileRecord for a single file.
        
        Args:
            file_path: Path to the file.
            algorithms: Hash algorithms to compute.
            
        Returns:
            FileRecord or None if file cannot be processed.
        """
        try:
            stat = file_path.stat()
            hashes = {}
            
            for algo in algorithms:
                hash_value = self.hasher.hash_file(file_path, algo)
                hashes[algo] = hash_value
            
            return FileRecord(
                path=str(file_path),
                size=stat.st_size,
                modified_time=datetime.fromtimestamp(stat.st_mtime),
                hashes=hashes,
                permissions=oct(stat.st_mode)[-3:]
            )
        except (PermissionError, OSError):
            return None
    
    def _should_exclude(self, file_path: Path, patterns: List[str]) -> bool:
        """Check if a file should be excluded based on patterns.
        
        Args:
            file_path: Path to check.
            patterns: Glob patterns to match against.
            
        Returns:
            True if file should be excluded.
        """
        for pattern in patterns:
            if file_path.match(pattern):
                return True
        return False
    
    def save_snapshot(self, snapshot: Snapshot, output_path: Path) -> None:
        """Save a snapshot to a JSON file.
        
        Args:
            snapshot: Snapshot to save.
            output_path: Path to save the snapshot file.
            
        Raises:
            SnapshotError: If saving fails.
        """
        try:
            data = {
                'name': snapshot.name,
                'created_at': snapshot.created_at.isoformat(),
                'algorithms': [algo.value for algo in snapshot.algorithms],
                'root_paths': snapshot.root_paths,
                'errors': snapshot.errors,
                'files': {
                    path: {
                        'path': record.path,
                        'size': record.size,
                        'modified_time': record.modified_time.isoformat(),
                        'hashes': {algo.value: h for algo, h in record.hashes.items()},
                        'permissions': record.permissions
                    }
                    for path, record in snapshot.files.items()
                }
            }
            
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w') as f:
                json.dump(data, f, indent=2)
                
        except OSError as e:
            raise SnapshotError(f"Failed to save snapshot: {e}")
    
    def load_snapshot(self, input_path: Path) -> Snapshot:
        """Load a snapshot from a JSON file.
        
        Args:
            input_path: Path to the snapshot file.
            
        Returns:
            Loaded Snapshot object.
            
        Raises:
            SnapshotError: If loading fails.
        """
        try:
            with open(input_path, 'r') as f:
                data = json.load(f)
            
            files = {}
            for path, record_data in data['files'].items():
                files[path] = FileRecord(
                    path=record_data['path'],
                    size=record_data['size'],
                    modified_time=datetime.fromisoformat(record_data['modified_time']),
                    hashes={
                        HashAlgorithm(algo): h 
                        for algo, h in record_data['hashes'].items()
                    },
                    permissions=record_data['permissions']
                )
            
            return Snapshot(
                name=data['name'],
                created_at=datetime.fromisoformat(data['created_at']),
                algorithms=[HashAlgorithm(a) for a in data['algorithms']],
                files=files,
                root_paths=data['root_paths'],
                errors=data.get('errors')
            )
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            raise SnapshotError(f"Invalid snapshot file format: {e}")
        except OSError as e:
            raise SnapshotError(f"Failed to load snapshot: {e}")
