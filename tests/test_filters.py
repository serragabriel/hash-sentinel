"""Tests for file filtering functionality."""

import pytest
from pathlib import Path
from hash_sentinel.filters import (
    FilterRule,
    FileFilter,
    ExtensionFilter,
    SizeFilter,
    CompositeFilter
)


class TestFilterRule:
    """Tests for FilterRule class."""
    
    def test_fnmatch_pattern(self):
        """Test fnmatch pattern matching."""
        rule = FilterRule(pattern='*.py', exclude=True)
        assert rule.matches('test.py')
        assert rule.matches('/path/to/file.py')
        assert not rule.matches('test.txt')
    
    def test_regex_pattern(self):
        """Test regex pattern matching."""
        rule = FilterRule(pattern=r'test_\d+\.py', exclude=True, is_regex=True)
        assert rule.matches('test_123.py')
        assert rule.matches('/path/test_1.py')
        assert not rule.matches('test_abc.py')
    
    def test_case_insensitive(self):
        """Test case insensitive matching."""
        rule = FilterRule(pattern='*.PY', exclude=True, case_sensitive=False)
        assert rule.matches('test.py')
        assert rule.matches('TEST.PY')
        assert rule.matches('Test.Py')


class TestFileFilter:
    """Tests for FileFilter class."""
    
    def test_default_excludes(self):
        """Test default exclude patterns."""
        f = FileFilter(use_default_excludes=True)
        assert not f.should_include(Path('test.pyc'))
        assert not f.should_include(Path('__pycache__'))
        assert not f.should_include(Path('.git'))
        assert f.should_include(Path('main.py'))
    
    def test_custom_excludes(self):
        """Test custom exclude patterns."""
        f = FileFilter(
            exclude_patterns=['*.log', 'temp_*'],
            use_default_excludes=False
        )
        assert not f.should_include(Path('debug.log'))
        assert not f.should_include(Path('temp_file.txt'))
        assert f.should_include(Path('main.py'))
    
    def test_include_patterns(self):
        """Test include patterns."""
        f = FileFilter(
            include_patterns=['*.py', '*.txt'],
            use_default_excludes=False
        )
        assert f.should_include(Path('main.py'))
        assert f.should_include(Path('readme.txt'))
        assert not f.should_include(Path('image.png'))
    
    def test_include_exclude_interaction(self):
        """Test that exclude overrides include."""
        f = FileFilter(
            include_patterns=['*.py'],
            exclude_patterns=['test_*.py'],
            use_default_excludes=False
        )
        assert f.should_include(Path('main.py'))
        assert not f.should_include(Path('test_main.py'))
    
    def test_filter_paths(self):
        """Test filtering a list of paths."""
        f = FileFilter(
            include_patterns=['*.py'],
            use_default_excludes=False
        )
        paths = [
            Path('main.py'),
            Path('readme.txt'),
            Path('utils.py')
        ]
        filtered = f.filter_paths(paths)
        assert len(filtered) == 2
        assert Path('main.py') in filtered
        assert Path('utils.py') in filtered


class TestExtensionFilter:
    """Tests for ExtensionFilter class."""
    
    def test_allowed_extensions(self):
        """Test allowed extensions filter."""
        f = ExtensionFilter(
            allowed_extensions={'.py', '.txt'},
            use_default_excludes=False
        )
        assert f.should_include(Path('main.py'))
        assert f.should_include(Path('readme.txt'))
        assert not f.should_include(Path('image.png'))
    
    def test_denied_extensions(self):
        """Test denied extensions filter."""
        f = ExtensionFilter(
            denied_extensions={'.exe', '.dll'},
            use_default_excludes=False
        )
        assert f.should_include(Path('main.py'))
        assert not f.should_include(Path('program.exe'))
    
    def test_extension_normalization(self):
        """Test that extensions are normalized."""
        f = ExtensionFilter(
            allowed_extensions={'py', 'TXT'},  # Without dots, mixed case
            use_default_excludes=False
        )
        assert f.should_include(Path('main.py'))
        assert f.should_include(Path('README.TXT'))


class TestSizeFilter:
    """Tests for SizeFilter class."""
    
    def test_min_size(self, tmp_path):
        """Test minimum size filter."""
        small_file = tmp_path / 'small.txt'
        small_file.write_text('hi')
        
        large_file = tmp_path / 'large.txt'
        large_file.write_text('x' * 1000)
        
        f = SizeFilter(min_size=100, use_default_excludes=False)
        assert not f.should_include(small_file)
        assert f.should_include(large_file)
    
    def test_max_size(self, tmp_path):
        """Test maximum size filter."""
        small_file = tmp_path / 'small.txt'
        small_file.write_text('hi')
        
        large_file = tmp_path / 'large.txt'
        large_file.write_text('x' * 1000)
        
        f = SizeFilter(max_size=100, use_default_excludes=False)
        assert f.should_include(small_file)
        assert not f.should_include(large_file)


class TestCompositeFilter:
    """Tests for CompositeFilter class."""
    
    def test_and_logic(self):
        """Test AND logic for composite filter."""
        f1 = FileFilter(include_patterns=['*.py'], use_default_excludes=False)
        f2 = FileFilter(exclude_patterns=['test_*'], use_default_excludes=False)
        
        composite = CompositeFilter([f1, f2], require_all=True)
        
        assert composite.should_include(Path('main.py'))
        assert not composite.should_include(Path('test_main.py'))
        assert not composite.should_include(Path('readme.txt'))
    
    def test_or_logic(self):
        """Test OR logic for composite filter."""
        f1 = FileFilter(include_patterns=['*.py'], use_default_excludes=False)
        f2 = FileFilter(include_patterns=['*.txt'], use_default_excludes=False)
        
        composite = CompositeFilter([f1, f2], require_all=False)
        
        assert composite.should_include(Path('main.py'))
        assert composite.should_include(Path('readme.txt'))
        assert not composite.should_include(Path('image.png'))
