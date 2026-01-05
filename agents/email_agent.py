"""Email Agent - Scans Gmail for bill emails and extracts details."""
import base64
from datetime import datetime
from typing import List, Dict, Any, Optional
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import os
import logging
from config import config
from utils.email_parser import is_bill_email, extract_bill_details, clean_email_body

logger = logging.getLogger(__name__)

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

class EmailAgent:
    """Agent for scanning Gmail and detecting bill emails."""
    
    def __init__(self):
        """Initialize the email agent."""
        self.service = None
        self.creds = None
        
    def authenticate(self):
        """Authenticate with Gmail API."""
        token_file = 'token.json'
        
        if os.path.exists(token_file):
            self.creds = Credentials.from_authorized_user_file(token_file, SCOPES)
        
        # Refresh or get new credentials
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                # This will require manual OAuth flow
                flow = InstalledAppFlow.from_client_secrets_file(
                    'credentials.json', SCOPES)
                self.creds = flow.run_local_server(port=0)
            
            # Save credentials
            with open(token_file, 'w') as token:
                token.write(self.creds.to_json())
        
        self.service = build('gmail', 'v1', credentials=self.creds)
        logger.info("Gmail authentication successful")
    
    def get_emails_since(self, since_date: datetime) -> List[Dict[str, Any]]:
        """
        Retrieve emails received since a specific date and time.
        
        Args:
            since_date: Datetime to start searching from
            
        Returns:
            List of email dictionaries filtered by datetime
        """
        if not self.service:
            self.authenticate()
        
        try:
            # Format date for Gmail query (Gmail API only supports date-level filtering)
            # We'll filter by time after retrieving the emails
            date_str = since_date.strftime('%Y/%m/%d')
            query = f'after:{date_str}'
            
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=100
            ).execute()
            
            messages = results.get('messages', [])
            logger.info(f"Found {len(messages)} emails since {date_str} (before time filtering)")
            
            # Filter by time since Gmail API only supports date filtering
            filtered_messages = []
            for msg in messages:
                # Get email details to check the date
                email_details = self.get_email_details(msg['id'])
                if email_details:
                    # Convert timezone-aware datetime to naive for comparison
                    email_date = email_details['date']
                    if email_date.tzinfo is not None:
                        email_date = email_date.replace(tzinfo=None)
                    
                    if email_date >= since_date:
                        filtered_messages.append(msg)
            
            logger.info(f"Found {len(filtered_messages)} emails since {since_date} (after time filtering)")
            return filtered_messages
        
        except HttpError as error:
            logger.error(f"Error retrieving emails: {error}")
            return []
    
    def get_email_details(self, message_id: str) -> Optional[Dict[str, Any]]:
        """
        Get full details of a specific email.
        
        Args:
            message_id: Gmail message ID
            
        Returns:
            Dictionary with email details
        """
        if not self.service:
            self.authenticate()
        
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()
            
            # Extract headers
            headers = message['payload']['headers']
            subject = next((h['value'] for h in headers if h['name'].lower() == 'subject'), '')
            from_email = next((h['value'] for h in headers if h['name'].lower() == 'from'), '')
            date_str = next((h['value'] for h in headers if h['name'].lower() == 'date'), '')
            
            # Extract body
            body = self._get_email_body(message['payload'])
            
            # Parse date
            from email.utils import parsedate_to_datetime
            email_date = parsedate_to_datetime(date_str) if date_str else datetime.now()
            
            return {
                'id': message_id,
                'subject': subject,
                'from': from_email,
                'date': email_date,
                'body': clean_email_body(body)
            }
        
        except HttpError as error:
            logger.error(f"Error getting email details for {message_id}: {error}")
            return None
    
    def _get_email_body(self, payload: Dict) -> str:
        """Extract email body from payload."""
        body = ""
        
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                        break
                elif part['mimeType'] == 'text/html' and not body:
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
        elif 'body' in payload and 'data' in payload['body']:
            body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')
        
        return body
    
    def scan_for_bills(self, since_date: datetime) -> List[Dict[str, Any]]:
        """
        Scan emails for bills and extract details.
        
        Args:
            since_date: Date to start scanning from
            
        Returns:
            List of bill dictionaries
        """
        import time
        bills = []
        api_call_count = 0  # Track API calls for rate limiting
        
        messages = self.get_emails_since(since_date)
        logger.info(f"Scanning {len(messages)} emails for bills...")
        
        for i, msg in enumerate(messages):
            email_details = self.get_email_details(msg['id'])
            if not email_details:
                continue
            
            # Check if it's a bill (API call #1)
            if is_bill_email(email_details['subject'], email_details['body']):
                api_call_count += 1
                logger.info(f"Found bill email: {email_details['subject']}")
                
                # Extract bill details (API call #2)
                bill_details = extract_bill_details(
                    email_details['subject'],
                    email_details['body'],
                    email_details['date']
                )
                api_call_count += 1
                
                if bill_details:
                    bill_details['email_id'] = email_details['id']
                    bills.append(bill_details)
                    logger.info(f"Extracted bill: {bill_details['vendor_name']} - ${bill_details['amount']}")
            else:
                api_call_count += 1  # is_bill_email call
            
            # Rate limiting: Sleep after every 14 API calls to stay under 15/min limit
            if api_call_count >= 14:
                logger.info(f"Rate limit: Processed {i+1}/{len(messages)} emails. Sleeping 60s to respect API limits...")
                time.sleep(60)
                api_call_count = 0
        
        logger.info(f"Found {len(bills)} bills total")
        return bills
    
    def scan_for_payment_confirmations(self, since_date: datetime) -> List[Dict[str, Any]]:
        """
        Scan emails for payment confirmations and scheduled payments.
        
        Args:
            since_date: Date to start scanning from
            
        Returns:
            List of payment confirmation dictionaries
        """
        from utils.email_parser import is_payment_confirmation_email, extract_payment_confirmation_details
        import time
        
        payments = []
        api_call_count = 0  # Track API calls for rate limiting
        
        messages = self.get_emails_since(since_date)
        logger.info(f"Scanning {len(messages)} emails for payment confirmations...")
        
        for i, msg in enumerate(messages):
            email_details = self.get_email_details(msg['id'])
            if not email_details:
                continue
            
            # Check if it's a payment confirmation (API call #1)
            if is_payment_confirmation_email(email_details['subject'], email_details['body']):
                api_call_count += 1
                logger.info(f"Found payment confirmation email: {email_details['subject']}")
                
                # Extract payment details (API call #2)
                payment_details = extract_payment_confirmation_details(
                    email_details['subject'],
                    email_details['body'],
                    email_details['date']
                )
                api_call_count += 1
                
                if payment_details:
                    payment_details['email_id'] = email_details['id']
                    payments.append(payment_details)
                    logger.info(f"Extracted payment: {payment_details['payee_name']} - ${payment_details['amount']}")
            else:
                api_call_count += 1  # is_payment_confirmation_email call
            
            # Rate limiting: Sleep after every 14 API calls to stay under 15/min limit
            if api_call_count >= 14:
                logger.info(f"Rate limit: Processed {i+1}/{len(messages)} emails. Sleeping 60s to respect API limits...")
                time.sleep(60)
                api_call_count = 0
        
        logger.info(f"Found {len(payments)} payment confirmations total")
        return payments
