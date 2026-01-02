"""Orchestrator Agent - Coordinates multi-agent workflow using AutoGen."""
import autogen
from datetime import datetime
from typing import List, Dict, Any
import logging
from config import config
from database import get_db_session
from models import Bill, CalendarEvent, QuickBooksEntry, BillStatus
from agents.email_agent import EmailAgent
from agents.calendar_agent import CalendarAgent
from agents.quickbooks_agent import QuickBooksAgent
from utils.email_notifier import EmailNotifier
from state import state_manager

logger = logging.getLogger(__name__)

class BillReminderOrchestrator:
    """Orchestrates the bill reminder workflow using AutoGen agents."""
    
    def __init__(self):
        """Initialize the orchestrator."""
        self.email_agent = EmailAgent()
        self.calendar_agent = CalendarAgent()
        self.qb_agent = QuickBooksAgent()
        self.email_notifier = EmailNotifier()
        
        # Configure Gemini for AutoGen
        self.llm_config = {
            "model": "gemini-1.5-pro",
            "api_key": config.google.ai_api_key,
            "api_type": "google",
        }
    
    def process_new_bills(self):
        """Scan for new bills and create calendar reminders."""
        logger.info("Starting bill processing workflow...")
        
        # Get last scan date or use configured start date
        last_scan = state_manager.get_last_email_scan(default=config.app.email_check_from_date)
        logger.info(f"Scanning emails since: {last_scan}")
        
        # Step 1: Scan emails for bills
        logger.info("Step 1: Scanning emails for bills")
        bills = self.email_agent.scan_for_bills(last_scan)
        
        # Update last scan date
        state_manager.set_last_email_scan(datetime.now())
        
        if not bills:
            logger.info("No new bills found")
            return
        
        # Step 2: Save bills to database and create calendar events
        logger.info(f"Step 2: Processing {len(bills)} bills")
        
        with get_db_session() as session:
            for bill_data in bills:
                # Check if bill already exists
                existing_bill = session.query(Bill).filter_by(
                    email_id=bill_data['email_id']
                ).first()
                
                if existing_bill:
                    logger.info(f"Bill already exists: {bill_data['vendor_name']}")
                    continue
                
                # Create bill record
                bill = Bill(
                    email_id=bill_data['email_id'],
                    vendor_name=bill_data['vendor_name'],
                    amount=bill_data['amount'],
                    due_date=bill_data['due_date'],
                    description=bill_data.get('description'),
                    account_number=bill_data.get('account_number'),
                    status=BillStatus.PENDING
                )
                session.add(bill)
                session.flush()  # Get the bill ID
                
                # Create calendar reminder (single event with 7-day notification)
                logger.info(f"Creating calendar event for {bill.vendor_name}")
                event_id = self.calendar_agent.create_bill_reminder(
                    vendor_name=bill.vendor_name,
                    amount=bill.amount,
                    due_date=bill.due_date,
                    description=bill.description
                )
                
                if event_id:
                    session.add(CalendarEvent(
                        bill_id=bill.id,
                        event_id=event_id,
                        event_type='due_date',
                        event_date=bill.due_date
                    ))
                
                logger.info(f"Processed bill: {bill.vendor_name} - ${bill.amount}")
        
        logger.info("Bill processing complete")
    
    def _process_payment_for_bill(
        self,
        bill: Bill,
        payment_details: Dict[str, Any],
        session,
        source: str = "QuickBooks"
    ):
        """
        Common method to process a payment for a bill.
        
        Args:
            bill: Bill object to mark as paid
            payment_details: Dictionary with payment information
            session: Database session
            source: Source of payment ("QuickBooks" or "Email")
        """
        logger.info(f"Processing {source} payment for {bill.vendor_name}")
        
        # Record the payment entry
        qb_entry = QuickBooksEntry(
            bill_id=bill.id,
            check_number=payment_details.get('check_number'),
            transaction_id=payment_details.get('transaction_id'),
            payee_name=payment_details.get('payee_name'),
            amount=payment_details.get('amount'),
            check_date=payment_details.get('check_date', datetime.now())
        )
        session.add(qb_entry)
        
        # Update bill status
        bill.status = BillStatus.PAID
        
        # Get calendar events for this bill
        calendar_events = session.query(CalendarEvent).filter_by(
            bill_id=bill.id,
            deleted_at=None
        ).all()
        
        # Delete calendar events
        event_ids = [event.event_id for event in calendar_events]
        if event_ids:
            deleted_count = self.calendar_agent.delete_bill_reminders(event_ids)
            logger.info(f"Deleted {deleted_count} calendar events")
            
            # Mark events as deleted
            for event in calendar_events:
                event.deleted_at = datetime.utcnow()
        
        # Send email notification
        if config.notification.email:
            self.email_notifier.send_payment_notification(
                to_email=config.notification.email,
                vendor_name=bill.vendor_name,
                amount=bill.amount,
                due_date=bill.due_date,
                check_number=payment_details.get('check_number'),
                check_date=payment_details.get('check_date')
            )
        
        logger.info(f"Completed payment processing for {bill.vendor_name} from {source}")
    
    def check_for_payments(self):
        """Check QuickBooks for payments and remove calendar reminders."""
        logger.info("Checking for bill payments in QuickBooks...")
        
        # Update last QuickBooks check date
        state_manager.set_last_qb_check(datetime.now())
        
        with get_db_session() as session:
            # Get all pending bills
            pending_bills = session.query(Bill).filter_by(status=BillStatus.PENDING).all()
            
            if not pending_bills:
                logger.info("No pending bills to check")
                return
            
            logger.info(f"Checking {len(pending_bills)} pending bills")
            
            # Check if we should search multiple company files
            use_multi_file = config.quickbooks.has_multiple_files
            
            # Connect to QuickBooks (single file mode or will iterate in multi-file mode)
            if use_multi_file:
                logger.info(f"Searching across {len(config.quickbooks.company_files)} company files")
                
                for bill in pending_bills:
                    # Search all company files
                    result = self.qb_agent.find_matching_payment_all_files(
                        vendor_name=bill.vendor_name,
                        amount=bill.amount,
                        due_date=bill.due_date
                    )
                    
                    if result:
                        payment, company_file = result
                        logger.info(f"Found payment for {bill.vendor_name} in {company_file}")
                        
                        # Process the payment using common method
                        self._process_payment_for_bill(
                            bill=bill,
                            payment_details=payment,
                            session=session,
                            source=f"QuickBooks ({company_file})"
                        )
            else:
                # Single company file mode
                with self.qb_agent as qb:
                    for bill in pending_bills:
                        # Look for matching payment
                        payment = qb.find_matching_payment(
                            vendor_name=bill.vendor_name,
                            amount=bill.amount,
                            due_date=bill.due_date
                        )
                        
                        if payment:
                            logger.info(f"Found payment for {bill.vendor_name}")
                            
                            # Process the payment using common method
                            self._process_payment_for_bill(
                                bill=bill,
                                payment_details=payment,
                                session=session,
                                source="QuickBooks"
                            )
        
        logger.info("Payment check complete")
    
    def check_for_payment_confirmations(self):
        """Check emails for payment confirmations and mark bills as paid."""
        logger.info("Checking emails for payment confirmations...")
        
        # Get last scan date or use configured start date
        last_scan = state_manager.get_last_email_scan(default=config.app.email_check_from_date)
        logger.info(f"Scanning payment confirmations since: {last_scan}")
        
        # Scan for payment confirmations
        payment_confirmations = self.email_agent.scan_for_payment_confirmations(last_scan)
        
        if not payment_confirmations:
            logger.info("No payment confirmations found")
            return
        
        logger.info(f"Processing {len(payment_confirmations)} payment confirmations")
        
        with get_db_session() as session:
            for payment in payment_confirmations:
                # Try to match to a pending bill
                # Match by vendor name and amount (within tolerance)
                pending_bills = session.query(Bill).filter_by(status=BillStatus.PENDING).all()
                
                matched_bill = None
                for bill in pending_bills:
                    # Check vendor name similarity
                    payee_lower = payment['payee_name'].lower()
                    vendor_lower = bill.vendor_name.lower()
                    
                    # Check if names match (fuzzy)
                    if payee_lower in vendor_lower or vendor_lower in payee_lower:
                        # Check amount (within $0.01 tolerance)
                        if abs(bill.amount - payment['amount']) <= 0.01:
                            matched_bill = bill
                            break
                
                if matched_bill:
                    logger.info(f"Matched payment confirmation to bill: {matched_bill.vendor_name}")
                    
                    # Prepare payment details in standard format
                    payment_details = {
                        'check_number': payment.get('confirmation_number'),
                        'transaction_id': payment.get('email_id'),
                        'payee_name': payment['payee_name'],
                        'amount': payment['amount'],
                        'check_date': payment.get('payment_date', datetime.now())
                    }
                    
                    # Process the payment using common method
                    self._process_payment_for_bill(
                        bill=matched_bill,
                        payment_details=payment_details,
                        session=session,
                        source="Email Confirmation"
                    )
                else:
                    logger.info(f"No matching bill found for payment: {payment['payee_name']} - ${payment['amount']}")
        
        logger.info("Payment confirmation check complete")
    
    def run_full_workflow(self):
        """Run the complete bill reminder workflow."""
        logger.info("=== Starting Bill Reminder Workflow ===")
        
        try:
            # Process new bills
            self.process_new_bills()
            
            # Check for payments in QuickBooks
            self.check_for_payments()
            
            # Check for payment confirmations in email
            self.check_for_payment_confirmations()
            
            logger.info("=== Workflow Complete ===")
        
        except Exception as e:
            logger.error(f"Error in workflow: {e}", exc_info=True)
            raise
