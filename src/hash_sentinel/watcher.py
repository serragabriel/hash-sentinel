"""Filesystem watcher for real-time file change detection."""

import os
import threading
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Set
from dataclasses import dataclass, field
from enum import Enum

from .exceptions import HashSentinelError
from .hasher import FileHasher


class FileEventType(Enum):
    """Types of filesystem events."""
    CREATED = "created"
    MODIFIED = "modified"
    DELETED = "deleted"
    RENAMED = "renamed"


@dataclass
class FileEvent:
    """Represents a filesystem event."""
    event_type: FileEventType
    path: Path
    timestamp: float
    old_path: Optional[Path] = None  # For rename events
    old_hash: Optional[str] = None
    new_hash: Optional[str] = None


@dataclass
class WatcherConfig:
    """Configuration for the filesystem watcher."""
    poll_interval: float = 1.0  # seconds
    hash_algorithm: str = "sha256"
    include_patterns: List[str] = field(default_factory=lambda: ["*"])
    exclude_patterns: List[str] = field(default_factory=list)
    recursive: bool = True
    follow_symlinks: bool = False


class FileSystemWatcher:
    """Watches filesystem for changes using polling-based detection."""
    
    def __init__(
        self,
        paths: List[Path],
        config: Optional[WatcherConfig] = None,
        on_event: Optional[Callable[[FileEvent], None]] = None
    ):
        self.paths = [Path(p) for p in paths]
        self.config = config or WatcherConfig()
        self.on_event = on_event
        
        self._hasher = FileHasher(algorithm=self.config.hash_algorithm)
        self._file_states: Dict[Path, str] = {}  # path -> hash
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._event_queue: List[FileEvent] = []
        
    def _matches_patterns(self, path: Path) -> bool:
        """Check if path matches include patterns and not exclude patterns."""
        import fnmatch
        
        name = path.name
        
        # Check exclude patterns first
        for pattern in self.config.exclude_patterns:
            if fnmatch.fnmatch(name, pattern):
                return False
        
        # Check include patterns
        for pattern in self.config.include_patterns:
            if fnmatch.fnmatch(name, pattern):
                return True
        
        return False
    
    def _scan_directory(self, directory: Path) -> Set[Path]:
        """Scan directory and return set of matching file paths."""
        files = set()
        
        try:
            if self.config.recursive:
                for root, dirs, filenames in os.walk(
                    directory, 
                    followlinks=self.config.follow_symlinks
                ):
                    for filename in filenames:
                        file_path = Path(root) / filename
                        if self._matches_patterns(file_path):
                            files.add(file_path)
            else:
                for item in directory.iterdir():
                    if item.is_file() and self._matches_patterns(item):
                        files.add(item)
        except PermissionError:
            pass  # Skip directories we can't access
        
        return files
    
    def _get_all_watched_files(self) -> Set[Path]:
        """Get all files from all watched paths."""
        all_files = set()
        
        for path in self.paths:
            if path.is_file():
                if self._matches_patterns(path):
                    all_files.add(path)
            elif path.is_dir():
                all_files.update(self._scan_directory(path))
        
        return all_files
    
    def _compute_file_hash(self, path: Path) -> Optional[str]:
        """Compute hash for a file, returning None if file can't be read."""
        try:
            return self._hasher.hash_file(path)
        except (IOError, OSError):
            return None
    
    def _emit_event(self, event: FileEvent) -> None:
        """Emit a file event."""
        with self._lock:
            self._event_queue.append(event)
        
        if self.on_event:
            try:
                self.on_event(event)
            except Exception:
                pass  # Don't let callback errors crash the watcher
    
    def _check_for_changes(self) -> None:
        """Check for filesystem changes."""
        current_files = self._get_all_watched_files()
        current_paths = set(current_files)
        known_paths = set(self._file_states.keys())
        
        # Check for new files
        new_paths = current_paths - known_paths
        for path in new_paths:
            file_hash = self._compute_file_hash(path)
            if file_hash:
                self._file_states[path] = file_hash
                self._emit_event(FileEvent(
                    event_type=FileEventType.CREATED,
                    path=path,
                    timestamp=time.time(),
                    new_hash=file_hash
                ))
        
        # Check for deleted files
        deleted_paths = known_paths - current_paths
        for path in deleted_paths:
            old_hash = self._file_states.pop(path, None)
            self._emit_event(FileEvent(
                event_type=FileEventType.DELETED,
                path=path,
                timestamp=time.time(),
                old_hash=old_hash
            ))
        
        # Check for modified files
        for path in current_paths & known_paths:
            new_hash = self._compute_file_hash(path)
            if new_hash and new_hash != self._file_states.get(path):
                old_hash = self._file_states[path]
                self._file_states[path] = new_hash
                self._emit_event(FileEvent(
                    event_type=FileEventType.MODIFIED,
                    path=path,
                    timestamp=time.time(),
                    old_hash=old_hash,
                    new_hash=new_hash
                ))
    
    def _watch_loop(self) -> None:
        """Main watch loop running in background thread."""
        while self._running:
            self._check_for_changes()
            time.sleep(self.config.poll_interval)
    
    def initialize(self) -> None:
        """Initialize watcher by scanning current file states."""
        self._file_states.clear()
        
        for path in self._get_all_watched_files():
            file_hash = self._compute_file_hash(path)
            if file_hash:
                self._file_states[path] = file_hash
    
    def start(self) -> None:
        """Start watching for file changes."""
        if self._running:
            raise HashSentinelError("Watcher is already running")
        
        self.initialize()
        self._running = True
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()
    
    def stop(self) -> None:
        """Stop watching for file changes."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5.0)
            self._thread = None
    
    def get_events(self, clear: bool = True) -> List[FileEvent]:
        """Get queued events."""
        with self._lock:
            events = list(self._event_queue)
            if clear:
                self._event_queue.clear()
        return events
    
    @property
    def is_running(self) -> bool:
        """Check if watcher is currently running."""
        return self._running
    
    @property
    def watched_file_count(self) -> int:
        """Get number of files currently being watched."""
        return len(self._file_states)
    
    def __enter__(self) -> "FileSystemWatcher":
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()
