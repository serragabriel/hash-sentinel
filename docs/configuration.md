# Configuration Guide

This guide covers all configuration options available in Hash Sentinel.

## Configuration File

Hash Sentinel uses YAML configuration files. The default location is `~/.hash_sentinel/config.yaml`.

### Basic Configuration

```yaml
# Hash Sentinel Configuration

# Hash algorithm settings
hashing:
  algorithm: sha256  # Options: md5, sha256, sha512
  buffer_size: 65536  # Read buffer size in bytes

# Monitoring settings
monitoring:
  paths:
    - /etc
    - /var/www
  recursive: true
  poll_interval: 5  # seconds

# Alert settings
alerts:
  enabled: true
  threshold: 10  # Alert after this many changes
  cooldown: 300  # Seconds between alerts
```

## Configuration Options

### Hashing Section

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `algorithm` | string | `sha256` | Hash algorithm to use |
| `buffer_size` | integer | `65536` | File read buffer size |

#### Supported Algorithms

- **MD5**: Fast but not cryptographically secure. Use for non-security scenarios.
- **SHA-256**: Recommended for most use cases. Good balance of speed and security.
- **SHA-512**: Maximum security, slightly slower than SHA-256.

### Monitoring Section

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `paths` | list | `[]` | Directories to monitor |
| `recursive` | boolean | `true` | Include subdirectories |
| `poll_interval` | integer | `5` | Seconds between checks |

### Alerts Section

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `enabled` | boolean | `true` | Enable/disable alerts |
| `threshold` | integer | `10` | Changes before alerting |
| `cooldown` | integer | `300` | Alert cooldown period |

## File Filters

Control which files are included or excluded from monitoring:

```yaml
filters:
  include_patterns:
    - "*.py"
    - "*.conf"
    - "*.yaml"
  
  exclude_patterns:
    - "*.pyc"
    - "__pycache__/*"
    - ".git/*"
    - "*.log"
  
  min_size: 0  # Minimum file size in bytes
  max_size: 104857600  # Maximum file size (100MB)
```

### Pattern Syntax

Patterns use glob-style matching:

- `*` matches any characters except `/`
- `**` matches any characters including `/`
- `?` matches any single character
- `[seq]` matches any character in seq
- `[!seq]` matches any character not in seq

## Database Configuration

```yaml
database:
  type: sqlite  # Options: sqlite, memory
  path: ~/.hash_sentinel/snapshots.db
  
  # Connection pool settings
  pool_size: 5
  timeout: 30
```

## Backup Settings

```yaml
backup:
  enabled: true
  directory: ~/.hash_sentinel/backups
  max_backups: 10
  compression: gzip  # Options: none, gzip
```

## Scheduling

Configure automatic snapshot scheduling:

```yaml
scheduler:
  enabled: true
  
  jobs:
    - name: hourly_scan
      type: interval
      interval: 3600  # seconds
      paths:
        - /etc
    
    - name: daily_full_scan
      type: cron
      cron: "0 2 * * *"  # 2 AM daily
      paths:
        - /var/www
        - /home
```

## Environment Variables

Configuration can be overridden with environment variables:

| Variable | Description |
|----------|-------------|
| `HASH_SENTINEL_CONFIG` | Path to config file |
| `HASH_SENTINEL_ALGORITHM` | Override hash algorithm |
| `HASH_SENTINEL_DB_PATH` | Override database path |
| `HASH_SENTINEL_LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) |

## Programmatic Configuration

```python
from hash_sentinel import Config, HashSentinel

# Load from file
config = Config.from_file('/path/to/config.yaml')

# Or create programmatically
config = Config(
    algorithm='sha256',
    paths=['/etc', '/var/www'],
    recursive=True,
    alert_threshold=10
)

# Use with HashSentinel
sentinel = HashSentinel(config)
```

## Configuration Validation

Validate your configuration file:

```bash
hash-sentinel config validate --config /path/to/config.yaml
```

Or programmatically:

```python
from hash_sentinel import Config
from hash_sentinel.validator import ConfigValidator

config = Config.from_file('config.yaml')
validator = ConfigValidator()

errors = validator.validate(config)
if errors:
    for error in errors:
        print(f"Error: {error}")
```

## Example Configurations

### Web Server Monitoring

```yaml
hashing:
  algorithm: sha256

monitoring:
  paths:
    - /var/www/html
    - /etc/nginx
    - /etc/apache2
  recursive: true
  poll_interval: 10

filters:
  exclude_patterns:
    - "*.log"
    - "*.tmp"
    - "cache/*"

alerts:
  enabled: true
  threshold: 5
```

### Development Environment

```yaml
hashing:
  algorithm: md5  # Speed over security for dev

monitoring:
  paths:
    - ./src
    - ./tests
  recursive: true
  poll_interval: 2

filters:
  include_patterns:
    - "*.py"
    - "*.yaml"
    - "*.json"
  exclude_patterns:
    - "__pycache__/*"
    - ".pytest_cache/*"
    - "*.pyc"

alerts:
  enabled: false
```

### High-Security Environment

```yaml
hashing:
  algorithm: sha512

monitoring:
  paths:
    - /etc
    - /usr/bin
    - /usr/sbin
  recursive: true
  poll_interval: 60

alerts:
  enabled: true
  threshold: 1  # Alert on any change
  cooldown: 0

backup:
  enabled: true
  compression: gzip
  max_backups: 100
```
