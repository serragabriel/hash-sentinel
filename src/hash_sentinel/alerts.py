"""Alert system with configurable thresholds and notification handlers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Callable, Dict, List, Optional, Set
import logging
import json

from .models import FileChange, ChangeType

logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Alert severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Alert:
    """Represents an alert triggered by file changes."""
    id: str
    severity: AlertSeverity
    message: str
    changes: List[FileChange]
    timestamp: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    metadata: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Convert alert to dictionary."""
        return {
            "id": self.id,
            "severity": self.severity.value,
            "message": self.message,
            "changes": [c.to_dict() for c in self.changes],
            "timestamp": self.timestamp.isoformat(),
            "acknowledged": self.acknowledged,
            "metadata": self.metadata
        }

    def __str__(self) -> str:
        return f"[{self.severity.value.upper()}] {self.message} ({len(self.changes)} changes)"


@dataclass
class AlertThreshold:
    """Configurable alert threshold settings."""
    # Number of changes to trigger alert
    change_count: int = 10
    # Time window for counting changes (in seconds)
    time_window: int = 60
    # Specific change types to monitor
    change_types: Optional[Set[ChangeType]] = None
    # File patterns to watch (glob patterns)
    file_patterns: Optional[List[str]] = None
    # Severity level for this threshold
    severity: AlertSeverity = AlertSeverity.MEDIUM
    # Custom message template
    message_template: str = "Threshold exceeded: {count} changes in {window}s"

    def matches_change(self, change: FileChange) -> bool:
        """Check if a change matches this threshold's criteria."""
        if self.change_types and change.change_type not in self.change_types:
            return False
        
        if self.file_patterns:
            import fnmatch
            path_str = str(change.path)
            if not any(fnmatch.fnmatch(path_str, p) for p in self.file_patterns):
                return False
        
        return True


class AlertHandler(ABC):
    """Abstract base class for alert handlers."""

    @abstractmethod
    def handle(self, alert: Alert) -> bool:
        """Handle an alert. Returns True if handled successfully."""
        pass

    @abstractmethod
    def name(self) -> str:
        """Return handler name."""
        pass


class LoggingAlertHandler(AlertHandler):
    """Handler that logs alerts to the logging system."""

    def __init__(self, logger_name: str = "hash_sentinel.alerts"):
        self._logger = logging.getLogger(logger_name)

    def handle(self, alert: Alert) -> bool:
        log_level = {
            AlertSeverity.LOW: logging.INFO,
            AlertSeverity.MEDIUM: logging.WARNING,
            AlertSeverity.HIGH: logging.ERROR,
            AlertSeverity.CRITICAL: logging.CRITICAL
        }.get(alert.severity, logging.WARNING)

        self._logger.log(log_level, str(alert))
        for change in alert.changes:
            self._logger.log(log_level, f"  - {change}")
        
        return True

    def name(self) -> str:
        return "logging"


class CallbackAlertHandler(AlertHandler):
    """Handler that calls a user-defined callback function."""

    def __init__(self, callback: Callable[[Alert], None], handler_name: str = "callback"):
        self._callback = callback
        self._name = handler_name

    def handle(self, alert: Alert) -> bool:
        try:
            self._callback(alert)
            return True
        except Exception as e:
            logger.error(f"Callback handler error: {e}")
            return False

    def name(self) -> str:
        return self._name


class FileAlertHandler(AlertHandler):
    """Handler that writes alerts to a file."""

    def __init__(self, filepath: str, append: bool = True):
        self._filepath = filepath
        self._append = append

    def handle(self, alert: Alert) -> bool:
        try:
            mode = "a" if self._append else "w"
            with open(self._filepath, mode) as f:
                f.write(json.dumps(alert.to_dict()) + "\n")
            return True
        except IOError as e:
            logger.error(f"File handler error: {e}")
            return False

    def name(self) -> str:
        return f"file:{self._filepath}"


