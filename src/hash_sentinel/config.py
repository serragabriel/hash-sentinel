"""Configuration management for Hash Sentinel.

Supports loading configuration from YAML, JSON files, or environment variables.
"""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .exceptions import HashSentinelError

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


class ConfigurationError(HashSentinelError):
    """Raised when there's a configuration error."""
    pass


@dataclass
class WatchConfig:
    """Configuration for file watching."""
    paths: List[str] = field(default_factory=list)
    recursive: bool = True
    patterns: List[str] = field(default_factory=lambda: ["*"])
    ignore_patterns: List[str] = field(default_factory=list)
    debounce_seconds: float = 1.0


@dataclass
class AlertConfig:
    """Configuration for alerting."""
    enabled: bool = True
    threshold: int = 5
    cooldown_seconds: int = 60
    handlers: List[str] = field(default_factory=lambda: ["console"])
    webhook_url: Optional[str] = None
    email_recipients: List[str] = field(default_factory=list)
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None


@dataclass
class HashConfig:
    """Configuration for hashing."""
    algorithm: str = "sha256"
    verify_on_load: bool = True
    chunk_size: int = 8192


@dataclass
class StorageConfig:
    """Configuration for snapshot storage."""
    snapshot_dir: str = ".hash_sentinel"
    format: str = "json"
    compress: bool = False
    max_snapshots: int = 10


