"""High-level monitoring functionality combining watching and alerting."""

import logging
import time
from pathlib import Path
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum

from .watcher import FileSystemWatcher, FileEvent, FileEventType, WatcherConfig
from .alerts import AlertManager, Alert, AlertLevel
from .snapshot import SnapshotManager
from .exceptions import HashSentinelError

logger = logging.getLogger(__name__)


class MonitorState(Enum):
    """States of the file integrity monitor."""
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"


@dataclass
class AlertThresholds:
    """Configurable thresholds for alert generation."""
    max_changes_per_minute: int = 100
    max_deletions_per_minute: int = 10
    critical_paths: List[str] = field(default_factory=list)
    warn_on_new_files: bool = False


@dataclass
class MonitorConfig:
    """Configuration for the integrity monitor."""
    watcher_config: WatcherConfig = field(default_factory=WatcherConfig)
    thresholds: AlertThresholds = field(default_factory=AlertThresholds)
    snapshot_on_start: bool = True
    auto_update_baseline: bool = False


@dataclass
class MonitorStats:
    """Statistics about monitor operation."""
    events_total: int = 0
    events_created: int = 0
    events_modified: int = 0
    events_deleted: int = 0
    alerts_generated: int = 0
    start_time: Optional[float] = None
    
    def reset(self) -> None:
        """Reset all statistics."""
        self.events_total = 0
        self.events_created = 0
        self.events_modified = 0
        self.events_deleted = 0
        self.alerts_generated = 0
        self.start_time = None


