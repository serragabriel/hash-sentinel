"""Report generation for delta comparisons."""

import json
from abc import ABC, abstractmethod
from datetime import datetime
from typing import TextIO, Optional

from .delta import DeltaReport, ChangeType


class BaseReporter(ABC):
    """Abstract base class for report generators."""
    
    @abstractmethod
    def generate(self, report: DeltaReport) -> str:
        """Generate a report string from a DeltaReport."""
        pass
    
    def write(self, report: DeltaReport, output: TextIO) -> None:
        """Write report to a file-like object."""
        output.write(self.generate(report))


class TextReporter(BaseReporter):
    """Generates human-readable text reports."""
    
    def __init__(self, verbose: bool = False):
        """Initialize the text reporter.
        
        Args:
            verbose: Whether to include detailed file information
        """
        self.verbose = verbose
    
    def generate(self, report: DeltaReport) -> str:
        """Generate a text report."""
        lines = [
            "=" * 60,
            "Hash Sentinel - Delta Comparison Report",
            "=" * 60,
            "",
            f"Baseline:   {report.baseline_id}",
            f"            {report.baseline_timestamp.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Comparison: {report.comparison_id}",
            f"            {report.comparison_timestamp.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "-" * 60,
            "Summary",
            "-" * 60,
            f"  Added:    {report.summary['added']}",
            f"  Removed:  {report.summary['removed']}",
            f"  Modified: {report.summary['modified']}",
            f"  Total:    {report.summary['total_changes']}",
            "",
        ]
        
        if report.has_changes:
            if report.added_files:
                lines.extend([
                    "-" * 60,
                    "Added Files",
                    "-" * 60,
                ])
                for change in report.added_files:
                    lines.append(f"  + {change.path}")
                    if self.verbose and change.new_record:
                        lines.append(f"    Hash: {change.new_record.hash_value}")
                        lines.append(f"    Size: {change.new_record.size} bytes")
                lines.append("")
            
            if report.removed_files:
                lines.extend([
                    "-" * 60,
                    "Removed Files",
                    "-" * 60,
                ])
                for change in report.removed_files:
                    lines.append(f"  - {change.path}")
                    if self.verbose and change.old_record:
                        lines.append(f"    Hash: {change.old_record.hash_value}")
                        lines.append(f"    Size: {change.old_record.size} bytes")
                lines.append("")
            
            if report.modified_files:
                lines.extend([
                    "-" * 60,
                    "Modified Files",
                    "-" * 60,
                ])
                for change in report.modified_files:
                    lines.append(f"  * {change.path}")
                    if self.verbose:
                        if change.old_record:
                            lines.append(f"    Old Hash: {change.old_record.hash_value}")
                        if change.new_record:
                            lines.append(f"    New Hash: {change.new_record.hash_value}")
                        if change.size_changed and change.old_record and change.new_record:
                            lines.append(
                                f"    Size: {change.old_record.size} -> {change.new_record.size} bytes"
                            )
                lines.append("")
        else:
            lines.extend([
                "-" * 60,
                "No changes detected.",
                "-" * 60,
                ""
            ])
        
        lines.append("=" * 60)
        return "\n".join(lines)


class JSONReporter(BaseReporter):
    """Generates JSON reports."""
    
    def __init__(self, indent: Optional[int] = 2):
        """Initialize the JSON reporter.
        
        Args:
            indent: JSON indentation level, None for compact output
        """
        self.indent = indent
    
    def generate(self, report: DeltaReport) -> str:
        """Generate a JSON report."""
        return json.dumps(report.to_dict(), indent=self.indent)


class CSVReporter(BaseReporter):
    """Generates CSV reports."""
    
    def __init__(self, include_header: bool = True):
        """Initialize the CSV reporter.
        
        Args:
            include_header: Whether to include CSV header row
        """
        self.include_header = include_header
    
    def generate(self, report: DeltaReport) -> str:
        """Generate a CSV report."""
        lines = []
        
        if self.include_header:
            lines.append("path,change_type,old_hash,new_hash,old_size,new_size")
        
        for change in report.changes:
            old_hash = change.old_record.hash_value if change.old_record else ""
            new_hash = change.new_record.hash_value if change.new_record else ""
            old_size = str(change.old_record.size) if change.old_record else ""
            new_size = str(change.new_record.size) if change.new_record else ""
            
            # Escape path if it contains commas
            path = change.path
            if "," in path or '"' in path:
                path = '"' + path.replace('"', '""') + '"'
            
            lines.append(f"{path},{change.change_type.value},{old_hash},{new_hash},{old_size},{new_size}")
        
        return "\n".join(lines)


def create_reporter(format: str = "text", **kwargs) -> BaseReporter:
    """Factory function to create a reporter.
    
    Args:
        format: Report format ("text", "json", or "csv")
        **kwargs: Additional arguments passed to the reporter
        
    Returns:
        Configured reporter instance
        
    Raises:
        ValueError: If format is not recognized
    """
    reporters = {
        "text": TextReporter,
        "json": JSONReporter,
        "csv": CSVReporter,
    }
    
    if format not in reporters:
        raise ValueError(f"Unknown report format: {format}. Valid formats: {list(reporters.keys())}")
    
    return reporters[format](**kwargs)