class AlertManager:
    """Manages alert thresholds, tracking, and handler dispatch."""

    def __init__(self):
        self._thresholds: List[AlertThreshold] = []
        self._handlers: List[AlertHandler] = []
        self._change_history: List[tuple] = []  # (timestamp, change)
        self._alert_counter: int = 0
        self._alerts: List[Alert] = []

    def add_threshold(self, threshold: AlertThreshold) -> None:
        """Add an alert threshold."""
        self._thresholds.append(threshold)
        logger.debug(f"Added threshold: {threshold}")

    def remove_threshold(self, threshold: AlertThreshold) -> bool:
        """Remove an alert threshold."""
        try:
            self._thresholds.remove(threshold)
            return True
        except ValueError:
            return False

    def add_handler(self, handler: AlertHandler) -> None:
        """Add an alert handler."""
        self._handlers.append(handler)
        logger.debug(f"Added handler: {handler.name()}")

    def remove_handler(self, handler: AlertHandler) -> bool:
        """Remove an alert handler."""
        try:
            self._handlers.remove(handler)
            return True
        except ValueError:
            return False

    def process_change(self, change: FileChange) -> Optional[Alert]:
        """Process a file change and check against thresholds."""
        now = datetime.now()
        self._change_history.append((now, change))
        self._cleanup_history()

        for threshold in self._thresholds:
            alert = self._check_threshold(threshold, now)
            if alert:
                self._dispatch_alert(alert)
                return alert

        return None

    def process_changes(self, changes: List[FileChange]) -> List[Alert]:
        """Process multiple changes and return any triggered alerts."""
        alerts = []
        for change in changes:
            alert = self.process_change(change)
            if alert:
                alerts.append(alert)
        return alerts

    def _check_threshold(self, threshold: AlertThreshold, now: datetime) -> Optional[Alert]:
        """Check if a threshold has been exceeded."""
        cutoff = now - timedelta(seconds=threshold.time_window)
        
        matching_changes = [
            change for ts, change in self._change_history
            if ts >= cutoff and threshold.matches_change(change)
        ]

        if len(matching_changes) >= threshold.change_count:
            self._alert_counter += 1
            alert_id = f"alert-{self._alert_counter}"
            message = threshold.message_template.format(
                count=len(matching_changes),
                window=threshold.time_window
            )
            
            alert = Alert(
                id=alert_id,
                severity=threshold.severity,
                message=message,
                changes=matching_changes
            )
            self._alerts.append(alert)
            
            # Clear processed changes to avoid duplicate alerts
            self._change_history = [
                (ts, c) for ts, c in self._change_history
                if c not in matching_changes
            ]
            
            return alert

        return None

    def _dispatch_alert(self, alert: Alert) -> None:
        """Dispatch alert to all registered handlers."""
        for handler in self._handlers:
            try:
                success = handler.handle(alert)
                if not success:
                    logger.warning(f"Handler {handler.name()} failed to process alert {alert.id}")
            except Exception as e:
                logger.error(f"Handler {handler.name()} raised exception: {e}")

    def _cleanup_history(self, max_age_seconds: int = 3600) -> None:
        """Remove old entries from change history."""
        cutoff = datetime.now() - timedelta(seconds=max_age_seconds)
        self._change_history = [
            (ts, change) for ts, change in self._change_history
            if ts >= cutoff
        ]

    def get_alerts(self, include_acknowledged: bool = False) -> List[Alert]:
        """Get all alerts, optionally including acknowledged ones."""
        if include_acknowledged:
            return list(self._alerts)
        return [a for a in self._alerts if not a.acknowledged]

    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert by ID."""
        for alert in self._alerts:
            if alert.id == alert_id:
                alert.acknowledged = True
                return True
        return False

    def clear_alerts(self) -> int:
        """Clear all alerts. Returns count of cleared alerts."""
        count = len(self._alerts)
        self._alerts.clear()
        return count
