# Hash Sentinel Usage Guide

## Installation

```bash
pip install hash-sentinel
```

Or install from source:

```bash
git clone https://github.com/example/hash-sentinel.git
cd hash-sentinel
pip install -e .
```

## Quick Start

### Basic Usage

```python
from hash_sentinel import HashSentinel

# Create sentinel instance
sentinel = HashSentinel(algorithm="sha256")

# Create a baseline snapshot
baseline = sentinel.create_baseline(["/etc/nginx", "/var/www"])
baseline.save("baseline.json")

# Later, create a new snapshot and compare
current = sentinel.create_baseline(["/etc/nginx", "/var/www"])
delta = sentinel.compare(baseline, current)

# Check for changes
if delta.has_changes:
    print(f"Added: {len(delta.added_files)} files")
    print(f"Modified: {len(delta.modified_files)} files")
    print(f"Deleted: {len(delta.deleted_files)} files")
```

### Command Line Interface

```bash
# Create a baseline
hash-sentinel baseline create /path/to/monitor -o baseline.json

# Compare with current state
hash-sentinel compare baseline.json /path/to/monitor

# Start real-time monitoring
hash-sentinel watch /path/to/monitor --alert-email admin@example.com

# Verify file integrity
hash-sentinel verify baseline.json
```

## Configuration

### YAML Configuration File

Create a `hash_sentinel.yaml` file:

```yaml
algorithm: sha256

paths:
  - /etc
  - /var/www
  - /usr/local/bin

exclude_patterns:
  - "*.log"
  - "*.tmp"
  - ".git/*"
  - "__pycache__/*"

alerts:
  threshold: 5  # Alert after 5 changes
  handlers:
    - type: email
      recipients:
        - admin@example.com
      smtp_host: smtp.example.com
    - type: webhook
      url: https://hooks.example.com/integrity

monitoring:
  enabled: true
  interval: 60  # seconds
  debounce: 5   # seconds

database:
  path: /var/lib/hash-sentinel/snapshots.db
  retention_days: 90

backup:
  enabled: true
  path: /var/backups/hash-sentinel
  max_backups: 10
```

### Loading Configuration

```python
from hash_sentinel.config import Config

config = Config.load("hash_sentinel.yaml")
sentinel = HashSentinel(config=config)
```

## Real-Time Monitoring

### Basic Monitoring

```python
from hash_sentinel import HashSentinel
from hash_sentinel.alerts import ConsoleAlertHandler

sentinel = HashSentinel()
sentinel.add_alert_handler(ConsoleAlertHandler())

# Start monitoring (blocks)
sentinel.monitor(["/var/www"])
```

### Background Monitoring

```python
import time
from hash_sentinel import HashSentinel

sentinel = HashSentinel()

# Start monitoring in background
sentinel.start_monitoring(["/var/www"])

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    sentinel.stop_monitoring()
```

### Custom Alert Handlers

```python
from hash_sentinel.alerts import AlertHandler, AlertEvent

class SlackAlertHandler(AlertHandler):
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
    
    def handle(self, event: AlertEvent) -> None:
        import requests
        requests.post(self.webhook_url, json={
            "text": f"File integrity alert: {event.message}",
            "attachments": [{
                "color": "danger",
                "fields": [
                    {"title": "File", "value": event.file_path},
                    {"title": "Change Type", "value": event.change_type},
                ]
            }]
        })

sentinel.add_alert_handler(SlackAlertHandler("https://hooks.slack.com/..."))
```

## Filtering Files

```python
from hash_sentinel import HashSentinel
from hash_sentinel.filters import PathFilter, PatternType

# Create filter
path_filter = PathFilter()
path_filter.add_pattern("*.log", PatternType.GLOB, exclude=True)
path_filter.add_pattern("*.pyc", PatternType.GLOB, exclude=True)
path_filter.add_pattern(r"\.(git|svn)/", PatternType.REGEX, exclude=True)

# Use with sentinel
sentinel = HashSentinel(path_filter=path_filter)
```

## Database Storage

```python
from hash_sentinel.database import SnapshotDatabase

# Initialize database
db = SnapshotDatabase("/var/lib/hash-sentinel/snapshots.db")

# Save snapshots
db.save_snapshot(snapshot, name="daily_2024_01_15")

# List snapshots
for snap in db.list_snapshots():
    print(f"{snap.name}: {snap.created_at}")

# Load specific snapshot
old_snapshot = db.load_snapshot("daily_2024_01_14")

# Compare with current
delta = sentinel.compare(old_snapshot, current_snapshot)
```

## Scheduled Scans

```python
from hash_sentinel import HashSentinel
from hash_sentinel.scheduler import Scheduler

sentinel = HashSentinel()
scheduler = Scheduler(sentinel)

# Schedule daily scan at 2 AM
scheduler.add_job(
    "daily_scan",
    paths=["/etc", "/var/www"],
    cron="0 2 * * *"
)

# Schedule hourly scan
scheduler.add_job(
    "hourly_scan",
    paths=["/var/www"],
    interval_minutes=60
)

scheduler.start()
```

## Best Practices

1. **Use SHA-256 or SHA-512** for production environments
2. **Store baselines securely** - consider encryption
3. **Exclude volatile files** like logs and temp files
4. **Set up multiple alert channels** for redundancy
5. **Regular baseline updates** after legitimate changes
6. **Monitor the monitor** - ensure the sentinel itself is protected
