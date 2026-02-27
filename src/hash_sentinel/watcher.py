"""Real-time filesystem monitoring with watchdog."""

import threading
import time
from pathlib import Path
from typing import Callable, Optional, Set, Dict, Any
from dataclasses import dataclass, field
from collections import deque
import logging

try:
    from watchdog.observers import Observer
    from watchdog.events import (
        FileSystemEventHandler,
        FileCreatedEvent,
        FileModifiedEvent,
        FileDeletedEvent,
        FileMovedEvent,
    )
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False
    Observer = None
    FileSystemEventHandler = object

from .hasher import FileHasher
from .filters import FileFilter
from .exceptions import WatcherError, HashSentinelError

logger = logging.getLogger(__name__)


@dataclass
class FileEvent:
    """Represents a filesystem event."""
    event_type: str  # created, modified, deleted, moved
    path: Path
    timestamp: float
    old_path: Optional[Path] = None  # For moved events
    hash_value: Optional[str] = None
    error: Optional[str] = None


@dataclass
class WatcherConfig:
    """Configuration for filesystem watcher."""
    paths: list
    recursive: bool = True
    algorithms: list = field(default_factory=lambda: ['sha256'])
    debounce_seconds: float = 1.0
    file_filter: Optional[FileFilter] = None
    on_event: Optional[Callable[[FileEvent], None]] = None
    max_retry_attempts: int = 3
    retry_delay: float = 0.5
    event_queue_size: int = 1000


class DebouncedEventHandler(FileSystemEventHandler):
    """Event handler with debouncing to avoid duplicate events."""
    
    def __init__(
        self,
        callback: Callable[[FileEvent], None],
        hasher: FileHasher,
        file_filter: Optional[FileFilter] = None,
        debounce_seconds: float = 1.0,
        max_retry_attempts: int = 3,
        retry_delay: float = 0.5,
    ):
        super().__init__()
        self.callback = callback
        self.hasher = hasher
        self.file_filter = file_filter
        self.debounce_seconds = debounce_seconds
        self.max_retry_attempts = max_retry_attempts
        self.retry_delay = retry_delay
        self._pending_events: Dict[str, tuple] = {}
        self._lock = threading.RLock()
        self._timer: Optional[threading.Timer] = None
        self._processing_lock = threading.Lock()
        self._stopped = False
    
    def _should_process(self, path: str) -> bool:
        """Check if the path should be processed."""
        if self.file_filter is None:
            return True
        return self.file_filter.should_include(Path(path))
    
    def _compute_hash_with_retry(self, path: Path) -> tuple[Optional[str], Optional[str]]:
        """Compute hash with retry logic for handling race conditions."""
        last_error = None
        
        for attempt in range(self.max_retry_attempts):
            try:
                if not path.exists():
                    return None, None
                
                if not path.is_file():
                    return None, None
                
                # Small delay to let file operations complete
                if attempt > 0:
                    time.sleep(self.retry_delay * attempt)
                
                hash_value = self.hasher.hash_file(path)
                return hash_value, None
                
            except PermissionError as e:
                last_error = f"Permission denied: {e}"
                logger.debug(f"Attempt {attempt + 1}: Permission error for {path}")
            except FileNotFoundError:
                # File was deleted between check and hash
                return None, None
            except OSError as e:
                last_error = f"OS error: {e}"
                logger.debug(f"Attempt {attempt + 1}: OS error for {path}: {e}")
            except Exception as e:
                last_error = f"Unexpected error: {e}"
                logger.warning(f"Attempt {attempt + 1}: Unexpected error hashing {path}: {e}")
        
        return None, last_error
    
    def _schedule_processing(self):
        """Schedule debounced event processing."""
        with self._lock:
            if self._stopped:
                return
            
            if self._timer is not None:
                self._timer.cancel()
            
            self._timer = threading.Timer(
                self.debounce_seconds,
                self._process_pending_events
            )
            self._timer.daemon = True
            self._timer.start()
    
    def _process_pending_events(self):
        """Process all pending events."""
        if self._stopped:
            return
        
        with self._processing_lock:
            with self._lock:
                events_to_process = dict(self._pending_events)
                self._pending_events.clear()
            
            for path, (event_type, timestamp, old_path) in events_to_process.items():
                if self._stopped:
                    break
                
                try:
                    self._emit_event(event_type, Path(path), timestamp, old_path)
                except Exception as e:
                    logger.error(f"Error processing event for {path}: {e}")
    
    def _emit_event(
        self,
        event_type: str,
        path: Path,
        timestamp: float,
        old_path: Optional[Path] = None
    ):
        """Emit a file event to the callback."""
        hash_value = None
        error = None
        
        if event_type in ('created', 'modified'):
            hash_value, error = self._compute_hash_with_retry(path)
        
        event = FileEvent(
            event_type=event_type,
            path=path,
            timestamp=timestamp,
            old_path=old_path,
            hash_value=hash_value,
            error=error,
        )
        
        try:
            self.callback(event)
        except Exception as e:
            logger.error(f"Error in event callback: {e}")
    
    def _queue_event(
        self,
        event_type: str,
        path: str,
        old_path: Optional[str] = None
    ):
        """Queue an event for debounced processing."""
        if self._stopped:
            return
        
        if not self._should_process(path):
            return
        
        timestamp = time.time()
        old_path_obj = Path(old_path) if old_path else None
        
        with self._lock:
            # For delete events, remove any pending create/modify
            if event_type == 'deleted':
                self._pending_events.pop(path, None)
            
            self._pending_events[path] = (event_type, timestamp, old_path_obj)
        
        self._schedule_processing()
    
    def on_created(self, event):
        if not event.is_directory:
            self._queue_event('created', event.src_path)
    
    def on_modified(self, event):
        if not event.is_directory:
            self._queue_event('modified', event.src_path)
    
    def on_deleted(self, event):
        if not event.is_directory:
            self._queue_event('deleted', event.src_path)
    
    def on_moved(self, event):
        if not event.is_directory:
            self._queue_event('moved', event.dest_path, event.src_path)
    
    def stop(self):
        """Stop the event handler and cancel pending timers."""
        self._stopped = True
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            self._pending_events.clear()


