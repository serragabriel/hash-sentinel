# Changelog

For a complete changelog, see [CHANGELOG.md](../CHANGELOG.md) in the project root.

## Quick Summary

### Current Version: 0.1.0

Hash Sentinel is currently in active development. The initial release includes:

- **Core Hashing**: Multi-algorithm support (SHA-256, SHA-512, MD5)
- **Snapshots**: Create and manage baseline snapshots
- **Delta Detection**: Compare snapshots and detect changes
- **Real-time Monitoring**: Watch directories for changes
- **Alerts**: Email, webhook, and Slack notifications
- **CLI**: Full command-line interface
- **Database**: SQLite storage for snapshots

## Roadmap

### Planned for 0.2.0

- BLAKE2 hash algorithm support
- Parallel hash computation for large directories
- Improved memory efficiency for large files
- Plugin system for custom alert handlers

### Planned for 0.3.0

- Web dashboard for monitoring
- REST API for remote management
- Distributed monitoring support
- Integration with SIEM systems

### Future Considerations

- Cloud storage integration (S3, Azure Blob, GCS)
- Machine learning anomaly detection
- Compliance reporting (PCI-DSS, HIPAA)
- Windows Event Log integration

## How to Upgrade

Always check the [CHANGELOG.md](../CHANGELOG.md) for upgrade instructions
between versions. Generally:

```bash
# Backup your data first
hash-sentinel backup create

# Upgrade via pip
pip install --upgrade hash-sentinel

# Verify the installation
hash-sentinel --version
```

## Deprecation Notices

No features are currently deprecated.
