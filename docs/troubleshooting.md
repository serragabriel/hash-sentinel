# Troubleshooting Guide

This guide helps you diagnose and resolve common issues with Hash Sentinel.

## Common Issues

### Permission Denied Errors

**Symptom:**
```
PermissionError: [Errno 13] Permission denied: '/etc/shadow'
```

**Solution:**

1. Run with elevated privileges:
   ```bash
   sudo hash-sentinel scan /etc
   ```

2. Or exclude files you don't have access to:
   ```yaml
   filters:
     exclude_patterns:
       - "/etc/shadow"
       - "/etc/gshadow"
   ```

3. Use the `--skip-errors` flag:
   ```bash
   hash-sentinel scan /etc --skip-errors
   ```

### High Memory Usage

**Symptom:** Memory usage grows excessively during large scans.

**Solutions:**

1. Reduce buffer size:
   ```yaml
   hashing:
     buffer_size: 32768  # Reduce from default 65536
   ```

2. Use database storage instead of in-memory:
   ```yaml
   database:
     type: sqlite
     path: /tmp/hash_sentinel.db
   ```

3. Exclude large files:
   ```yaml
   filters:
     max_size: 52428800  # 50MB limit
   ```

### Slow Scanning Performance

**Symptom:** Scans take too long to complete.

**Solutions:**

1. Use a faster algorithm:
   ```yaml
   hashing:
     algorithm: md5  # Fastest, but less secure
   ```

2. Increase buffer size:
   ```yaml
   hashing:
     buffer_size: 131072  # 128KB
   ```

3. Exclude unnecessary files:
   ```yaml
   filters:
     exclude_patterns:
       - "*.log"
       - "*.tmp"
       - "node_modules/*"
       - ".git/*"
   ```

4. Disable recursive scanning for large directories:
   ```yaml
   monitoring:
     recursive: false
   ```

### Database Locked Errors

**Symptom:**
```
sqlite3.OperationalError: database is locked
```

**Solutions:**

1. Increase database timeout:
   ```yaml
   database:
     timeout: 60  # Increase from default 30
   ```

2. Ensure only one instance is running:
   ```bash
   pkill -f hash-sentinel
   hash-sentinel scan /path
   ```

3. Use a different database file for each process.

### Missing File Alerts

**Symptom:** Changes to files are not detected.

**Causes and Solutions:**

1. **File is excluded by filters:**
   Check your filter patterns:
   ```bash
   hash-sentinel config show --section filters
   ```

2. **Poll interval too long:**
   ```yaml
   monitoring:
     poll_interval: 1  # More frequent checks
   ```

3. **File modified and reverted between polls:**
   Reduce poll interval or use filesystem events.

### Snapshot Comparison Fails

**Symptom:**
```
SnapshotError: Cannot compare snapshots with different algorithms
```

**Solution:**
Ensure both snapshots use the same algorithm:
```bash
hash-sentinel snapshot create --algorithm sha256 snapshot1.json
hash-sentinel snapshot create --algorithm sha256 snapshot2.json
hash-sentinel compare snapshot1.json snapshot2.json
```

## Diagnostic Commands

### Check Configuration

```bash
# Validate configuration file
hash-sentinel config validate

# Show current configuration
hash-sentinel config show

# Test specific path access
hash-sentinel test-path /etc/nginx
```

### Enable Debug Logging

```bash
# Via environment variable
export HASH_SENTINEL_LOG_LEVEL=DEBUG
hash-sentinel scan /path

# Via command line
hash-sentinel --debug scan /path
```

### Check Database Health

```bash
# Verify database integrity
hash-sentinel db verify

# Show database statistics
hash-sentinel db stats

# Repair corrupted database
hash-sentinel db repair
```

## Error Reference

### HashingError

**Code:** `HSE001`

**Message:** "Failed to compute hash for file"

**Causes:**
- File is being modified during hashing
- File is a special device file
- Insufficient permissions

**Solution:**
```python
from hash_sentinel import HashSentinel
from hash_sentinel.exceptions import HashingError

sentinel = HashSentinel()
try:
    result = sentinel.hash_file('/path/to/file')
except HashingError as e:
    print(f"Hashing failed: {e}")
    # Handle or skip
```

### SnapshotError

**Code:** `HSE002`

**Message:** "Snapshot operation failed"

**Common causes:**
- Invalid snapshot format
- Corrupted snapshot file
- Version mismatch

**Solution:**
```bash
# Validate snapshot file
hash-sentinel snapshot validate snapshot.json

# Export to new format
hash-sentinel snapshot convert old.json new.json
```

### MonitoringError

**Code:** `HSE003`

**Message:** "Filesystem monitoring failed"

**Common causes:**
- Too many watches (inotify limit)
- Path does not exist
- Filesystem not supported

**Solution:**
```bash
# Increase inotify watches (Linux)
echo 65536 | sudo tee /proc/sys/fs/inotify/max_user_watches

# Make permanent
echo 'fs.inotify.max_user_watches=65536' | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

### ConfigurationError

**Code:** `HSE004`

**Message:** "Invalid configuration"

**Solution:**
```bash
# Validate and show errors
hash-sentinel config validate --verbose

# Reset to defaults
hash-sentinel config reset
```

## Getting Help

### Collect Diagnostic Information

```bash
hash-sentinel diagnostics > diagnostics.txt
```

This collects:
- System information
- Configuration (sanitized)
- Recent logs
- Database statistics

### Reporting Bugs

When reporting issues, include:

1. Hash Sentinel version: `hash-sentinel --version`
2. Python version: `python --version`
3. Operating system and version
4. Diagnostic output
5. Steps to reproduce

### Community Support

- GitHub Issues: https://github.com/example/hash-sentinel/issues
- Documentation: https://hash-sentinel.readthedocs.io
- Stack Overflow: Tag `hash-sentinel`
