"""Tests for file watcher module."""

import pytest
import time
import tempfile
import threading
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import sys
sys.modules['watchdog'] = MagicMock()
sys.modules['watchdog.observers'] = MagicMock()
sys.modules['watchdog.events'] = MagicMock()

from hash_sentinel.watcher import (
    FileEvent,
    WatcherConfig,
    DebouncedEventHandler,
    FileWatcher,
    WATCHDOG_AVAILABLE,
)
from hash_sentinel.hasher import FileHasher
from hash_sentinel.filters import FileFilter


class TestFileEvent:
    """Tests for FileEvent dataclass."""
    
    def test_basic_event(self):
        event = FileEvent(
            event_type='created',
            path=Path('/test/file.txt'),
            timestamp=1234567890.0,
        )
        
        assert event.event_type == 'created'
        assert event.path == Path('/test/file.txt')
        assert event.timestamp == 1234567890.0
        assert event.old_path is None
        assert event.hash_value is None
        assert event.error is None
    
    def test_moved_event(self):
        event = FileEvent(
            event_type='moved',
            path=Path('/test/new.txt'),
            timestamp=1234567890.0,
            old_path=Path('/test/old.txt'),
        )
        
        assert event.event_type == 'moved'
        assert event.old_path == Path('/test/old.txt')
    
    def test_event_with_hash(self):
        event = FileEvent(
            event_type='modified',
            path=Path('/test/file.txt'),
            timestamp=1234567890.0,
            hash_value='abc123',
        )
        
        assert event.hash_value == 'abc123'
    
    def test_event_with_error(self):
        event = FileEvent(
            event_type='created',
            path=Path('/test/file.txt'),
            timestamp=1234567890.0,
            error='Permission denied',
        )
        
        assert event.error == 'Permission denied'


class TestWatcherConfig:
    """Tests for WatcherConfig dataclass."""
    
    def test_default_config(self):
        config = WatcherConfig(paths=['/test'])
        
        assert config.paths == ['/test']
        assert config.recursive is True
        assert config.algorithms == ['sha256']
        assert config.debounce_seconds == 1.0
        assert config.file_filter is None
        assert config.on_event is None
        assert config.max_retry_attempts == 3
        assert config.retry_delay == 0.5
    
    def test_custom_config(self):
        callback = Mock()
        file_filter = FileFilter()
        
        config = WatcherConfig(
            paths=['/test1', '/test2'],
            recursive=False,
            algorithms=['sha512'],
            debounce_seconds=2.0,
            file_filter=file_filter,
            on_event=callback,
            max_retry_attempts=5,
            retry_delay=1.0,
        )
        
        assert config.paths == ['/test1', '/test2']
        assert config.recursive is False
        assert config.algorithms == ['sha512']
        assert config.debounce_seconds == 2.0
        assert config.file_filter is file_filter
        assert config.on_event is callback
        assert config.max_retry_attempts == 5
        assert config.retry_delay == 1.0


class TestDebouncedEventHandler:
    """Tests for DebouncedEventHandler."""
    
    def test_should_process_no_filter(self):
        callback = Mock()
        hasher = Mock(spec=FileHasher)
        
        handler = DebouncedEventHandler(
            callback=callback,
            hasher=hasher,
            file_filter=None,
        )
        
        assert handler._should_process('/any/path.txt') is True
        handler.stop()
    
    def test_should_process_with_filter(self):
        callback = Mock()
        hasher = Mock(spec=FileHasher)
        file_filter = Mock(spec=FileFilter)
        file_filter.should_include.return_value = False
        
        handler = DebouncedEventHandler(
            callback=callback,
            hasher=hasher,
            file_filter=file_filter,
        )
        
        assert handler._should_process('/test/file.pyc') is False
        file_filter.should_include.assert_called()
        handler.stop()
    
    def test_compute_hash_with_retry_success(self, tmp_path):
        test_file = tmp_path / "test.txt"
        test_file.write_text("content")
        
        callback = Mock()
        hasher = Mock(spec=FileHasher)
        hasher.hash_file.return_value = "abc123"
        
        handler = DebouncedEventHandler(
            callback=callback,
            hasher=hasher,
        )
        
        hash_value, error = handler._compute_hash_with_retry(test_file)
        
        assert hash_value == "abc123"
        assert error is None
        handler.stop()
    
    def test_compute_hash_with_retry_file_not_found(self, tmp_path):
        missing_file = tmp_path / "missing.txt"
        
        callback = Mock()
        hasher = Mock(spec=FileHasher)
        
        handler = DebouncedEventHandler(
            callback=callback,
            hasher=hasher,
        )
        
        hash_value, error = handler._compute_hash_with_retry(missing_file)
        
        assert hash_value is None
        assert error is None  # Not an error, file just doesn't exist
        handler.stop()
    
    def test_compute_hash_with_retry_permission_error(self, tmp_path):
        test_file = tmp_path / "test.txt"
        test_file.write_text("content")
        
        callback = Mock()
        hasher = Mock(spec=FileHasher)
        hasher.hash_file.side_effect = PermissionError("Access denied")
        
        handler = DebouncedEventHandler(
            callback=callback,
            hasher=hasher,
            max_retry_attempts=2,
            retry_delay=0.01,
        )
        
        hash_value, error = handler._compute_hash_with_retry(test_file)
        
        assert hash_value is None
        assert "Permission denied" in error
        assert hasher.hash_file.call_count == 2
        handler.stop()
    
    def test_stop_cancels_timer(self):
        callback = Mock()
        hasher = Mock(spec=FileHasher)
        
        handler = DebouncedEventHandler(
            callback=callback,
            hasher=hasher,
            debounce_seconds=10.0,  # Long debounce
        )
        
        # Queue an event to start the timer
        handler._queue_event('created', '/test/file.txt')
        
        # Stop should cancel the timer
        handler.stop()
        
        assert handler._stopped is True
        assert handler._timer is None or not handler._timer.is_alive()


class TestFileWatcherEvents:
    """Tests for event handling in FileWatcher."""
    
    def test_get_events_returns_and_clears(self):
        config = WatcherConfig(paths=['/test'])
        
        with patch.object(FileWatcher, '__init__', lambda self, config: None):
            watcher = FileWatcher.__new__(FileWatcher)
            watcher._events = []
            watcher._lock = threading.Lock()
            watcher._running = False
            
            # Manually add events
            from collections import deque
            watcher._events = deque(maxlen=1000)
            watcher._events.append(FileEvent(
                event_type='created',
                path=Path('/test/file.txt'),
                timestamp=time.time(),
            ))
            
            events = watcher.get_events()
            
            assert len(events) == 1
            assert len(watcher._events) == 0


class TestFileWatcherIntegration:
    """Integration tests for FileWatcher."""
    
    @pytest.mark.skipif(not WATCHDOG_AVAILABLE, reason="watchdog not available")
    def test_context_manager(self, tmp_path):
        config = WatcherConfig(
            paths=[str(tmp_path)],
            debounce_seconds=0.1,
        )
        
        with FileWatcher(config) as watcher:
            assert watcher.is_running is True
        
        assert watcher.is_running is False
