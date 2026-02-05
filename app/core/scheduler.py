"""APScheduler-based task scheduling for topic collection."""

import asyncio
import os
from datetime import datetime, timezone
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger


# Module-level scheduler instance
scheduler: Optional[BackgroundScheduler] = None

# Track last collection result
_last_collection_result: Optional[dict] = None
_last_collection_time: Optional[datetime] = None


def _run_collection_job():
    """Execute collection job in a new event loop."""
    global _last_collection_result, _last_collection_time

    # Import inside function to avoid circular imports
    from flask import current_app
    from app.core.collector import TopicCollector

    print(f"[Scheduler] Running scheduled collection at {datetime.now(timezone.utc).isoformat()}")

    try:
        # Create collector with app config
        min_score = current_app.config.get('TOPIC_MIN_SCORE', 50)
        freshness_hours = current_app.config.get('TOPIC_FRESHNESS_HOURS', 72)
        collector = TopicCollector(min_score=min_score, freshness_hours=freshness_hours)

        # Run async collection in new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(collector.run_collection())
        finally:
            loop.close()

        _last_collection_result = result
        _last_collection_time = datetime.now(timezone.utc)

        print(f"[Scheduler] Collection completed: {result}")

    except Exception as e:
        print(f"[Scheduler] Collection failed: {e}")
        _last_collection_result = {"status": "error", "error": str(e)}
        _last_collection_time = datetime.now(timezone.utc)


def init_scheduler(app):
    """Initialize and start the scheduler if enabled."""
    global scheduler

    # Check if scheduling is enabled
    if not app.config.get('COLLECTION_ENABLE_SCHEDULE', False):
        print("[Scheduler] Scheduled collection disabled")
        return

    # Prevent duplicate scheduler in Flask reloader
    # In debug mode with reloader, WERKZEUG_RUN_MAIN is set only in the child process
    if app.debug and os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        print("[Scheduler] Skipping scheduler init in reloader parent process")
        return

    # Create scheduler if not exists
    if scheduler is None:
        scheduler = BackgroundScheduler()

    # Get interval from config
    interval_minutes = app.config.get('COLLECTION_INTERVAL_MINUTES', 60)

    # Add job with max_instances=1 to prevent overlapping runs
    scheduler.add_job(
        func=_run_collection_job,
        trigger=IntervalTrigger(minutes=interval_minutes),
        id='topic_collection',
        name='Scheduled Topic Collection',
        max_instances=1,
        replace_existing=True,
    )

    # Start scheduler
    if not scheduler.running:
        scheduler.start()
        print(f"[Scheduler] Started with {interval_minutes}min interval")


def get_scheduler_state() -> dict:
    """Get current scheduler state."""
    if scheduler is None:
        return {
            "enabled": False,
            "running": False,
            "jobs": [],
        }

    jobs = []
    for job in scheduler.get_jobs():
        next_run = job.next_run_time
        jobs.append({
            "id": job.id,
            "name": job.name,
            "next_run": next_run.isoformat() if next_run else None,
        })

    return {
        "enabled": True,
        "running": scheduler.running,
        "jobs": jobs,
        "last_collection": {
            "time": _last_collection_time.isoformat() if _last_collection_time else None,
            "result": _last_collection_result,
        },
    }


def pause_scheduler() -> bool:
    """Pause the scheduler."""
    if scheduler is None or not scheduler.running:
        return False

    scheduler.pause()
    return True


def resume_scheduler() -> bool:
    """Resume the scheduler."""
    if scheduler is None:
        return False

    scheduler.resume()
    return True


def trigger_collection_now() -> dict:
    """Manually trigger an immediate collection."""
    global _last_collection_result, _last_collection_time

    from flask import current_app
    from app.core.collector import TopicCollector

    min_score = current_app.config.get('TOPIC_MIN_SCORE', 50)
    freshness_hours = current_app.config.get('TOPIC_FRESHNESS_HOURS', 72)
    collector = TopicCollector(min_score=min_score, freshness_hours=freshness_hours)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(collector.run_collection())
    finally:
        loop.close()

    _last_collection_result = result
    _last_collection_time = datetime.now(timezone.utc)

    return result


def shutdown_scheduler():
    """Shutdown the scheduler gracefully."""
    global scheduler
    if scheduler is not None and scheduler.running:
        scheduler.shutdown(wait=False)
        print("[Scheduler] Shutdown complete")
