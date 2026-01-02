"""Background scheduler for automated bill processing."""
import schedule
import time
import logging
import sys
from datetime import datetime
from config import config
from agents.orchestrator import BillReminderOrchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scheduler.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def job_scan_emails():
    """Scheduled job to scan for new bills."""
    logger.info("=== Scheduled Email Scan ===")
    try:
        orchestrator = BillReminderOrchestrator()
        orchestrator.process_new_bills()
        logger.info("Email scan completed successfully")
    except Exception as e:
        logger.error(f"Error in email scan job: {e}", exc_info=True)

def job_check_payments():
    """Scheduled job to check for bill payments."""
    logger.info("=== Scheduled Payment Check ===")
    try:
        orchestrator = BillReminderOrchestrator()
        orchestrator.check_for_payments()
        logger.info("Payment check completed successfully")
    except Exception as e:
        logger.error(f"Error in payment check job: {e}", exc_info=True)

def main():
    """Run the scheduler."""
    logger.info("Starting Bill Reminder Scheduler...")
    logger.info(f"Email scan frequency: every {config.app.scheduler_email_check_hours} hours")
    logger.info(f"Payment check frequency: every {config.app.scheduler_qb_check_hours} hours")
    
    # Schedule email scanning
    schedule.every(config.app.scheduler_email_check_hours).hours.do(job_scan_emails)
    
    # Schedule payment checking
    schedule.every(config.app.scheduler_qb_check_hours).hours.do(job_check_payments)
    
    # Run initial scans
    logger.info("Running initial scans...")
    job_scan_emails()
    job_check_payments()
    
    # Keep running
    logger.info("Scheduler is now running. Press Ctrl+C to stop.")
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")
    except Exception as e:
        logger.error(f"Scheduler error: {e}", exc_info=True)

if __name__ == '__main__':
    main()
