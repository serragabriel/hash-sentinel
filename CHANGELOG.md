# Changelog

All notable changes to Hash Sentinel will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial release of Hash Sentinel
- Multi-algorithm hash support (SHA-256, SHA-512, MD5)
- Baseline snapshot creation and management
- Delta comparison reporting with detailed change detection
- Real-time filesystem monitoring using watchdog
- Configurable alert thresholds and notification system
- Email, webhook, and Slack alert integrations
- Command-line interface for all operations
- SQLite database backend for snapshot storage
- Automatic snapshot backup and rotation
- File filtering with glob patterns and regex support
- Scheduled integrity checks with cron-like syntax
- Comprehensive validation utilities
- JSON and text report generation
- Full API documentation
- Security best practices guide
- Deployment documentation for production environments

### Security
- Secure hash computation with configurable algorithms
- Input validation for all file paths
- Safe JSON serialization with proper encoding
- Database integrity protection

## [0.1.0] - 2024-01-15

### Added
- Project initialization
- Core hashing functionality
- Basic CLI structure
- Initial test suite

---

## Version History Summary

| Version | Release Date | Highlights |
|---------|--------------|------------|
| 0.1.0   | 2024-01-15   | Initial release |

## Upgrade Guide

### Upgrading to 0.1.0

This is the initial release. No upgrade steps required.

### Future Upgrades

Future versions will include migration guides when breaking changes occur.
Always backup your snapshot database before upgrading:

```bash
hash-sentinel backup create --output backup_before_upgrade.db
```

## Deprecation Policy

- Deprecated features will be marked in the changelog
- Deprecated features will continue to work for at least 2 minor versions
- Removal of deprecated features will be announced in advance
