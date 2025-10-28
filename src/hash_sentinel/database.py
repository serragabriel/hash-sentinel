"""SQLite database for persisting file integrity data."""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from contextlib import contextmanager

from .models import FileHash, Snapshot
from .exceptions import HashSentinelError


class DatabaseError(HashSentinelError):
    """Database operation error."""
    pass


class IntegrityDatabase:
    """SQLite database for storing file integrity information."""
    
    SCHEMA_VERSION = 1
    
    def __init__(self, db_path: str = "hash_sentinel.db"):
        self.db_path = Path(db_path)
        self._connection: Optional[sqlite3.Connection] = None
        self._initialize_database()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except sqlite3.Error as e:
            conn.rollback()
            raise DatabaseError(f"Database error: {e}")
        finally:
            conn.close()
    
    def _initialize_database(self) -> None:
        """Initialize database schema."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Create metadata table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            
            # Create snapshots table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    root_path TEXT NOT NULL,
                    algorithm TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    metadata TEXT,
                    UNIQUE(name)
                )
            """)
            
            # Create file_hashes table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS file_hashes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    snapshot_id INTEGER NOT NULL,
                    file_path TEXT NOT NULL,
                    hash_value TEXT NOT NULL,
                    algorithm TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    modified_time TEXT NOT NULL,
                    FOREIGN KEY (snapshot_id) REFERENCES snapshots(id) ON DELETE CASCADE,
                    UNIQUE(snapshot_id, file_path)
                )
            """)
            
            # Create alerts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_type TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    message TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    acknowledged INTEGER DEFAULT 0,
                    metadata TEXT
                )
            """)
            
            # Create indices
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_file_hashes_path 
                ON file_hashes(file_path)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_alerts_timestamp 
                ON alerts(timestamp)
            """)
            
            # Set schema version
            cursor.execute("""
                INSERT OR REPLACE INTO metadata (key, value) 
                VALUES ('schema_version', ?)
            """, (str(self.SCHEMA_VERSION),))
    
    def save_snapshot(self, snapshot: Snapshot, name: str) -> int:
        """Save a snapshot to the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Insert snapshot record
            cursor.execute("""
                INSERT OR REPLACE INTO snapshots 
                (name, root_path, algorithm, created_at, metadata)
                VALUES (?, ?, ?, ?, ?)
            """, (
                name,
                snapshot.root_path,
                snapshot.algorithm,
                snapshot.created_at.isoformat(),
                json.dumps(snapshot.metadata) if snapshot.metadata else None
            ))
            
            snapshot_id = cursor.lastrowid
            
            # Delete old file hashes for this snapshot
            cursor.execute("""
                DELETE FROM file_hashes WHERE snapshot_id = ?
            """, (snapshot_id,))
            
            # Insert file hashes
            for file_hash in snapshot.files:
                cursor.execute("""
                    INSERT INTO file_hashes 
                    (snapshot_id, file_path, hash_value, algorithm, file_size, modified_time)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    snapshot_id,
                    file_hash.path,
                    file_hash.hash_value,
                    file_hash.algorithm,
                    file_hash.size,
                    file_hash.modified_time.isoformat()
                ))
            
            return snapshot_id
    
    def load_snapshot(self, name: str) -> Optional[Snapshot]:
        """Load a snapshot from the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, root_path, algorithm, created_at, metadata
                FROM snapshots WHERE name = ?
            """, (name,))
            
            row = cursor.fetchone()
            if not row:
                return None
            
            snapshot_id = row['id']
            
            # Load file hashes
            cursor.execute("""
                SELECT file_path, hash_value, algorithm, file_size, modified_time
                FROM file_hashes WHERE snapshot_id = ?
            """, (snapshot_id,))
            
            files = []
            for hash_row in cursor.fetchall():
                files.append(FileHash(
                    path=hash_row['file_path'],
                    hash_value=hash_row['hash_value'],
                    algorithm=hash_row['algorithm'],
                    size=hash_row['file_size'],
                    modified_time=datetime.fromisoformat(hash_row['modified_time'])
                ))
            
            metadata = json.loads(row['metadata']) if row['metadata'] else {}
            
            return Snapshot(
                root_path=row['root_path'],
                algorithm=row['algorithm'],
                files=files,
                created_at=datetime.fromisoformat(row['created_at']),
                metadata=metadata
            )
    
    def list_snapshots(self) -> List[Dict[str, Any]]:
        """List all snapshots in the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT s.name, s.root_path, s.algorithm, s.created_at,
                       COUNT(f.id) as file_count
                FROM snapshots s
                LEFT JOIN file_hashes f ON s.id = f.snapshot_id
                GROUP BY s.id
                ORDER BY s.created_at DESC
            """)
            
            return [
                {
                    'name': row['name'],
                    'root_path': row['root_path'],
                    'algorithm': row['algorithm'],
                    'created_at': row['created_at'],
                    'file_count': row['file_count']
                }
                for row in cursor.fetchall()
            ]
    
    def delete_snapshot(self, name: str) -> bool:
        """Delete a snapshot from the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM snapshots WHERE name = ?", (name,))
            return cursor.rowcount > 0
    
    def log_alert(
        self,
        alert_type: str,
        file_path: str,
        message: str,
        severity: str = "warning",
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """Log an alert to the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO alerts 
                (alert_type, file_path, message, severity, timestamp, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                alert_type,
                file_path,
                message,
                severity,
                datetime.now().isoformat(),
                json.dumps(metadata) if metadata else None
            ))
            
            return cursor.lastrowid
    
    def get_alerts(
        self,
        limit: int = 100,
        unacknowledged_only: bool = False
    ) -> List[Dict[str, Any]]:
        """Get recent alerts from the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            query = "SELECT * FROM alerts"
            params = []
            
            if unacknowledged_only:
                query += " WHERE acknowledged = 0"
            
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            
            alerts = []
            for row in cursor.fetchall():
                alert = dict(row)
                if alert['metadata']:
                    alert['metadata'] = json.loads(alert['metadata'])
                alerts.append(alert)
            
            return alerts
    
    def acknowledge_alert(self, alert_id: int) -> bool:
        """Acknowledge an alert."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE alerts SET acknowledged = 1 WHERE id = ?
            """, (alert_id,))
            
            return cursor.rowcount > 0
    
    def clear_old_alerts(self, days: int = 30) -> int:
        """Clear alerts older than specified days."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cutoff = datetime.now().isoformat()
            
            cursor.execute("""
                DELETE FROM alerts 
                WHERE datetime(timestamp) < datetime(?, '-' || ? || ' days')
            """, (cutoff, days))
            
            return cursor.rowcount
    
    def get_file_history(self, file_path: str) -> List[Dict[str, Any]]:
        """Get hash history for a specific file across snapshots."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT s.name as snapshot_name, s.created_at,
                       f.hash_value, f.algorithm, f.file_size, f.modified_time
                FROM file_hashes f
                JOIN snapshots s ON f.snapshot_id = s.id
                WHERE f.file_path = ?
                ORDER BY s.created_at DESC
            """, (file_path,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def vacuum(self) -> None:
        """Optimize database by running VACUUM."""
        with self._get_connection() as conn:
            conn.execute("VACUUM")
