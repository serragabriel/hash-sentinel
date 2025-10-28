"""Tests for the database module."""

import pytest
import tempfile
import os
from datetime import datetime
from pathlib import Path

from hash_sentinel.database import IntegrityDatabase, DatabaseError
from hash_sentinel.models import FileHash, Snapshot


@pytest.fixture
def temp_db():
    """Create a temporary database."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    db = IntegrityDatabase(db_path)
    yield db
    
    os.unlink(db_path)


@pytest.fixture
def sample_snapshot():
    """Create a sample snapshot."""
    files = [
        FileHash(
            path="/test/file1.txt",
            hash_value="abc123",
            algorithm="sha256",
            size=100,
            modified_time=datetime.now()
        ),
        FileHash(
            path="/test/file2.txt",
            hash_value="def456",
            algorithm="sha256",
            size=200,
            modified_time=datetime.now()
        )
    ]
    
    return Snapshot(
        root_path="/test",
        algorithm="sha256",
        files=files,
        created_at=datetime.now(),
        metadata={"version": "1.0"}
    )


class TestIntegrityDatabase:
    """Tests for IntegrityDatabase class."""
    
    def test_database_creation(self, temp_db):
        """Test database is created properly."""
        assert temp_db.db_path.exists()
    
    def test_save_and_load_snapshot(self, temp_db, sample_snapshot):
        """Test saving and loading a snapshot."""
        snapshot_id = temp_db.save_snapshot(sample_snapshot, "test_snapshot")
        assert snapshot_id > 0
        
        loaded = temp_db.load_snapshot("test_snapshot")
        assert loaded is not None
        assert loaded.root_path == sample_snapshot.root_path
        assert loaded.algorithm == sample_snapshot.algorithm
        assert len(loaded.files) == len(sample_snapshot.files)
    
    def test_load_nonexistent_snapshot(self, temp_db):
        """Test loading a snapshot that doesn't exist."""
        loaded = temp_db.load_snapshot("nonexistent")
        assert loaded is None
    
    def test_list_snapshots(self, temp_db, sample_snapshot):
        """Test listing snapshots."""
        temp_db.save_snapshot(sample_snapshot, "snapshot1")
        temp_db.save_snapshot(sample_snapshot, "snapshot2")
        
        snapshots = temp_db.list_snapshots()
        assert len(snapshots) == 2
        
        names = [s['name'] for s in snapshots]
        assert "snapshot1" in names
        assert "snapshot2" in names
    
    def test_delete_snapshot(self, temp_db, sample_snapshot):
        """Test deleting a snapshot."""
        temp_db.save_snapshot(sample_snapshot, "to_delete")
        
        assert temp_db.delete_snapshot("to_delete")
        assert temp_db.load_snapshot("to_delete") is None
    
    def test_delete_nonexistent_snapshot(self, temp_db):
        """Test deleting a snapshot that doesn't exist."""
        assert not temp_db.delete_snapshot("nonexistent")
    
    def test_log_and_get_alerts(self, temp_db):
        """Test logging and retrieving alerts."""
        alert_id = temp_db.log_alert(
            alert_type="modification",
            file_path="/test/file.txt",
            message="File was modified",
            severity="warning",
            metadata={"old_hash": "abc", "new_hash": "def"}
        )
        
        assert alert_id > 0
        
        alerts = temp_db.get_alerts()
        assert len(alerts) == 1
        assert alerts[0]['alert_type'] == "modification"
        assert alerts[0]['file_path'] == "/test/file.txt"
    
    def test_acknowledge_alert(self, temp_db):
        """Test acknowledging an alert."""
        alert_id = temp_db.log_alert(
            alert_type="deletion",
            file_path="/test/file.txt",
            message="File was deleted",
            severity="critical"
        )
        
        assert temp_db.acknowledge_alert(alert_id)
        
        unack = temp_db.get_alerts(unacknowledged_only=True)
        assert len(unack) == 0
    
    def test_get_file_history(self, temp_db, sample_snapshot):
        """Test getting file history."""
        temp_db.save_snapshot(sample_snapshot, "history_test")
        
        history = temp_db.get_file_history("/test/file1.txt")
        assert len(history) == 1
        assert history[0]['hash_value'] == "abc123"
    
    def test_update_existing_snapshot(self, temp_db, sample_snapshot):
        """Test updating an existing snapshot."""
        temp_db.save_snapshot(sample_snapshot, "update_test")
        
        # Modify and save again
        sample_snapshot.files[0] = FileHash(
            path="/test/file1.txt",
            hash_value="new_hash",
            algorithm="sha256",
            size=150,
            modified_time=datetime.now()
        )
        
        temp_db.save_snapshot(sample_snapshot, "update_test")
        
        loaded = temp_db.load_snapshot("update_test")
        file1 = next(f for f in loaded.files if f.path == "/test/file1.txt")
        assert file1.hash_value == "new_hash"
    
    def test_vacuum(self, temp_db, sample_snapshot):
        """Test database vacuum operation."""
        temp_db.save_snapshot(sample_snapshot, "vacuum_test")
        temp_db.delete_snapshot("vacuum_test")
        
        # Should not raise
        temp_db.vacuum()
