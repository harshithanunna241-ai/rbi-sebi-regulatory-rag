
import logging

from apscheduler.schedulers.blocking import BlockingScheduler

from app.config import POLL_INTERVAL_MINUTES
from app.ingestion.rss_poller import run_ingestion


def start_scheduler():
    """Start automatic regulatory RSS monitoring."""

    scheduler = BlockingScheduler()

    # Run ingestion immediately when scheduler starts
    logging.info("Running initial RSS ingestion")

    run_ingestion()

    # Schedule subsequent runs
    scheduler.add_job(
        run_ingestion,
        trigger="interval",
        minutes=POLL_INTERVAL_MINUTES,
        id="regulatory_rss_job",
        max_instances=1,
        coalesce=True
    )

    logging.info(
        "Regulatory RSS scheduler started. "
        "Polling interval: %s minutes",
        POLL_INTERVAL_MINUTES
    )

    try:
        scheduler.start()

    except (KeyboardInterrupt, SystemExit):

        logging.info("Stopping regulatory RSS scheduler")

        scheduler.shutdown()


if __name__ == "__main__":
    start_scheduler()