class FileWatcher:
    """Real-time filesystem watcher."""
    
    def __init__(self, config: WatcherConfig):
        if not WATCHDOG_AVAILABLE:
            raise WatcherError(
                "watchdog package is required for filesystem monitoring. "
                "Install with: pip install watchdog"
            )
        
        self.config = config
        self.hasher = FileHasher(algorithms=config.algorithms)
        self._observer: Optional[Observer] = None
        self._handler: Optional[DebouncedEventHandler] = None
        self._events: deque = deque(maxlen=config.event_queue_size)
        self._lock = threading.Lock()
        self._running = False
        self._start_lock = threading.Lock()
    
    def _default_callback(self, event: FileEvent):
        """Default callback that stores events."""
        with self._lock:
            self._events.append(event)
    
    def start(self):
        """Start watching the configured paths."""
        with self._start_lock:
            if self._running:
                logger.warning("Watcher is already running")
                return
            
            callback = self.config.on_event or self._default_callback
            
            self._handler = DebouncedEventHandler(
                callback=callback,
                hasher=self.hasher,
                file_filter=self.config.file_filter,
                debounce_seconds=self.config.debounce_seconds,
                max_retry_attempts=self.config.max_retry_attempts,
                retry_delay=self.config.retry_delay,
            )
            
            self._observer = Observer()
            
            for path in self.config.paths:
                path = Path(path)
                if not path.exists():
                    logger.warning(f"Watch path does not exist: {path}")
                    continue
                
                try:
                    self._observer.schedule(
                        self._handler,
                        str(path),
                        recursive=self.config.recursive
                    )
                    logger.info(f"Watching: {path}")
                except Exception as e:
                    logger.error(f"Failed to watch {path}: {e}")
            
            try:
                self._observer.start()
                self._running = True
                logger.info("File watcher started")
            except Exception as e:
                self._cleanup()
                raise WatcherError(f"Failed to start observer: {e}")
    
    def stop(self):
        """Stop watching."""
        with self._start_lock:
            if not self._running:
                return
            
            self._running = False
            self._cleanup()
            logger.info("File watcher stopped")
    
    def _cleanup(self):
        """Clean up resources."""
        if self._handler is not None:
            self._handler.stop()
            self._handler = None
        
        if self._observer is not None:
            try:
                self._observer.stop()
                self._observer.join(timeout=5.0)
            except Exception as e:
                logger.warning(f"Error stopping observer: {e}")
            finally:
                self._observer = None
    
    def get_events(self) -> list[FileEvent]:
        """Get and clear accumulated events."""
        with self._lock:
            events = list(self._events)
            self._events.clear()
            return events
    
    @property
    def is_running(self) -> bool:
        """Check if the watcher is running."""
        return self._running
    
    def __enter__(self):
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
        return False
