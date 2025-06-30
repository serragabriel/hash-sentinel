"""File pattern filtering with include/exclude rules."""

import fnmatch
import re
from pathlib import Path
from typing import List, Optional, Set, Pattern
from dataclasses import dataclass, field


@dataclass
class FilterRule:
    """A single filter rule with pattern and action."""
    pattern: str
    exclude: bool = True
    is_regex: bool = False
    case_sensitive: bool = True
    _compiled_regex: Optional[Pattern] = field(default=None, repr=False, compare=False)
    
    def __post_init__(self):
        """Compile regex pattern if needed."""
        if self.is_regex:
            flags = 0 if self.case_sensitive else re.IGNORECASE
            self._compiled_regex = re.compile(self.pattern, flags)
    
    def matches(self, path: str) -> bool:
        """Check if the path matches this rule."""
        if self.is_regex:
            return bool(self._compiled_regex.search(path))
        else:
            if self.case_sensitive:
                return fnmatch.fnmatch(path, self.pattern)
            else:
                return fnmatch.fnmatch(path.lower(), self.pattern.lower())


class FileFilter:
    """Filter files based on include/exclude patterns."""
    
    # Common patterns to exclude by default
    DEFAULT_EXCLUDES = [
        '*.pyc',
        '*.pyo',
        '__pycache__',
        '.git',
        '.git/*',
        '.svn',
        '.svn/*',
        '.hg',
        '.hg/*',
        '*.swp',
        '*.swo',
        '*~',
        '.DS_Store',
        'Thumbs.db',
        '*.tmp',
        '*.temp',
        '.env',
        'venv',
        'venv/*',
        'node_modules',
        'node_modules/*',
    ]
    
    def __init__(
        self,
        include_patterns: Optional[List[str]] = None,
        exclude_patterns: Optional[List[str]] = None,
        use_default_excludes: bool = True,
        case_sensitive: bool = True
    ):
        """Initialize the file filter.
        
        Args:
            include_patterns: Patterns for files to include (if None, include all)
            exclude_patterns: Patterns for files to exclude
            use_default_excludes: Whether to use default exclude patterns
            case_sensitive: Whether pattern matching is case sensitive
        """
        self.rules: List[FilterRule] = []
        self.case_sensitive = case_sensitive
        
        # Add default excludes first
        if use_default_excludes:
            for pattern in self.DEFAULT_EXCLUDES:
                self.add_exclude(pattern)
        
        # Add custom exclude patterns
        if exclude_patterns:
            for pattern in exclude_patterns:
                self.add_exclude(pattern)
        
        # Add include patterns (these take precedence when matching)
        self._include_patterns: List[FilterRule] = []
        if include_patterns:
            for pattern in include_patterns:
                rule = FilterRule(
                    pattern=pattern,
                    exclude=False,
                    case_sensitive=case_sensitive
                )
                self._include_patterns.append(rule)
    
    def add_exclude(self, pattern: str, is_regex: bool = False) -> None:
        """Add an exclude pattern."""
        rule = FilterRule(
            pattern=pattern,
            exclude=True,
            is_regex=is_regex,
            case_sensitive=self.case_sensitive
        )
        self.rules.append(rule)
    
    def add_include(self, pattern: str, is_regex: bool = False) -> None:
        """Add an include pattern."""
        rule = FilterRule(
            pattern=pattern,
            exclude=False,
            is_regex=is_regex,
            case_sensitive=self.case_sensitive
        )
        self._include_patterns.append(rule)
    
    def should_include(self, path: Path) -> bool:
        """Determine if a file should be included based on filters.
        
        Args:
            path: Path to check
            
        Returns:
            True if the file should be included, False otherwise
        """
        path_str = str(path)
        name = path.name
        
        # Check include patterns first - if we have them and none match, exclude
        if self._include_patterns:
            included = False
            for rule in self._include_patterns:
                if rule.matches(path_str) or rule.matches(name):
                    included = True
                    break
            if not included:
                return False
        
        # Check exclude patterns
        for rule in self.rules:
            if rule.exclude and (rule.matches(path_str) or rule.matches(name)):
                return False
        
        return True
    
    def filter_paths(self, paths: List[Path]) -> List[Path]:
        """Filter a list of paths based on rules.
        
        Args:
            paths: List of paths to filter
            
        Returns:
            Filtered list of paths
        """
        return [p for p in paths if self.should_include(p)]
    
    def get_excluded_patterns(self) -> List[str]:
        """Get all exclude patterns."""
        return [r.pattern for r in self.rules if r.exclude]
    
    def get_include_patterns(self) -> List[str]:
        """Get all include patterns."""
        return [r.pattern for r in self._include_patterns]


