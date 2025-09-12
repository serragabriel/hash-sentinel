"""Backup and restore functionality for snapshots."""

import gzip
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .exceptions import HashSentinelError
from .snapshot import SnapshotManager
from .models import Snapshot


class BackupError(HashSentinelError):
    """Raised when backup or restore operations fail."""
    pass


class BackupManager:
    """Manages backup and restore operations for snapshots."""
    
    def __init__(self, backup_dir: Path, snapshot_manager: SnapshotManager):
        """
        Initialize backup manager.
        
        Args:
            backup_dir: Directory to store backups
            snapshot_manager: Snapshot manager instance
        """
        self.backup_dir = Path(backup_dir)
        self.snapshot_manager = snapshot_manager
        self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    def create_backup(
        self,
        snapshot_name: str,
        compress: bool = True,
        backup_name: Optional[str] = None
    ) -> Path:
        """
        Create a backup of a snapshot.
        
        Args:
            snapshot_name: Name of the snapshot to backup
            compress: Whether to compress the backup
            backup_name: Optional custom backup name
            
        Returns:
            Path to the backup file
        """
        snapshot = self.snapshot_manager.load_snapshot(snapshot_name)
        if snapshot is None:
            raise BackupError(f"Snapshot not found: {snapshot_name}")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if backup_name:
            filename = f"{backup_name}_{timestamp}"
        else:
            filename = f"{snapshot_name}_backup_{timestamp}"
        
        backup_data = {
            "snapshot_name": snapshot_name,
            "backup_timestamp": datetime.now().isoformat(),
            "snapshot": snapshot.to_dict()
        }
        
        if compress:
            backup_path = self.backup_dir / f"{filename}.json.gz"
            with gzip.open(backup_path, 'wt', encoding='utf-8') as f:
                json.dump(backup_data, f, indent=2)
        else:
            backup_path = self.backup_dir / f"{filename}.json"
            with open(backup_path, 'w') as f:
                json.dump(backup_data, f, indent=2)
        
        return backup_path
    
    def restore_backup(
        self,
        backup_path: Path,
        restore_name: Optional[str] = None,
        overwrite: bool = False
    ) -> str:
        """
        Restore a snapshot from backup.
        
        Args:
            backup_path: Path to the backup file
            restore_name: Optional name for restored snapshot
            overwrite: Whether to overwrite existing snapshot
            
        Returns:
            Name of the restored snapshot
        """
        backup_path = Path(backup_path)
        if not backup_path.exists():
            raise BackupError(f"Backup file not found: {backup_path}")
        
        try:
            if backup_path.suffix == '.gz' or str(backup_path).endswith('.json.gz'):
                with gzip.open(backup_path, 'rt', encoding='utf-8') as f:
                    backup_data = json.load(f)
            else:
                with open(backup_path, 'r') as f:
                    backup_data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            raise BackupError(f"Failed to read backup file: {e}")
        
        snapshot_name = restore_name or backup_data.get("snapshot_name")
        if not snapshot_name:
            raise BackupError("Cannot determine snapshot name for restore")
        
        existing = self.snapshot_manager.load_snapshot(snapshot_name)
        if existing and not overwrite:
            raise BackupError(
                f"Snapshot '{snapshot_name}' already exists. Use overwrite=True to replace."
            )
        
        snapshot = Snapshot.from_dict(backup_data["snapshot"])
        self.snapshot_manager.save_snapshot(snapshot, snapshot_name)
        
        return snapshot_name
    
    def list_backups(self, snapshot_name: Optional[str] = None) -> List[dict]:
        """
        List available backups.
        
        Args:
            snapshot_name: Optional filter by snapshot name
            
        Returns:
            List of backup info dictionaries
        """
        backups = []
        
        for path in self.backup_dir.iterdir():
            if not (path.suffix == '.json' or str(path).endswith('.json.gz')):
                continue
            
            try:
                if str(path).endswith('.json.gz'):
                    with gzip.open(path, 'rt', encoding='utf-8') as f:
                        data = json.load(f)
                else:
                    with open(path, 'r') as f:
                        data = json.load(f)
                
                backup_info = {
                    "path": path,
                    "snapshot_name": data.get("snapshot_name"),
                    "backup_timestamp": data.get("backup_timestamp"),
                    "size_bytes": path.stat().st_size,
                    "compressed": str(path).endswith('.gz')
                }
                
                if snapshot_name is None or backup_info["snapshot_name"] == snapshot_name:
                    backups.append(backup_info)
                    
            except (json.JSONDecodeError, OSError, KeyError):
                continue
        
        return sorted(backups, key=lambda x: x.get("backup_timestamp", ""), reverse=True)
    
    def delete_backup(self, backup_path: Path) -> None:
        """
        Delete a backup file.
        
        Args:
            backup_path: Path to the backup file
        """
        backup_path = Path(backup_path)
        if not backup_path.exists():
            raise BackupError(f"Backup file not found: {backup_path}")
        
        if not backup_path.is_relative_to(self.backup_dir):
            raise BackupError("Cannot delete files outside backup directory")
        
        backup_path.unlink()
    
    def rotate_backups(
        self,
        snapshot_name: str,
        keep_count: int = 5
    ) -> List[Path]:
        """
        Rotate backups, keeping only the most recent ones.
        
        Args:
            snapshot_name: Name of snapshot to rotate backups for
            keep_count: Number of backups to keep
            
        Returns:
            List of deleted backup paths
        """
        backups = self.list_backups(snapshot_name)
        deleted = []
        
        if len(backups) > keep_count:
            for backup in backups[keep_count:]:
                self.delete_backup(backup["path"])
                deleted.append(backup["path"])
        
        return deleted
    
    def export_all(
        self,
        export_path: Path,
        compress: bool = True
    ) -> Path:
        """
        Export all snapshots to a single archive.
        
        Args:
            export_path: Path for the export file
            compress: Whether to compress the export
            
        Returns:
            Path to the export file
        """
        export_data = {
            "export_timestamp": datetime.now().isoformat(),
            "snapshots": {}
        }
        
        for name in self.snapshot_manager.list_snapshots():
            snapshot = self.snapshot_manager.load_snapshot(name)
            if snapshot:
                export_data["snapshots"][name] = snapshot.to_dict()
        
        export_path = Path(export_path)
        if compress:
            if not str(export_path).endswith('.gz'):
                export_path = Path(str(export_path) + '.gz')
            with gzip.open(export_path, 'wt', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2)
        else:
            with open(export_path, 'w') as f:
                json.dump(export_data, f, indent=2)
        
        return export_path
    
    def import_all(
        self,
        import_path: Path,
        overwrite: bool = False
    ) -> List[str]:
        """
        Import all snapshots from an export archive.
        
        Args:
            import_path: Path to the export file
            overwrite: Whether to overwrite existing snapshots
            
        Returns:
            List of imported snapshot names
        """
        import_path = Path(import_path)
        
        try:
            if str(import_path).endswith('.gz'):
                with gzip.open(import_path, 'rt', encoding='utf-8') as f:
                    export_data = json.load(f)
            else:
                with open(import_path, 'r') as f:
                    export_data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            raise BackupError(f"Failed to read export file: {e}")
        
        imported = []
        for name, snapshot_data in export_data.get("snapshots", {}).items():
            existing = self.snapshot_manager.load_snapshot(name)
            if existing and not overwrite:
                continue
            
            snapshot = Snapshot.from_dict(snapshot_data)
            self.snapshot_manager.save_snapshot(snapshot, name)
            imported.append(name)
        
        return imported
