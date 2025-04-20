"""Scheduler for automated file integrity checks."""

import threading
import time
import logging
from datetime import datetime, timedelta
from typing import Optional, Callable, List, Dict, Any
from dataclasses import dataclass, field
from enum import Enum
import sched

from .exceptions import HashSentinelError

logger = logging.getLogger(__name__)


class ScheduleInterval(Enum):
    """Predefined schedule intervals."""
    MINUTE = 60
    FIVE_MINUTES = 300
    FIFTEEN_MINUTES = 900
    THIRTY_MINUTES = 1800
    HOURLY = 3600
    SIX_HOURS = 21600
    TWELVE_HOURS = 43200
    DAILY = 86400
    WEEKLY = 604800


@dataclass
class ScheduledTask:
    """Represents a scheduled integrity check task."""
    task_id: str
    name: str
    callback: Callable
    interval_seconds: int
    enabled: bool = True
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    run_count: int = 0
    error_count: int = 0
    last_error: Optional[str] = None
    args: tuple = field(default_factory=tuple)
    kwargs: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if self.next_run is None:
            self.next_run = datetime.now()


class SchedulerError(HashSentinelError):
    """Scheduler-specific error."""
    pass


class IntegrityScheduler:
    """Scheduler for running automated file integrity checks."""

    def __init__(self, max_concurrent_tasks: int = 3):
        """
        Initialize the scheduler.

        Args:
            max_concurrent_tasks: Maximum number of tasks that can run concurrently
        """
        self._tasks: Dict[str, ScheduledTask] = {}
        self._scheduler = sched.scheduler(time.time, time.sleep)
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._task_counter = 0
        self._max_concurrent = max_concurrent_tasks
        self._active_tasks = 0
        self._semaphore = threading.Semaphore(max_concurrent_tasks)

    def add_task(
        self,
        name: str,
        callback: Callable,
        interval: ScheduleInterval | int,
        *args,
        **kwargs
    ) -> str:
        """
        Add a new scheduled task.

        Args:
            name: Human-readable name for the task
            callback: Function to call when task runs
            interval: Schedule interval (ScheduleInterval enum or seconds)
            *args: Arguments to pass to callback
            **kwargs: Keyword arguments to pass to callback

        Returns:
            Task ID
        """
        with self._lock:
            self._task_counter += 1
            task_id = f"task_{self._task_counter:04d}"

            interval_seconds = (
                interval.value if isinstance(interval, ScheduleInterval)
                else int(interval)
            )

            task = ScheduledTask(
                task_id=task_id,
                name=name,
                callback=callback,
                interval_seconds=interval_seconds,
                args=args,
                kwargs=kwargs
            )

            self._tasks[task_id] = task
            logger.info(f"Added scheduled task: {name} (ID: {task_id}, interval: {interval_seconds}s)")

            if self._running:
                self._schedule_task(task)

            return task_id

    def remove_task(self, task_id: str) -> bool:
        """
        Remove a scheduled task.

        Args:
            task_id: ID of the task to remove

        Returns:
            True if task was removed, False if not found
        """
        with self._lock:
            if task_id in self._tasks:
                del self._tasks[task_id]
                logger.info(f"Removed scheduled task: {task_id}")
                return True
            return False

    def enable_task(self, task_id: str) -> bool:
        """Enable a task."""
        with self._lock:
            if task_id in self._tasks:
                self._tasks[task_id].enabled = True
                logger.info(f"Enabled task: {task_id}")
                return True
            return False

    def disable_task(self, task_id: str) -> bool:
        """Disable a task."""
        with self._lock:
            if task_id in self._tasks:
                self._tasks[task_id].enabled = False
                logger.info(f"Disabled task: {task_id}")
                return True
            return False

    def get_task(self, task_id: str) -> Optional[ScheduledTask]:
        """Get a task by ID."""
        return self._tasks.get(task_id)

    def list_tasks(self) -> List[ScheduledTask]:
        """Get all scheduled tasks."""
        return list(self._tasks.values())

    def _schedule_task(self, task: ScheduledTask):
        """Schedule a task for execution."""
        if not task.enabled:
            return

        delay = (task.next_run - datetime.now()).total_seconds()
        if delay < 0:
            delay = 0

        self._scheduler.enter(
            delay,
            1,
            self._execute_task,
            argument=(task.task_id,)
        )

    def _execute_task(self, task_id: str):
        """Execute a scheduled task."""
        task = self._tasks.get(task_id)
        if not task or not task.enabled:
            return

        # Use semaphore to limit concurrent tasks
        if not self._semaphore.acquire(blocking=False):
            logger.warning(f"Task {task_id} skipped: max concurrent tasks reached")
            # Reschedule for later
            task.next_run = datetime.now() + timedelta(seconds=30)
            if self._running:
                self._schedule_task(task)
            return

        try:
            with self._lock:
                self._active_tasks += 1

            logger.debug(f"Executing task: {task.name} ({task_id})")
            task.last_run = datetime.now()
            task.callback(*task.args, **task.kwargs)
            task.run_count += 1
            logger.info(f"Task completed: {task.name} ({task_id})")

        except Exception as e:
            task.error_count += 1
            task.last_error = str(e)
            logger.error(f"Task {task_id} failed: {e}")

        finally:
            self._semaphore.release()
            with self._lock:
                self._active_tasks -= 1

            # Schedule next run
            task.next_run = datetime.now() + timedelta(seconds=task.interval_seconds)
            if self._running:
                self._schedule_task(task)

    def start(self):
        """Start the scheduler in a background thread."""
        if self._running:
            logger.warning("Scheduler is already running")
            return

        self._running = True

        # Schedule all tasks
        for task in self._tasks.values():
            self._schedule_task(task)

        # Run scheduler in background thread
        self._thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self._thread.start()
        logger.info("Scheduler started")

    def _run_scheduler(self):
        """Run the scheduler loop."""
        while self._running:
            if not self._scheduler.empty():
                self._scheduler.run(blocking=False)
            time.sleep(0.1)

    def stop(self, wait: bool = True, timeout: float = 30.0):
        """
        Stop the scheduler.

        Args:
            wait: Whether to wait for running tasks to complete
            timeout: Maximum time to wait for tasks
        """
        self._running = False

        if wait and self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)

        # Clear pending events
        while not self._scheduler.empty():
            try:
                event = self._scheduler.queue[0]
                self._scheduler.cancel(event)
            except (ValueError, IndexError):
                break

        logger.info("Scheduler stopped")

    def run_now(self, task_id: str) -> bool:
        """
        Run a task immediately.

        Args:
            task_id: ID of the task to run

        Returns:
            True if task was executed, False if not found
        """
        task = self._tasks.get(task_id)
        if not task:
            return False

        # Run in a separate thread to not block
        thread = threading.Thread(
            target=self._execute_task,
            args=(task_id,),
            daemon=True
        )
        thread.start()
        return True

    @property
    def is_running(self) -> bool:
        """Check if scheduler is running."""
        return self._running

    @property
    def active_task_count(self) -> int:
        """Get count of currently running tasks."""
        return self._active_tasks

    def get_status(self) -> Dict[str, Any]:
        """Get scheduler status."""
        return {
            'running': self._running,
            'task_count': len(self._tasks),
            'active_tasks': self._active_tasks,
            'max_concurrent': self._max_concurrent,
            'tasks': [
                {
                    'id': t.task_id,
                    'name': t.name,
                    'enabled': t.enabled,
                    'interval': t.interval_seconds,
                    'last_run': t.last_run.isoformat() if t.last_run else None,
                    'next_run': t.next_run.isoformat() if t.next_run else None,
                    'run_count': t.run_count,
                    'error_count': t.error_count
                }
                for t in self._tasks.values()
            ]
        }