class ExtensionFilter(FileFilter):
    """Filter files based on extensions."""
    
    def __init__(
        self,
        allowed_extensions: Optional[Set[str]] = None,
        denied_extensions: Optional[Set[str]] = None,
        **kwargs
    ):
        """Initialize the extension filter.
        
        Args:
            allowed_extensions: Set of allowed extensions (e.g., {'.py', '.txt'})
            denied_extensions: Set of denied extensions
            **kwargs: Additional arguments passed to FileFilter
        """
        super().__init__(**kwargs)
        self.allowed_extensions = self._normalize_extensions(allowed_extensions)
        self.denied_extensions = self._normalize_extensions(denied_extensions)
    
    @staticmethod
    def _normalize_extensions(extensions: Optional[Set[str]]) -> Optional[Set[str]]:
        """Normalize extensions to include leading dot."""
        if extensions is None:
            return None
        normalized = set()
        for ext in extensions:
            if not ext.startswith('.'):
                ext = '.' + ext
            normalized.add(ext.lower())
        return normalized
    
    def should_include(self, path: Path) -> bool:
        """Check if file should be included based on extension."""
        # First check parent class rules
        if not super().should_include(path):
            return False
        
        ext = path.suffix.lower()
        
        # Check denied extensions
        if self.denied_extensions and ext in self.denied_extensions:
            return False
        
        # Check allowed extensions
        if self.allowed_extensions and ext not in self.allowed_extensions:
            return False
        
        return True


class SizeFilter(FileFilter):
    """Filter files based on size."""
    
    def __init__(
        self,
        min_size: Optional[int] = None,
        max_size: Optional[int] = None,
        **kwargs
    ):
        """Initialize the size filter.
        
        Args:
            min_size: Minimum file size in bytes (inclusive)
            max_size: Maximum file size in bytes (inclusive)
            **kwargs: Additional arguments passed to FileFilter
        """
        super().__init__(**kwargs)
        self.min_size = min_size
        self.max_size = max_size
    
    def should_include(self, path: Path) -> bool:
        """Check if file should be included based on size."""
        if not super().should_include(path):
            return False
        
        if not path.is_file():
            return True  # Let directories through
        
        try:
            size = path.stat().st_size
        except OSError:
            return False
        
        if self.min_size is not None and size < self.min_size:
            return False
        
        if self.max_size is not None and size > self.max_size:
            return False
        
        return True


class CompositeFilter:
    """Combine multiple filters with AND/OR logic."""
    
    def __init__(self, filters: List[FileFilter], require_all: bool = True):
        """Initialize the composite filter.
        
        Args:
            filters: List of filters to combine
            require_all: If True, all filters must pass (AND). 
                        If False, any filter can pass (OR).
        """
        self.filters = filters
        self.require_all = require_all
    
    def should_include(self, path: Path) -> bool:
        """Check if file should be included based on all filters."""
        if not self.filters:
            return True
        
        if self.require_all:
            return all(f.should_include(path) for f in self.filters)
        else:
            return any(f.should_include(path) for f in self.filters)
    
    def filter_paths(self, paths: List[Path]) -> List[Path]:
        """Filter a list of paths."""
        return [p for p in paths if self.should_include(p)]
