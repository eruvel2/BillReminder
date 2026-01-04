"""Main application entry point for Bill Reminder System."""
import argparse
import logging
import sys
from datetime import datetime
from config import config
from database import init_database, get_db_session
from models import Bill, BillStatus

# Make orchestrator import optional (requires autogen which may not be installed)
try:
    from agents.orchestrator import BillReminderOrchestrator
    ORCHESTRATOR_AVAILABLE = True
except ImportError as e:
    ORCHESTRATOR_AVAILABLE = False
    print(f"Warning: Orchestrator not available ({e}). Some features will be limited.")

from state import state_manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bill_reminder.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def validate_config():
    """Validate configuration before running."""
    errors = config.validate()
    
    if errors:
        logger.error("Configuration errors found:")
        for error in errors:
            logger.error(f"  - {error}")
        logger.error("\nPlease check your .env file and ensure all required settings are configured.")
        sys.exit(1)
    
    logger.info("Configuration validated successfully")

def init_app():
    """Initialize the application."""
    logger.info("Initializing Bill Reminder System...")
    
    # Validate configuration
    validate_config()
    
    # Initialize database
    try:
        init_database()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        sys.exit(1)

def run_email_scan():
    """Run email scan for new bills."""
    if not ORCHESTRATOR_AVAILABLE:
        print("Error: Orchestrator not available. Please install autogen: pip install pyautogen")
        return
    
    orchestrator = BillReminderOrchestrator()
    orchestrator.process_new_bills()

def run_payment_check():
    """Check for payments in QuickBooks."""
    if not ORCHESTRATOR_AVAILABLE:
        print("Error: Orchestrator not available. Please install autogen: pip install pyautogen")
        return
    
    orchestrator = BillReminderOrchestrator()
    orchestrator.check_for_payments()

def run_full_workflow():
    """Run the complete workflow."""
    if not ORCHESTRATOR_AVAILABLE:
        print("Error: Orchestrator not available. Please install autogen: pip install pyautogen")
        return
    
    orchestrator = BillReminderOrchestrator()
    orchestrator.run_full_workflow()

def show_status():
    """Display current bill status."""
    with get_db_session() as session:
        pending_bills = session.query(Bill).filter_by(status=BillStatus.PENDING).all()
        paid_bills = session.query(Bill).filter_by(status=BillStatus.PAID).all()
        
        print("\n=== Bill Reminder Status ===\n")
        
        print(f"Pending Bills: {len(pending_bills)}")
        if pending_bills:
            print("\nPending:")
            for bill in pending_bills:
                print(f"  - {bill.vendor_name}: ${bill.amount:.2f} due {bill.due_date.strftime('%Y-%m-%d')}")
        
        print(f"\nPaid Bills: {len(paid_bills)}")
        if paid_bills:
            print("\nRecently Paid:")
            for bill in paid_bills[:5]:  # Show last 5
                print(f"  - {bill.vendor_name}: ${bill.amount:.2f}")
        
        print("\n")

def show_state():
    """Display current state information."""
    print("\n=== Bill Reminder State ===\n")
    
    last_email_scan = state_manager.get_last_email_scan()
    last_qb_check = state_manager.get_last_qb_check()
    
    if last_email_scan:
        print(f"Last Email Scan: {last_email_scan.strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print(f"Last Email Scan: Never (will use {config.app.email_check_from_date.strftime('%Y-%m-%d')})")
    
    if last_qb_check:
        print(f"Last QuickBooks Check: {last_qb_check.strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print("Last QuickBooks Check: Never")
    
    print("\n")

def reset_state():
    """Reset state to start scanning from configured date."""
    response = input("Are you sure you want to reset state? This will scan from the configured start date. (y/n): ")
    if response.lower() == 'y':
        state_manager.reset()
        print("✓ State reset successfully")
    else:
        print("Reset cancelled")

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Bill Reminder System')
    parser.add_argument(
        'command',
        choices=['init', 'scan', 'check', 'check-email-payments', 'run', 'status', 'state', 'reset-state'],
        help='Command to execute'
    )
    
    args = parser.parse_args()
    
    if args.command == 'init':
        init_app()
        print("✓ Bill Reminder System initialized successfully")
        print("\nNext steps:")
        print("1. Copy .env.example to .env and configure your API credentials")
        print("2. Place your Google OAuth credentials.json file in this directory")
        print("3. Run 'python main.py scan' to scan for bills")
    
    elif args.command == 'scan':
        init_app()
        run_email_scan()
        print("✓ Email scan complete")
    
    elif args.command == 'check':
        init_app()
        run_payment_check()
        print("✓ Payment check complete")
    
    elif args.command == 'check-email-payments':
        init_app()
        orchestrator = BillReminderOrchestrator()
        orchestrator.check_for_payment_confirmations()
        print("✓ Email payment confirmation check complete")
    
    elif args.command == 'run':
        init_app()
        run_full_workflow()
        print("✓ Full workflow complete")
    
    elif args.command == 'status':
        show_status()
    
    elif args.command == 'state':
        show_state()
    
    elif args.command == 'reset-state':
        reset_state()

if __name__ == '__main__':
    main()
