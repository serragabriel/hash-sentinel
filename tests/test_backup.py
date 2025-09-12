"""Tests for backup and restore functionality."""

import gzip
import json
import pytest
from datetime import datetime
from pathlib import Path

from hash_sentinel.backup import BackupManager, BackupError
from hash_sentinel.snapshot import SnapshotManager
from hash_sentinel.models import Snapshot, FileRecord


@pytest.fixture
def temp_dirs(tmp_path):
    """Create temporary directories for testing."""
    snapshot_dir = tmp_path / "snapshots"
    backup_dir = tmp_path / "backups"
    snapshot_dir.mkdir()
    backup_dir.mkdir()
    return snapshot_dir, backup_dir


@pytest.fixture
def snapshot_manager(temp_dirs):
    """Create a snapshot manager instance."""
    snapshot_dir, _ = temp_dirs
    return SnapshotManager(snapshot_dir)


@pytest.fixture
def backup_manager(temp_dirs, snapshot_manager):
    """Create a backup manager instance."""
    _, backup_dir = temp_dirs
    return BackupManager(backup_dir, snapshot_manager)


@pytest.fixture
def sample_snapshot():
    """Create a sample snapshot for testing."""
    records = [
        FileRecord(
            path=Path("/test/file1.txt"),
            hash_value="abc123",
            algorithm="sha256",
            size=100,
            modified=datetime.now()
        ),
        FileRecord(
            path=Path("/test/file2.txt"),
            hash_value="def456",
            algorithm="sha256",
            size=200,
            modified=datetime.now()
        )
    ]
    return Snapshot(
        timestamp=datetime.now(),
        base_path=Path("/test"),
        records=records,
        algorithm="sha256"
    )


class TestBackupManager:
    """Tests for BackupManager class."""
    
    def test_create_backup_compressed(self, backup_manager, snapshot_manager, sample_snapshot):
        """Test creating a compressed backup."""
        snapshot_manager.save_snapshot(sample_snapshot, "test_snapshot")
        
        backup_path = backup_manager.create_backup("test_snapshot", compress=True)
        
        assert backup_path.exists()
        assert str(backup_path).endswith('.json.gz')
        
        with gzip.open(backup_path, 'rt') as f:
            data = json.load(f)
        
        assert data["snapshot_name"] == "test_snapshot"
        assert "backup_timestamp" in data
        assert "snapshot" in data
    
    def test_create_backup_uncompressed(self, backup_manager, snapshot_manager, sample_snapshot):
        """Test creating an uncompressed backup."""
        snapshot_manager.save_snapshot(sample_snapshot, "test_snapshot")
        
        backup_path = backup_manager.create_backup("test_snapshot", compress=False)
        
        assert backup_path.exists()
        assert backup_path.suffix == '.json'
        assert not str(backup_path).endswith('.gz')
    
    def test_create_backup_nonexistent_snapshot(self, backup_manager):
        """Test creating backup of nonexistent snapshot."""
        with pytest.raises(BackupError, match="Snapshot not found"):
            backup_manager.create_backup("nonexistent")
    
    def test_restore_backup(self, backup_manager, snapshot_manager, sample_snapshot):
        """Test restoring a backup."""
        snapshot_manager.save_snapshot(sample_snapshot, "original")
        backup_path = backup_manager.create_backup("original")
        
        snapshot_manager.delete_snapshot("original")
        assert snapshot_manager.load_snapshot("original") is None
        
        restored_name = backup_manager.restore_backup(backup_path)
        
        assert restored_name == "original"
        restored = snapshot_manager.load_snapshot("original")
        assert restored is not None
        assert len(restored.records) == len(sample_snapshot.records)
    
    def test_restore_backup_with_custom_name(self, backup_manager, snapshot_manager, sample_snapshot):
        """Test restoring backup with custom name."""
        snapshot_manager.save_snapshot(sample_snapshot, "original")
        backup_path = backup_manager.create_backup("original")
        
        restored_name = backup_manager.restore_backup(backup_path, restore_name="restored_copy")
        
        assert restored_name == "restored_copy"
        assert snapshot_manager.load_snapshot("restored_copy") is not None
    
    def test_restore_backup_no_overwrite(self, backup_manager, snapshot_manager, sample_snapshot):
        """Test restore fails without overwrite flag."""
        snapshot_manager.save_snapshot(sample_snapshot, "test")
        backup_path = backup_manager.create_backup("test")
        
        with pytest.raises(BackupError, match="already exists"):
            backup_manager.restore_backup(backup_path)
    
    def test_restore_backup_with_overwrite(self, backup_manager, snapshot_manager, sample_snapshot):
        """Test restore with overwrite flag."""
        snapshot_manager.save_snapshot(sample_snapshot, "test")
        backup_path = backup_manager.create_backup("test")
        
        restored_name = backup_manager.restore_backup(backup_path, overwrite=True)
        assert restored_name == "test"
    
    def test_list_backups(self, backup_manager, snapshot_manager, sample_snapshot):
        """Test listing backups."""
        snapshot_manager.save_snapshot(sample_snapshot, "snap1")
        snapshot_manager.save_snapshot(sample_snapshot, "snap2")
        
        backup_manager.create_backup("snap1")
        backup_manager.create_backup("snap1")
        backup_manager.create_backup("snap2")
        
        all_backups = backup_manager.list_backups()
        assert len(all_backups) == 3
        
        snap1_backups = backup_manager.list_backups("snap1")
        assert len(snap1_backups) == 2
    
    def test_delete_backup(self, backup_manager, snapshot_manager, sample_snapshot):
        """Test deleting a backup."""
        snapshot_manager.save_snapshot(sample_snapshot, "test")
        backup_path = backup_manager.create_backup("test")
        
        assert backup_path.exists()
        backup_manager.delete_backup(backup_path)
        assert not backup_path.exists()
    
    def test_rotate_backups(self, backup_manager, snapshot_manager, sample_snapshot):
        """Test backup rotation."""
        snapshot_manager.save_snapshot(sample_snapshot, "test")
        
        for _ in range(5):
            backup_manager.create_backup("test")
        
        assert len(backup_manager.list_backups("test")) == 5
        
        deleted = backup_manager.rotate_backups("test", keep_count=2)
        
        assert len(deleted) == 3
        assert len(backup_manager.list_backups("test")) == 2
    
    def test_export_import_all(self, backup_manager, snapshot_manager, sample_snapshot, tmp_path):
        """Test exporting and importing all snapshots."""
        snapshot_manager.save_snapshot(sample_snapshot, "snap1")
        snapshot_manager.save_snapshot(sample_snapshot, "snap2")
        
        export_path = tmp_path / "export.json"
        backup_manager.export_all(export_path)
        
        snapshot_manager.delete_snapshot("snap1")
        snapshot_manager.delete_snapshot("snap2")
        
        imported = backup_manager.import_all(Path(str(export_path) + '.gz'))
        
        assert len(imported) == 2
        assert "snap1" in imported
        assert "snap2" in imported