class IntegrityMonitor:
    """High-level file integrity monitor combining watching and alerting."""
    
    def __init__(
        self,
        paths: List[Path],
        config: Optional[MonitorConfig] = None,
        alert_manager: Optional[AlertManager] = None,
        snapshot_manager: Optional[SnapshotManager] = None
    ):
        self.paths = [Path(p) for p in paths]
        self.config = config or MonitorConfig()
        self.alert_manager = alert_manager or AlertManager()
        self.snapshot_manager = snapshot_manager
        
        self._state = MonitorState.STOPPED
        self._stats = MonitorStats()
        self._watcher: Optional[FileSystemWatcher] = None
        self._event_handlers: List[Callable[[FileEvent], None]] = []
        self._recent_events: List[FileEvent] = []
        self._rate_window_start: float = 0
        self._rate_event_count: int = 0
        
    def _on_file_event(self, event: FileEvent) -> None:
        """Handle incoming file events."""
        if self._state != MonitorState.RUNNING:
            return
        
        # Update statistics
        self._stats.events_total += 1
        if event.event_type == FileEventType.CREATED:
            self._stats.events_created += 1
        elif event.event_type == FileEventType.MODIFIED:
            self._stats.events_modified += 1
        elif event.event_type == FileEventType.DELETED:
            self._stats.events_deleted += 1
        
        # Track recent events for rate limiting
        self._recent_events.append(event)
        self._check_rate_limits()
        
        # Generate alerts based on event
        self._generate_alerts(event)
        
        # Call custom event handlers
        for handler in self._event_handlers:
            try:
                handler(event)
            except Exception as e:
                logger.error(f"Event handler error: {e}")
        
        logger.debug(f"File event: {event.event_type.value} - {event.path}")
    
    def _check_rate_limits(self) -> None:
        """Check if event rate exceeds thresholds."""
        now = time.time()
        window_duration = 60.0  # 1 minute window
        
        # Reset window if needed
        if now - self._rate_window_start > window_duration:
            self._rate_window_start = now
            self._rate_event_count = 0
            self._recent_events = [
                e for e in self._recent_events 
                if now - e.timestamp < window_duration
            ]
        
        self._rate_event_count += 1
        
        # Check total change rate
        if self._rate_event_count > self.config.thresholds.max_changes_per_minute:
            self._create_alert(
                AlertLevel.CRITICAL,
                "High change rate detected",
                f"More than {self.config.thresholds.max_changes_per_minute} "
                f"changes per minute detected"
            )
        
        # Check deletion rate
        recent_deletions = sum(
            1 for e in self._recent_events 
            if e.event_type == FileEventType.DELETED
            and time.time() - e.timestamp < window_duration
        )
        if recent_deletions > self.config.thresholds.max_deletions_per_minute:
            self._create_alert(
                AlertLevel.CRITICAL,
                "High deletion rate detected",
                f"More than {self.config.thresholds.max_deletions_per_minute} "
                f"deletions per minute detected"
            )
    
    def _generate_alerts(self, event: FileEvent) -> None:
        """Generate alerts based on file event."""
        path_str = str(event.path)
        
        # Check if path is critical
        is_critical = any(
            pattern in path_str 
            for pattern in self.config.thresholds.critical_paths
        )
        
        if event.event_type == FileEventType.MODIFIED:
            level = AlertLevel.CRITICAL if is_critical else AlertLevel.WARNING
            self._create_alert(
                level,
                f"File modified: {event.path.name}",
                f"File {event.path} was modified. "
                f"Hash changed from {event.old_hash[:16]}... to {event.new_hash[:16]}..."
            )
        
        elif event.event_type == FileEventType.DELETED:
            level = AlertLevel.CRITICAL if is_critical else AlertLevel.WARNING
            self._create_alert(
                level,
                f"File deleted: {event.path.name}",
                f"File {event.path} was deleted."
            )
        
        elif event.event_type == FileEventType.CREATED:
            if self.config.thresholds.warn_on_new_files:
                self._create_alert(
                    AlertLevel.INFO,
                    f"New file detected: {event.path.name}",
                    f"New file created at {event.path}"
                )
    
    def _create_alert(self, level: AlertLevel, title: str, message: str) -> None:
        """Create and send an alert."""
        self._stats.alerts_generated += 1
        self.alert_manager.send_alert(
            Alert(level=level, title=title, message=message)
        )
    
    def add_event_handler(self, handler: Callable[[FileEvent], None]) -> None:
        """Add a custom event handler."""
        self._event_handlers.append(handler)
    
    def remove_event_handler(self, handler: Callable[[FileEvent], None]) -> None:
        """Remove a custom event handler."""
        if handler in self._event_handlers:
            self._event_handlers.remove(handler)
    
    def start(self) -> None:
        """Start monitoring."""
        if self._state == MonitorState.RUNNING:
            raise HashSentinelError("Monitor is already running")
        
        # Create baseline snapshot if configured
        if self.config.snapshot_on_start and self.snapshot_manager:
            self.snapshot_manager.create_snapshot(self.paths)
        
        # Initialize and start watcher
        self._watcher = FileSystemWatcher(
            paths=self.paths,
            config=self.config.watcher_config,
            on_event=self._on_file_event
        )
        self._watcher.start()
        
        self._state = MonitorState.RUNNING
        self._stats.start_time = time.time()
        self._rate_window_start = time.time()
        
        logger.info(f"Started monitoring {len(self.paths)} path(s)")
    
    def stop(self) -> None:
        """Stop monitoring."""
        if self._watcher:
            self._watcher.stop()
            self._watcher = None
        
        self._state = MonitorState.STOPPED
        logger.info("Monitoring stopped")
    
    def pause(self) -> None:
        """Pause monitoring (watcher continues but events ignored)."""
        if self._state == MonitorState.RUNNING:
            self._state = MonitorState.PAUSED
            logger.info("Monitoring paused")
    
    def resume(self) -> None:
        """Resume monitoring from paused state."""
        if self._state == MonitorState.PAUSED:
            self._state = MonitorState.RUNNING
            logger.info("Monitoring resumed")
    
    @property
    def state(self) -> MonitorState:
        """Get current monitor state."""
        return self._state
    
    @property
    def stats(self) -> MonitorStats:
        """Get monitor statistics."""
        return self._stats
    
    def get_watched_file_count(self) -> int:
        """Get number of files being watched."""
        if self._watcher:
            return self._watcher.watched_file_count
        return 0
    
    def __enter__(self) -> "IntegrityMonitor":
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()
