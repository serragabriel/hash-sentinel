# Security Best Practices

This guide covers security considerations when using Hash Sentinel for file integrity monitoring.

## Cryptographic Algorithm Selection

### Recommended Algorithms

| Algorithm | Use Case | Security Level |
|-----------|----------|----------------|
| SHA-256 | General purpose, production use | High |
| SHA-512 | High-security environments | Very High |
| MD5 | Legacy compatibility only | Low (deprecated) |

**Important**: MD5 should only be used for backward compatibility with existing systems. It is cryptographically broken and should not be relied upon for security-sensitive applications.

### Algorithm Selection

```python
from hash_sentinel import HashSentinel

# Production configuration - use SHA-256 or SHA-512
sentinel = HashSentinel(
    algorithm='sha256',  # Recommended default
    # algorithm='sha512',  # For higher security requirements
)
```

## Baseline Protection

### Securing Baseline Files

Baseline snapshot files contain critical integrity data and must be protected:

1. **File Permissions**: Restrict access to baseline files
   ```bash
   chmod 600 /path/to/baselines/*.json
   chown root:root /path/to/baselines/*.json
   ```

2. **Separate Storage**: Store baselines on a different filesystem or read-only media

3. **Backup Encryption**: Always encrypt baseline backups
   ```python
   from hash_sentinel.backup import BackupManager
   
   backup = BackupManager('/secure/backup/location')
   # Consider additional encryption at rest
   ```

### Baseline Integrity Verification

Periodically verify your baseline files haven't been tampered with:

```python
from hash_sentinel import Snapshot
from hash_sentinel.hasher import FileHasher

# Hash your baseline file itself
hasher = FileHasher(algorithm='sha256')
baseline_hash = hasher.hash_file('/path/to/baseline.json')

# Store this hash securely (e.g., in a separate system)
print(f"Baseline integrity hash: {baseline_hash}")
```

## Database Security

### SQLite Security

```python
from hash_sentinel.database import SnapshotDatabase
import os

# Create database with restricted permissions
db_path = '/secure/path/sentinel.db'
db = SnapshotDatabase(db_path)

# Set restrictive permissions after creation
os.chmod(db_path, 0o600)
```

### Database Location

- Store databases outside of monitored directories
- Use encrypted filesystems when possible
- Regular backup with encryption

## Alert Security

### Webhook Security

When using webhook alerts:

```python
from hash_sentinel.alerts import AlertManager, AlertConfig

config = AlertConfig(
    webhook_url='https://your-secure-endpoint.com/alerts',
    # Use HTTPS only
    # Implement webhook signature verification on receiving end
)
```

### Alert Data Sensitivity

Be aware that alerts may contain:
- File paths (potentially sensitive)
- Hash values
- Timestamps
- System information

Ensure alert channels are appropriately secured.

## Monitoring Considerations

### What to Monitor

High-priority targets:
- System binaries (`/usr/bin`, `/usr/sbin`)
- Configuration files (`/etc`)
- Application code directories
- Startup scripts
- Cron jobs

### What to Exclude

```python
from hash_sentinel.filters import FileFilter, FilterConfig

filter_config = FilterConfig(
    exclude_patterns=[
        '*.log',      # Log files change frequently
        '*.tmp',      # Temporary files
        '*.cache',    # Cache files
        '*.pid',      # PID files
        '__pycache__/*',
    ],
    exclude_hidden=True,  # Often contain runtime state
)
```

## Operational Security

### Principle of Least Privilege

Run Hash Sentinel with minimal required permissions:

```bash
# Create dedicated service account
useradd -r -s /bin/false hashsentinel

# Grant read-only access to monitored directories
setfacl -R -m u:hashsentinel:rx /path/to/monitor
```

### Audit Logging

Enable comprehensive logging:

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    filename='/var/log/hashsentinel/audit.log'
)
```

### Log Protection

```bash
# Protect log files
chmod 640 /var/log/hashsentinel/*.log
chown hashsentinel:adm /var/log/hashsentinel/*.log

# Consider log forwarding to SIEM
```

## Incident Response

### When Changes Are Detected

1. **Don't panic**: Legitimate changes happen
2. **Verify the alert**: Check if change was authorized
3. **Investigate**: Review change details
4. **Document**: Record findings
5. **Respond**: Take appropriate action
6. **Update baseline**: If change is legitimate

### Automated Response

```python
from hash_sentinel.alerts import AlertManager, AlertConfig

def incident_handler(alert_data):
    """Custom incident response handler."""
    severity = alert_data.get('severity', 'low')
    
    if severity == 'critical':
        # Immediate notification
        send_sms_alert(alert_data)
        create_incident_ticket(alert_data)
    elif severity == 'high':
        # Email notification
        send_email_alert(alert_data)
    
    # Always log
    log_security_event(alert_data)

config = AlertConfig(
    callback=incident_handler,
    min_severity='low',  # Capture all events
)
```

## Compliance Considerations

Hash Sentinel can help meet requirements for:

- **PCI DSS**: Requirement 11.5 (file integrity monitoring)
- **HIPAA**: Technical safeguards for integrity
- **SOC 2**: Change management controls
- **NIST**: Configuration management

### Compliance Reporting

```python
from hash_sentinel.reporter import Reporter, ReportFormat

reporter = Reporter()

# Generate compliance-ready reports
reporter.generate(
    changes=delta_results,
    format=ReportFormat.JSON,
    output_path='/compliance/reports/fim_report.json',
    include_metadata=True,
)
```

## Security Checklist

- [ ] Using SHA-256 or SHA-512 (not MD5 for security)
- [ ] Baseline files have restricted permissions
- [ ] Database stored securely outside monitored paths
- [ ] Webhook alerts use HTTPS
- [ ] Running with least privilege
- [ ] Audit logging enabled
- [ ] Log files protected and backed up
- [ ] Incident response procedures documented
- [ ] Regular baseline integrity verification
- [ ] Backup encryption configured
