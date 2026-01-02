"""QuickBooks Agent - Monitors QuickBooks check register for bill payments."""
import win32com.client
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging
from utils.qbxml_builder import build_check_query, parse_check_response
from config import config

logger = logging.getLogger(__name__)

class QuickBooksAgent:
    """Agent for monitoring QuickBooks Desktop check register."""
    
    def __init__(self):
        """Initialize the QuickBooks agent."""
        self.qb_app = None
        self.company_files = config.quickbooks.company_files
        self.current_file = None
        self.connected = False
    
    def connect(self, company_file: Optional[str] = None):
        """
        Connect to QuickBooks Desktop.
        
        Args:
            company_file: Specific company file to connect to, or None for first file
        """
        if company_file is None:
            if not self.company_files:
                raise ValueError("No QuickBooks company files configured")
            company_file = self.company_files[0]
        
        try:
            # Create QuickBooks application object
            self.qb_app = win32com.client.Dispatch("QBXMLRP2.RequestProcessor")
            
            # Open connection
            self.qb_app.OpenConnection("", "Bill Reminder System")
            
            # Open company file
            self.qb_app.BeginSession(company_file, 1)  # 1 = qbFileOpenDoNotCare
            
            self.current_file = company_file
            self.connected = True
            logger.info(f"Connected to QuickBooks: {company_file}")
        
        except Exception as e:
            logger.error(f"Error connecting to QuickBooks {company_file}: {e}")
            self.connected = False
            raise
    
    def disconnect(self):
        """Disconnect from QuickBooks Desktop."""
        if self.qb_app and self.connected:
            try:
                self.qb_app.EndSession()
                self.qb_app.CloseConnection()
                self.connected = False
                logger.info("Disconnected from QuickBooks")
            except Exception as e:
                logger.error(f"Error disconnecting from QuickBooks: {e}")
    
    def query_checks(
        self,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        payee_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Query QuickBooks for check transactions.
        
        Args:
            from_date: Start date for query
            to_date: End date for query
            payee_name: Filter by payee name
            
        Returns:
            List of check dictionaries
        """
        if not self.connected:
            self.connect()
        
        try:
            # Build QBXML query
            qbxml_query = build_check_query(from_date, to_date, payee_name)
            
            # Execute query
            response = self.qb_app.ProcessRequest("", qbxml_query)
            
            # Parse response
            checks = parse_check_response(response)
            
            logger.info(f"Found {len(checks)} checks in QuickBooks")
            return checks
        
        except Exception as e:
            logger.error(f"Error querying QuickBooks checks: {e}")
            return []
    
    def find_matching_payment(
        self,
        vendor_name: str,
        amount: float,
        due_date: datetime,
        tolerance_days: int = 30,
        amount_tolerance: float = 0.01
    ) -> Optional[Dict[str, Any]]:
        """
        Find a check that matches a bill.
        
        Args:
            vendor_name: Expected vendor/payee name
            amount: Expected amount
            due_date: Bill due date
            tolerance_days: Number of days before/after due date to search
            amount_tolerance: Acceptable difference in amount
            
        Returns:
            Matching check dictionary or None
        """
        # Query checks around the due date
        from_date = due_date - timedelta(days=tolerance_days)
        to_date = due_date + timedelta(days=tolerance_days)
        
        checks = self.query_checks(from_date=from_date, to_date=to_date)
        
        # Try to find exact match by payee name
        for check in checks:
            payee = check.get('payee_name', '').lower()
            check_amount = check.get('amount', 0)
            
            # Check if vendor name matches (fuzzy match)
            if vendor_name.lower() in payee or payee in vendor_name.lower():
                # Check if amount matches within tolerance
                if abs(check_amount - amount) <= amount_tolerance:
                    logger.info(f"Found matching payment: {check}")
                    return check
        
        # If no exact match, try looser matching by amount only
        for check in checks:
            check_amount = check.get('amount', 0)
            if abs(check_amount - amount) <= amount_tolerance:
                logger.info(f"Found potential matching payment by amount: {check}")
                return check
        
        logger.info(f"No matching payment found for {vendor_name} - ${amount}")
        return None
    
    def find_matching_payment_all_files(
        self,
        vendor_name: str,
        amount: float,
        due_date: datetime,
        tolerance_days: int = 30,
        amount_tolerance: float = 0.01
    ) -> Optional[tuple[Dict[str, Any], str]]:
        """
        Find a check that matches a bill across all company files.
        
        Args:
            vendor_name: Expected vendor/payee name
            amount: Expected amount
            due_date: Bill due date
            tolerance_days: Number of days before/after due date to search
            amount_tolerance: Acceptable difference in amount
            
        Returns:
            Tuple of (matching check dictionary, company file path) or None
        """
        for company_file in self.company_files:
            try:
                # Disconnect from current file if connected
                if self.connected:
                    self.disconnect()
                
                # Connect to this company file
                self.connect(company_file)
                
                # Search for payment
                payment = self.find_matching_payment(
                    vendor_name=vendor_name,
                    amount=amount,
                    due_date=due_date,
                    tolerance_days=tolerance_days,
                    amount_tolerance=amount_tolerance
                )
                
                if payment:
                    logger.info(f"Found payment in company file: {company_file}")
                    return (payment, company_file)
            
            except Exception as e:
                logger.error(f"Error searching company file {company_file}: {e}")
                continue
        
        logger.info(f"No matching payment found in any company file for {vendor_name}")
        return None
    
    def get_recent_checks(self, days: int = 7) -> List[Dict[str, Any]]:
        """
        Get all checks from the last N days.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of check dictionaries
        """
        from_date = datetime.now() - timedelta(days=days)
        return self.query_checks(from_date=from_date)
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
