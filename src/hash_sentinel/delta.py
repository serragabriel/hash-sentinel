"""Delta comparison and reporting for file integrity changes."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Set

from .models import FileRecord
from .snapshot import Snapshot


class ChangeType(Enum):
    """Types of file changes detected."""
    ADDED = "added"
    REMOVED = "removed"
    MODIFIED = "modified"
    UNCHANGED = "unchanged"


@dataclass
class FileChange:
    """Represents a change to a single file."""
    path: str
    change_type: ChangeType
    old_record: Optional[FileRecord] = None
    new_record: Optional[FileRecord] = None
    
    @property
    def hash_changed(self) -> bool:
        """Check if the file hash changed."""
        if self.old_record and self.new_record:
            return self.old_record.hash_value != self.new_record.hash_value
        return False
    
    @property
    def size_changed(self) -> bool:
        """Check if the file size changed."""
        if self.old_record and self.new_record:
            return self.old_record.size != self.new_record.size
        return False
    
    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        result = {
            "path": self.path,
            "change_type": self.change_type.value,
        }
        if self.old_record:
            result["old"] = {
                "hash": self.old_record.hash_value,
                "size": self.old_record.size,
                "modified": self.old_record.modified_time.isoformat()
            }
        if self.new_record:
            result["new"] = {
                "hash": self.new_record.hash_value,
                "size": self.new_record.size,
                "modified": self.new_record.modified_time.isoformat()
            }
        return result


@dataclass
class DeltaReport:
    """Report of changes between two snapshots."""
    baseline_id: str
    comparison_id: str
    baseline_timestamp: datetime
    comparison_timestamp: datetime
    changes: List[FileChange] = field(default_factory=list)
    
    @property
    def added_files(self) -> List[FileChange]:
        """Get list of added files."""
        return [c for c in self.changes if c.change_type == ChangeType.ADDED]
    
    @property
    def removed_files(self) -> List[FileChange]:
        """Get list of removed files."""
        return [c for c in self.changes if c.change_type == ChangeType.REMOVED]
    
    @property
    def modified_files(self) -> List[FileChange]:
        """Get list of modified files."""
        return [c for c in self.changes if c.change_type == ChangeType.MODIFIED]
    
    @property
    def has_changes(self) -> bool:
        """Check if there are any changes."""
        return len(self.changes) > 0
    
    @property
    def summary(self) -> Dict[str, int]:
        """Get summary of changes by type."""
        return {
            "added": len(self.added_files),
            "removed": len(self.removed_files),
            "modified": len(self.modified_files),
            "total_changes": len(self.changes)
        }
    
    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        return {
            "baseline_id": self.baseline_id,
            "comparison_id": self.comparison_id,
            "baseline_timestamp": self.baseline_timestamp.isoformat(),
            "comparison_timestamp": self.comparison_timestamp.isoformat(),
            "summary": self.summary,
            "changes": [c.to_dict() for c in self.changes]
        }


class DeltaComparator:
    """Compares snapshots and generates delta reports."""
    
    def __init__(self, include_unchanged: bool = False):
        """Initialize the comparator.
        
        Args:
            include_unchanged: Whether to include unchanged files in report
        """
        self.include_unchanged = include_unchanged
    
    def compare(self, baseline: Snapshot, current: Snapshot) -> DeltaReport:
        """Compare two snapshots and generate a delta report.
        
        Args:
            baseline: The baseline snapshot to compare against
            current: The current snapshot to compare
            
        Returns:
            DeltaReport containing all detected changes
        """
        changes: List[FileChange] = []
        
        baseline_paths: Set[str] = set(baseline.files.keys())
        current_paths: Set[str] = set(current.files.keys())
        
        # Find added files
        added_paths = current_paths - baseline_paths
        for path in added_paths:
            changes.append(FileChange(
                path=path,
                change_type=ChangeType.ADDED,
                new_record=current.files[path]
            ))
        
        # Find removed files
        removed_paths = baseline_paths - current_paths
        for path in removed_paths:
            changes.append(FileChange(
                path=path,
                change_type=ChangeType.REMOVED,
                old_record=baseline.files[path]
            ))
        
        # Find modified and unchanged files
        common_paths = baseline_paths & current_paths
        for path in common_paths:
            old_record = baseline.files[path]
            new_record = current.files[path]
            
            if old_record.hash_value != new_record.hash_value:
                changes.append(FileChange(
                    path=path,
                    change_type=ChangeType.MODIFIED,
                    old_record=old_record,
                    new_record=new_record
                ))
            elif self.include_unchanged:
                changes.append(FileChange(
                    path=path,
                    change_type=ChangeType.UNCHANGED,
                    old_record=old_record,
                    new_record=new_record
                ))
        
        # Sort changes by path for consistent output
        changes.sort(key=lambda c: c.path)
        
        return DeltaReport(
            baseline_id=baseline.snapshot_id,
            comparison_id=current.snapshot_id,
            baseline_timestamp=baseline.created_at,
            comparison_timestamp=current.created_at,
            changes=changes
        )
    
    def compare_with_threshold(
        self,
        baseline: Snapshot,
        current: Snapshot,
        max_changes: int
    ) -> tuple[DeltaReport, bool]:
        """Compare snapshots and check against a change threshold.
        
        Args:
            baseline: The baseline snapshot
            current: The current snapshot
            max_changes: Maximum allowed changes before alert
            
        Returns:
            Tuple of (DeltaReport, threshold_exceeded)
        """
        report = self.compare(baseline, current)
        threshold_exceeded = len(report.changes) > max_changes
        return report, threshold_exceeded
