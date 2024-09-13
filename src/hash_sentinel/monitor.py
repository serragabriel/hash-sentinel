"""Real-time filesystem monitoring with configurable alerts."""

import threading
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, Optional, Union

from watchdog.events import FileSystemEventHandler, FileSystemEvent
from watchdog.observers import Observer

from .hasher import FileHasher


class AlertThresholdHandler(FileSystemEventHandler):
    """Event handler that tracks changes and triggers alerts based on thresholds."""

    def __init__(
        self,
        callback: Callable[[Dict], None],
        threshold: int = 1,
        window_seconds: int = 60,
        hasher: Optional[FileHasher] = None
    ):
        """
        Initialize the alert handler.

        Args:
            callback: Function to call when alert threshold is reached
            threshold: Number of changes before alerting
            window_seconds: Time window for counting changes
            hasher: FileHasher instance for computing hashes
        """
        super().__init__()
        self.callback = callback
        self.threshold = threshold
        self.window_seconds = window_seconds
        self.hasher = hasher or FileHasher('sha256')
        
        self._events: Dict[str, list] = defaultdict(list)
        self._lock = threading.Lock()

    def _clean_old_events(self, path: str) -> None:
        """Remove events outside the time window."""
        cutoff = time.time() - self.window_seconds
        self._events[path] = [
            ts for ts in self._events[path] if ts > cutoff
        ]

    def _record_event(self, event: FileSystemEvent) -> None:
        """Record an event and check threshold."""
        if event.is_directory:
            return

        path = event.src_path
        
        with self._lock:
            self._clean_old_events(path)
            self._events[path].append(time.time())
            event_count = len(self._events[path])

        if event_count >= self.threshold:
            self._trigger_alert(event, event_count)

    def _trigger_alert(self, event: FileSystemEvent, count: int) -> None:
        """Trigger an alert callback."""
        file_path = Path(event.src_path)
        
        alert_data = {
            'type': event.event_type,
            'path': event.src_path,
            'timestamp': datetime.utcnow().isoformat(),
            'event_count': count,
            'window_seconds': self.window_seconds
        }

        # Try to compute hash for modified/created files
        if event.event_type in ('modified', 'created') and file_path.exists():
            try:
                alert_data['hash'] = self.hasher.hash_file(file_path)
            except (IOError, OSError):
                alert_data['hash'] = None

        self.callback(alert_data)

    def on_modified(self, event: FileSystemEvent) -> None:
        """Handle file modification events."""
        self._record_event(event)

    def on_created(self, event: FileSystemEvent) -> None:
        """Handle file creation events."""
        self._record_event(event)

    def on_deleted(self, event: FileSystemEvent) -> None:
        """Handle file deletion events."""
        self._record_event(event)

    def on_moved(self, event: FileSystemEvent) -> None:
        """Handle file move events."""
        self._record_event(event)


class FileMonitor:
    """Real-time filesystem monitor with alert thresholds."""

    def __init__(
        self,
        path: Union[str, Path],
        callback: Callable[[Dict], None],
        threshold: int = 1,
        window_seconds: int = 60,
        algorithm: str = 'sha256',
        recursive: bool = True
    ):
        """
        Initialize the file monitor.

        Args:
            path: Directory or file to monitor
            callback: Function called when changes detected
            threshold: Number of changes in window before alerting
            window_seconds: Time window for threshold counting
            algorithm: Hash algorithm for file fingerprinting
            recursive: Whether to monitor subdirectories
        """
        self.path = Path(path)
        self.recursive = recursive
        self._observer: Optional[Observer] = None
        
        hasher = FileHasher(algorithm)
        self._handler = AlertThresholdHandler(
            callback=callback,
            threshold=threshold,
            window_seconds=window_seconds,
            hasher=hasher
        )

    def start(self) -> None:
        """
        Start monitoring in the background.
        
        The monitor runs in a separate thread and calls the callback
        when file changes exceed the threshold.
        """
        if self._observer is not None:
            raise RuntimeError("Monitor is already running")

        self._observer = Observer()
        self._observer.schedule(
            self._handler,
            str(self.path),
            recursive=self.recursive
        )
        self._observer.start()

    def stop(self) -> None:
        """Stop the monitor."""
        if self._observer is not None:
            self._observer.stop()
            self._observer.join()
            self._observer = None

    def is_running(self) -> bool:
        """Check if monitor is currently running."""
        return self._observer is not None and self._observer.is_alive()

    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()
        return False
