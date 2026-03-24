# Deployment Guide

This guide covers deploying Hash Sentinel in production environments.

## Installation Methods

### pip Installation

```bash
# From PyPI (when published)
pip install hash-sentinel

# From source
pip install git+https://github.com/your-org/hash-sentinel.git

# With optional dependencies
pip install hash-sentinel[all]
```

### System Package

```bash
# Create virtual environment
python3 -m venv /opt/hashsentinel/venv
source /opt/hashsentinel/venv/bin/activate
pip install hash-sentinel
```

## Systemd Service

### Service File

Create `/etc/systemd/system/hashsentinel.service`:

```ini
[Unit]
Description=Hash Sentinel File Integrity Monitor
After=network.target

[Service]
Type=simple
User=hashsentinel
Group=hashsentinel
WorkingDirectory=/opt/hashsentinel
ExecStart=/opt/hashsentinel/venv/bin/hashsentinel watch /etc /usr/bin --config /etc/hashsentinel/config.yaml
Restart=always
RestartSec=10

# Security hardening
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
ReadOnlyPaths=/etc /usr/bin
ReadWritePaths=/var/lib/hashsentinel /var/log/hashsentinel

[Install]
WantedBy=multi-user.target
```

### Service Management

```bash
# Reload systemd
systemctl daemon-reload

# Enable and start service
systemctl enable hashsentinel
systemctl start hashsentinel

# Check status
systemctl status hashsentinel

# View logs
journalctl -u hashsentinel -f
```

## Configuration

### Configuration File

Create `/etc/hashsentinel/config.yaml`:

```yaml
# Hash Sentinel Configuration

general:
  algorithm: sha256
  log_level: INFO
  log_file: /var/log/hashsentinel/sentinel.log

monitoring:
  paths:
    - /etc
    - /usr/bin
    - /usr/sbin
    - /opt/myapp
  
  exclude_patterns:
    - "*.log"
    - "*.tmp"
    - "*.cache"
    - "__pycache__/*"
  
  exclude_hidden: true
  follow_symlinks: false

alerts:
  thresholds:
    low: 1
    medium: 5
    high: 10
    critical: 25
  
  handlers:
    - type: email
      enabled: true
      recipients:
        - security@example.com
      min_severity: high
    
    - type: webhook
      enabled: true
      url: https://alerts.example.com/hashsentinel
      min_severity: medium
    
    - type: syslog
      enabled: true
      facility: local0
      min_severity: low

storage:
  database: /var/lib/hashsentinel/sentinel.db
  baselines: /var/lib/hashsentinel/baselines
  backups:
    enabled: true
    path: /var/lib/hashsentinel/backups
    retention_days: 30
    max_backups: 10

scheduler:
  full_scan_interval: 3600  # 1 hour
  quick_scan_interval: 300  # 5 minutes
```

## Directory Structure

```bash
# Create required directories
mkdir -p /etc/hashsentinel
mkdir -p /var/lib/hashsentinel/{baselines,backups}
mkdir -p /var/log/hashsentinel

# Set ownership
chown -R hashsentinel:hashsentinel /var/lib/hashsentinel
chown -R hashsentinel:hashsentinel /var/log/hashsentinel

# Set permissions
chmod 750 /var/lib/hashsentinel
chmod 750 /var/log/hashsentinel
chmod 640 /etc/hashsentinel/config.yaml
```

## Initial Setup

### Create Service Account

```bash
# Create system user
useradd -r -s /bin/false -d /var/lib/hashsentinel hashsentinel

# Add to required groups for read access
usermod -aG adm hashsentinel  # If monitoring /var/log
```

### Create Initial Baseline

```bash
# Switch to service account context
sudo -u hashsentinel /opt/hashsentinel/venv/bin/hashsentinel \
    snapshot create \
    --config /etc/hashsentinel/config.yaml \
    --output /var/lib/hashsentinel/baselines/initial.json
```

### Verify Installation

```bash
# Test configuration
hashsentinel --config /etc/hashsentinel/config.yaml validate

# Run manual scan
hashsentinel --config /etc/hashsentinel/config.yaml scan

# Check service
systemctl status hashsentinel
```

## Docker Deployment

### Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY src/ ./src/
COPY pyproject.toml .
RUN pip install --no-cache-dir .

# Create non-root user
RUN useradd -r -s /bin/false hashsentinel
USER hashsentinel

# Default command
ENTRYPOINT ["hashsentinel"]
CMD ["--help"]
```

### Docker Compose

```yaml
version: '3.8'

services:
  hashsentinel:
    build: .
    volumes:
      - ./config:/etc/hashsentinel:ro
      - ./data:/var/lib/hashsentinel
      - /etc:/monitored/etc:ro
      - /usr/bin:/monitored/usr/bin:ro
    command: watch /monitored/etc /monitored/usr/bin --config /etc/hashsentinel/config.yaml
    restart: unless-stopped
```

## Kubernetes Deployment

### DaemonSet

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: hashsentinel
  namespace: security
spec:
  selector:
    matchLabels:
      app: hashsentinel
  template:
    metadata:
      labels:
        app: hashsentinel
    spec:
      containers:
      - name: hashsentinel
        image: your-registry/hashsentinel:latest
        args:
          - watch
          - /host/etc
          - /host/usr/bin
          - --config
          - /etc/hashsentinel/config.yaml
        volumeMounts:
        - name: host-etc
          mountPath: /host/etc
          readOnly: true
        - name: host-usr-bin
          mountPath: /host/usr/bin
          readOnly: true
        - name: config
          mountPath: /etc/hashsentinel
        - name: data
          mountPath: /var/lib/hashsentinel
        securityContext:
          readOnlyRootFilesystem: true
          runAsNonRoot: true
      volumes:
      - name: host-etc
        hostPath:
          path: /etc
      - name: host-usr-bin
        hostPath:
          path: /usr/bin
      - name: config
        configMap:
          name: hashsentinel-config
      - name: data
        persistentVolumeClaim:
          claimName: hashsentinel-data
```

## Monitoring Hash Sentinel

### Health Checks

```python
# health_check.py
import sys
from hash_sentinel.database import SnapshotDatabase

def check_health():
    try:
        db = SnapshotDatabase('/var/lib/hashsentinel/sentinel.db')
        # Verify database is accessible
        snapshots = db.list_snapshots()
        print(f"OK: {len(snapshots)} snapshots in database")
        return 0
    except Exception as e:
        print(f"CRITICAL: {e}")
        return 2

if __name__ == '__main__':
    sys.exit(check_health())
```

### Prometheus Metrics

Integrate with Prometheus using a custom exporter or log parsing.

## Troubleshooting Deployment

### Common Issues

1. **Permission Denied**
   - Check file/directory permissions
   - Verify service account has read access

2. **Database Locked**
   - Ensure only one instance is running
   - Check for stale lock files

3. **High CPU Usage**
   - Reduce scan frequency
   - Add exclusion patterns for volatile directories

4. **Memory Issues**
   - Monitor large directory scans
   - Consider incremental scanning

See [Troubleshooting Guide](troubleshooting.md) for more details.
