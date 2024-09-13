"""Command-line interface for hash-sentinel."""

import json
import sys

import click

from .core import HashSentinel
from .monitor import FileMonitor


@click.group()
@click.version_option()
def main():
    """Hash Sentinel - File integrity monitoring using cryptographic hashes."""
    pass


@main.command()
@click.argument('path', type=click.Path(exists=True))
@click.option(
    '-o', '--output',
    default='baseline.json',
    help='Output file for baseline snapshot'
)
@click.option(
    '-a', '--algorithm',
    type=click.Choice(['md5', 'sha256', 'sha512'], case_sensitive=False),
    default='sha256',
    help='Hash algorithm to use'
)
@click.option(
    '--exclude',
    multiple=True,
    help='Glob patterns to exclude'
)
def baseline(path, output, algorithm, exclude):
    """Create a baseline snapshot of file hashes."""
    sentinel = HashSentinel(algorithm=algorithm)
    
    click.echo(f"Creating baseline for: {path}")
    click.echo(f"Algorithm: {algorithm}")
    
    result = sentinel.create_baseline(
        path,
        output,
        exclude_patterns=list(exclude)
    )
    
    file_count = len(result['files'])
    click.echo(f"Baseline created: {output}")
    click.echo(f"Files indexed: {file_count}")


@main.command()
@click.argument('path', type=click.Path(exists=True))
@click.option(
    '-b', '--baseline',
    'baseline_file',
    default='baseline.json',
    help='Baseline file to compare against'
)
@click.option(
    '-a', '--algorithm',
    type=click.Choice(['md5', 'sha256', 'sha512'], case_sensitive=False),
    default='sha256',
    help='Hash algorithm to use'
)
@click.option(
    '--json-output',
    is_flag=True,
    help='Output results as JSON'
)
def check(path, baseline_file, algorithm, json_output):
    """Compare current state against a baseline."""
    sentinel = HashSentinel(algorithm=algorithm)
    
    try:
        changes = sentinel.compare_baseline(path, baseline_file)
    except FileNotFoundError:
        click.echo(f"Error: Baseline file not found: {baseline_file}", err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    if json_output:
        click.echo(json.dumps(changes, indent=2))
    else:
        if not changes:
            click.echo("No changes detected.")
        else:
            click.echo(f"Detected {len(changes)} change(s):\n")
            for change in changes:
                status = change['status'].upper()
                path_str = change['path']
                
                if change['status'] == 'modified':
                    click.echo(f"  [{status}] {path_str}")
                    click.echo(f"    Old: {change['old_hash'][:16]}...")
                    click.echo(f"    New: {change['new_hash'][:16]}...")
                else:
                    click.echo(f"  [{status}] {path_str}")

    # Exit with error code if changes detected
    if changes:
        sys.exit(1)


@main.command()
@click.argument('path', type=click.Path(exists=True))
@click.option(
    '--threshold',
    default=1,
    help='Number of changes before alerting'
)
@click.option(
    '--window',
    default=60,
    help='Time window in seconds for threshold'
)
@click.option(
    '-a', '--algorithm',
    type=click.Choice(['md5', 'sha256', 'sha512'], case_sensitive=False),
    default='sha256',
    help='Hash algorithm to use'
)
def watch(path, threshold, window, algorithm):
    """Watch directory for real-time changes."""
    click.echo(f"Watching: {path}")
    click.echo(f"Algorithm: {algorithm}")
    click.echo(f"Alert threshold: {threshold} changes in {window}s")
    click.echo("Press Ctrl+C to stop.\n")

    def on_change(event):
        """Handle detected changes."""
        status = event['type'].upper()
        file_path = event['path']
        timestamp = event['timestamp']
        
        click.echo(f"[{timestamp}] {status}: {file_path}")
        if event.get('hash'):
            click.echo(f"  Hash: {event['hash'][:32]}...")

    monitor = FileMonitor(
        path,
        callback=on_change,
        threshold=threshold,
        window_seconds=window,
        algorithm=algorithm
    )

    try:
        with monitor:
            while True:
                pass
    except KeyboardInterrupt:
        click.echo("\nStopping monitor...")


if __name__ == '__main__':
    main()
