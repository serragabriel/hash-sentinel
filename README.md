# hash-sentinel

A Python library for detecting and alerting on file integrity changes using cryptographic hashes. Monitors files and directories for unauthorized modifications by comparing cryptographic checksums.

## Installation

```bash
pip install -e .
```

Or install dependencies directly:

```bash
pip install -r requirements.txt
```

## Quick Start

### Create a baseline snapshot

```python
from hash_sentinel import HashSentinel

sentinel = HashSentinel(algorithm='sha256')
sentinel.create_baseline('/path/to/monitor', 'baseline.json')
```

### Check for changes

```python
changes = sentinel.compare_baseline('/path/to/monitor', 'baseline.json')
for change in changes:
    print(f"{change['status']}: {change['path']}")
```

### Real-time monitoring

```python
from hash_sentinel import FileMonitor

def on_change(event):
    print(f"Alert: {event['type']} - {event['path']}")

monitor = FileMonitor('/path/to/watch', callback=on_change, threshold=3)
monitor.start()
```

## CLI Usage

```bash
# Create baseline
hash-sentinel baseline /path/to/monitor -o baseline.json -a sha256

# Compare against baseline
hash-sentinel check /path/to/monitor -b baseline.json

# Watch directory in real-time
hash-sentinel watch /path/to/monitor --threshold 5
```

## Supported Algorithms

- SHA-256 (default)
- SHA-512
- MD5 (not recommended for security purposes)

## License

MIT
