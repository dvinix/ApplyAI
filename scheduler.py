# scheduler.py
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from core.graph import run_pipeline
from loguru import logger
import sys

def start_scheduler(run_now=False):
    """Start the daily scheduler"""
    scheduler = BlockingScheduler()
    
    # Schedule daily at 9 AM
    scheduler.add_job(
        run_pipeline,
        trigger=CronTrigger(hour=9, minute=0),
        id="daily_job_hunt",
        name="Daily Job Hunting Pipeline"
    )
    
    logger.info("Scheduler started. Pipeline will run daily at 9:00 AM")
    
    if run_now:
        logger.info("Running pipeline immediately as requested")
        run_pipeline()
    
    try:
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")
        sys.exit(0)