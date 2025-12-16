# Hash Sentinel Documentation

**Hash Sentinel** is a Python library for detecting and alerting on file integrity changes using cryptographic hashes.

## Overview

Hash Sentinel helps you:

- **Detect unauthorized changes** to critical system files
- **Monitor file integrity** in real-time
- **Generate reports** on filesystem modifications
- **Receive alerts** when changes occur

## Features

### Multi-Algorithm Hash Support

Choose from multiple cryptographic hash algorithms:

- **SHA-256** (recommended) - Secure and fast
- **SHA-512** - Maximum security
- **MD5** - Legacy support (not recommended for security)

### Baseline Snapshots

Create point-in-time snapshots of your filesystem and compare them later to detect changes.

### Delta Comparison

Generate detailed reports showing:

- Added files
- Modified files
- Deleted files
- Permission changes
- Timestamp changes

### Real-Time Monitoring

Watch directories for changes in real-time with configurable:

- Alert thresholds
- Debounce intervals
- Custom filters

### Flexible Alerting

Receive notifications through:

- Console output
- Log files
- Email
- Webhooks
- Custom handlers

## Documentation

- [Usage Guide](usage.md) - Getting started and examples
- [API Reference](api.md) - Detailed API documentation
- [Configuration](configuration.md) - Configuration options

## Quick Example

```python
from hash_sentinel import HashSentinel

# Create sentinel
sentinel = HashSentinel(algorithm="sha256")

# Create baseline
baseline = sentinel.create_baseline(["/etc/nginx"])

# Later, check for changes
current = sentinel.create_baseline(["/etc/nginx"])
delta = sentinel.compare(baseline, current)

if delta.has_changes:
    print("Warning: File integrity changes detected!")
    for f in delta.modified_files:
        print(f"  Modified: {f.path}")
```

## Installation

```bash
pip install hash-sentinel
```

## License

MIT License - See LICENSE file for details.
