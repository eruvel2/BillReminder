"""Email notification utilities for sending payment confirmations."""
from typing import Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import base64
import os
import logging

logger = logging.getLogger(__name__)

SCOPES = ['https://www.googleapis.com/auth/gmail.send']

class EmailNotifier:
    """Send email notifications using Gmail API."""
    
    def __init__(self):
        """Initialize email notifier."""
        self.service = None
        self.creds = None
    
    def authenticate(self):
        """Authenticate with Gmail API for sending emails."""
        token_file = 'token.json'
        
        if os.path.exists(token_file):
            self.creds = Credentials.from_authorized_user_file(token_file, SCOPES)
        
        # Refresh or get new credentials
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    'credentials.json', SCOPES)
                self.creds = flow.run_local_server(port=0)
            
            # Save credentials
            with open(token_file, 'w') as token:
                token.write(self.creds.to_json())
        
        self.service = build('gmail', 'v1', credentials=self.creds)
        logger.info("Gmail send authentication successful")
    
    def send_payment_notification(
        self,
        to_email: str,
        vendor_name: str,
        amount: float,
        due_date: datetime,
        check_number: Optional[str] = None,
        check_date: Optional[datetime] = None
    ) -> bool:
        """
        Send email notification that a bill has been paid.
        
        Args:
            to_email: Recipient email address
            vendor_name: Vendor/payee name
            amount: Bill amount
            due_date: Original due date
            check_number: Check number (if available)
            check_date: Date check was written
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self.service:
            self.authenticate()
        
        try:
            # Create email content
            subject = f"Bill Paid: {vendor_name} - ${amount:.2f}"
            
            body = f"""
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
    <h2 style="color: #2e7d32;">✓ Bill Payment Confirmed</h2>
    
    <p>A bill has been marked as paid in your Bill Reminder system.</p>
    
    <div style="background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
        <table style="width: 100%; border-collapse: collapse;">
            <tr>
                <td style="padding: 8px; font-weight: bold; width: 150px;">Vendor:</td>
                <td style="padding: 8px;">{vendor_name}</td>
            </tr>
            <tr>
                <td style="padding: 8px; font-weight: bold;">Amount:</td>
                <td style="padding: 8px;">${amount:.2f}</td>
            </tr>
            <tr>
                <td style="padding: 8px; font-weight: bold;">Original Due Date:</td>
                <td style="padding: 8px;">{due_date.strftime('%B %d, %Y')}</td>
            </tr>
"""
            
            if check_number:
                body += f"""
            <tr>
                <td style="padding: 8px; font-weight: bold;">Check Number:</td>
                <td style="padding: 8px;">{check_number}</td>
            </tr>
"""
            
            if check_date:
                body += f"""
            <tr>
                <td style="padding: 8px; font-weight: bold;">Payment Date:</td>
                <td style="padding: 8px;">{check_date.strftime('%B %d, %Y')}</td>
            </tr>
"""
            
            body += """
        </table>
    </div>
    
    <p style="color: #666; font-size: 14px;">
        Calendar reminders for this bill have been automatically removed.
    </p>
    
    <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
    
    <p style="color: #999; font-size: 12px;">
        This is an automated notification from your Bill Reminder System.
    </p>
</body>
</html>
"""
            
            # Create message
            message = MIMEMultipart('alternative')
            message['To'] = to_email
            message['Subject'] = subject
            
            # Add HTML body
            html_part = MIMEText(body, 'html')
            message.attach(html_part)
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Send via Gmail API
            send_message = {'raw': raw_message}
            self.service.users().messages().send(
                userId='me',
                body=send_message
            ).execute()
            
            logger.info(f"Payment notification sent to {to_email} for {vendor_name}")
            return True
        
        except HttpError as error:
            logger.error(f"Error sending payment notification: {error}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending notification: {e}")
            return False