@dataclass
class Config:
    """Main configuration container."""
    watch: WatchConfig = field(default_factory=WatchConfig)
    alert: AlertConfig = field(default_factory=AlertConfig)
    hash: HashConfig = field(default_factory=HashConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    log_level: str = "INFO"
    log_file: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        """Create Config from dictionary."""
        watch_data = data.get("watch", {})
        alert_data = data.get("alert", {})
        hash_data = data.get("hash", {})
        storage_data = data.get("storage", {})
        
        return cls(
            watch=WatchConfig(**watch_data),
            alert=AlertConfig(**alert_data),
            hash=HashConfig(**hash_data),
            storage=StorageConfig(**storage_data),
            log_level=data.get("log_level", "INFO"),
            log_file=data.get("log_file"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert Config to dictionary."""
        return {
            "watch": {
                "paths": self.watch.paths,
                "recursive": self.watch.recursive,
                "patterns": self.watch.patterns,
                "ignore_patterns": self.watch.ignore_patterns,
                "debounce_seconds": self.watch.debounce_seconds,
            },
            "alert": {
                "enabled": self.alert.enabled,
                "threshold": self.alert.threshold,
                "cooldown_seconds": self.alert.cooldown_seconds,
                "handlers": self.alert.handlers,
                "webhook_url": self.alert.webhook_url,
                "email_recipients": self.alert.email_recipients,
            },
            "hash": {
                "algorithm": self.hash.algorithm,
                "verify_on_load": self.hash.verify_on_load,
                "chunk_size": self.hash.chunk_size,
            },
            "storage": {
                "snapshot_dir": self.storage.snapshot_dir,
                "format": self.storage.format,
                "compress": self.storage.compress,
                "max_snapshots": self.storage.max_snapshots,
            },
            "log_level": self.log_level,
            "log_file": self.log_file,
        }


class ConfigLoader:
    """Loads configuration from various sources."""

    DEFAULT_CONFIG_NAMES = [
        "hash_sentinel.yaml",
        "hash_sentinel.yml",
        "hash_sentinel.json",
        ".hash_sentinel.yaml",
        ".hash_sentinel.yml",
        ".hash_sentinel.json",
    ]

    ENV_PREFIX = "HASH_SENTINEL_"

    def __init__(self):
        self._config: Optional[Config] = None

    def load(self, config_path: Optional[str] = None) -> Config:
        """Load configuration from file or defaults.
        
        Args:
            config_path: Optional explicit path to config file.
            
        Returns:
            Loaded Config object.
        """
        config_data = {}

        # Try to load from file
        if config_path:
            config_data = self._load_file(Path(config_path))
        else:
            config_data = self._find_and_load_config()

        # Apply environment variable overrides
        config_data = self._apply_env_overrides(config_data)

        self._config = Config.from_dict(config_data)
        return self._config

    def _find_and_load_config(self) -> Dict[str, Any]:
        """Search for config file in current and parent directories."""
        current = Path.cwd()
        
        for directory in [current] + list(current.parents):
            for name in self.DEFAULT_CONFIG_NAMES:
                config_file = directory / name
                if config_file.exists():
                    return self._load_file(config_file)
        
        return {}

    def _load_file(self, path: Path) -> Dict[str, Any]:
        """Load configuration from a file."""
        if not path.exists():
            raise ConfigurationError(f"Config file not found: {path}")

        suffix = path.suffix.lower()
        content = path.read_text()

        if suffix in (".yaml", ".yml"):
            if not YAML_AVAILABLE:
                raise ConfigurationError(
                    "PyYAML is required to load YAML config files. "
                    "Install with: pip install pyyaml"
                )
            return yaml.safe_load(content) or {}
        elif suffix == ".json":
            return json.loads(content)
        else:
            raise ConfigurationError(f"Unsupported config format: {suffix}")

    def _apply_env_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Apply environment variable overrides to config."""
        env_mappings = {
            f"{self.ENV_PREFIX}ALGORITHM": ("hash", "algorithm"),
            f"{self.ENV_PREFIX}LOG_LEVEL": ("log_level",),
            f"{self.ENV_PREFIX}ALERT_ENABLED": ("alert", "enabled"),
            f"{self.ENV_PREFIX}ALERT_THRESHOLD": ("alert", "threshold"),
            f"{self.ENV_PREFIX}WEBHOOK_URL": ("alert", "webhook_url"),
            f"{self.ENV_PREFIX}SNAPSHOT_DIR": ("storage", "snapshot_dir"),
        }

        for env_var, path in env_mappings.items():
            value = os.environ.get(env_var)
            if value is not None:
                config = self._set_nested(config, path, self._parse_env_value(value))

        return config

    def _set_nested(self, d: Dict[str, Any], path: tuple, value: Any) -> Dict[str, Any]:
        """Set a nested dictionary value."""
        result = d.copy()
        
        if len(path) == 1:
            result[path[0]] = value
        else:
            key = path[0]
            if key not in result:
                result[key] = {}
            result[key] = self._set_nested(result[key], path[1:], value)
        
        return result

    def _parse_env_value(self, value: str) -> Any:
        """Parse environment variable value to appropriate type."""
        # Boolean
        if value.lower() in ("true", "1", "yes"):
            return True
        if value.lower() in ("false", "0", "no"):
            return False
        
        # Integer
        try:
            return int(value)
        except ValueError:
            pass
        
        # Float
        try:
            return float(value)
        except ValueError:
            pass
        
        return value

    def save(self, config: Config, path: Path) -> None:
        """Save configuration to file."""
        data = config.to_dict()
        suffix = path.suffix.lower()

        if suffix in (".yaml", ".yml"):
            if not YAML_AVAILABLE:
                raise ConfigurationError(
                    "PyYAML is required to save YAML config files."
                )
            content = yaml.dump(data, default_flow_style=False, sort_keys=False)
        elif suffix == ".json":
            content = json.dumps(data, indent=2)
        else:
            raise ConfigurationError(f"Unsupported config format: {suffix}")

        path.write_text(content)

    def generate_default_config(self, path: Path) -> None:
        """Generate a default configuration file."""
        default_config = Config()
        default_config.watch.paths = ["./"]
        self.save(default_config, path)


# Global config loader instance
_loader = ConfigLoader()


def load_config(config_path: Optional[str] = None) -> Config:
    """Load configuration from file or defaults."""
    return _loader.load(config_path)


def get_config() -> Config:
    """Get the currently loaded configuration."""
    if _loader._config is None:
        return _loader.load()
    return _loader._config
