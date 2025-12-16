# Hash Sentinel API Reference

## Core Module

### HashSentinel

The main entry point for the library.

```python
from hash_sentinel import HashSentinel

sentinel = HashSentinel(
    algorithm="sha256",
    watch_paths=["/path/to/monitor"],
    config_path="config.yaml"
)
```

#### Methods

##### `create_baseline(paths: List[str]) -> Snapshot`

Creates a baseline snapshot of the specified paths.

```python
snapshot = sentinel.create_baseline(["/etc", "/var/www"])
snapshot.save("baseline.json")
```

##### `compare(baseline: Snapshot, current: Snapshot) -> DeltaReport`

Compares two snapshots and returns a delta report.

```python
delta = sentinel.compare(old_snapshot, new_snapshot)
print(delta.added_files)
print(delta.modified_files)
print(delta.deleted_files)
```

##### `start_monitoring() -> None`

Starts real-time filesystem monitoring.

```python
sentinel.start_monitoring()
```

##### `stop_monitoring() -> None`

Stops real-time filesystem monitoring.

```python
sentinel.stop_monitoring()
```

---

## Hasher Module

### FileHasher

Handles cryptographic hash computation for files.

```python
from hash_sentinel.hasher import FileHasher

hasher = FileHasher(algorithm="sha256")
```

#### Supported Algorithms

- `md5` - MD5 (128-bit)
- `sha256` - SHA-256 (256-bit) **[recommended]**
- `sha512` - SHA-512 (512-bit)

#### Methods

##### `hash_file(path: str) -> str`

Computes the hash of a single file.

```python
file_hash = hasher.hash_file("/path/to/file.txt")
# Returns: "a3f2b8c9d4e5f6a7b8c9d0e1f2a3b4c5..."
```

##### `hash_directory(path: str, recursive: bool = True) -> Dict[str, str]`

Computes hashes for all files in a directory.

```python
hashes = hasher.hash_directory("/var/www", recursive=True)
# Returns: {"/var/www/index.html": "abc123...", ...}
```

---

## Snapshot Module

### Snapshot

Represents a point-in-time snapshot of file hashes.

```python
from hash_sentinel.snapshot import Snapshot

snapshot = Snapshot.create(paths=["/etc"], algorithm="sha256")
```

#### Properties

- `files` - Dictionary of file paths to FileEntry objects
- `created_at` - Timestamp of snapshot creation
- `algorithm` - Hash algorithm used
- `metadata` - Additional metadata dictionary

#### Methods

##### `save(path: str) -> None`

Saves snapshot to a JSON file.

##### `load(path: str) -> Snapshot`

Loads snapshot from a JSON file.

```python
snapshot = Snapshot.load("baseline.json")
```

---

## Delta Module

### DeltaReport

Represents changes between two snapshots.

#### Properties

- `added_files` - List of newly added files
- `modified_files` - List of modified files
- `deleted_files` - List of deleted files
- `unchanged_files` - List of unchanged files

#### Methods

##### `to_dict() -> Dict`

Converts report to dictionary format.

##### `to_json() -> str`

Converts report to JSON string.

---

## Alerts Module

### AlertManager

Manages alert notifications.

```python
from hash_sentinel.alerts import AlertManager, AlertHandler

manager = AlertManager()
manager.add_handler(EmailAlertHandler(config))
manager.add_handler(WebhookAlertHandler(url))
```

### Built-in Handlers

- `ConsoleAlertHandler` - Prints alerts to console
- `FileAlertHandler` - Writes alerts to log file
- `EmailAlertHandler` - Sends email notifications
- `WebhookAlertHandler` - Posts to webhook URLs

---

## Watcher Module

### FileWatcher

Real-time filesystem monitoring.

```python
from hash_sentinel.watcher import FileWatcher

watcher = FileWatcher(
    paths=["/var/www"],
    callback=on_change,
    debounce_seconds=5
)
watcher.start()
```

---

## Database Module

### SnapshotDatabase

Persistent storage for snapshots.

```python
from hash_sentinel.database import SnapshotDatabase

db = SnapshotDatabase("snapshots.db")
db.save_snapshot(snapshot, name="baseline_v1")
loaded = db.load_snapshot("baseline_v1")
```

---

## Filters Module

### PathFilter

Filters files based on patterns.

```python
from hash_sentinel.filters import PathFilter, PatternType

filter = PathFilter()
filter.add_pattern("*.log", PatternType.GLOB, exclude=True)
filter.add_pattern(r"\.git/", PatternType.REGEX, exclude=True)
```

---

## Exceptions

### HashSentinelError

Base exception for all library errors.

### FileAccessError

Raised when a file cannot be accessed.

### SnapshotError

Raised for snapshot-related errors.

### ConfigurationError

Raised for configuration issues.

### ValidationError

Raised for validation failures.
