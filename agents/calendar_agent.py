"""Calendar Agent - Manages Google Calendar events for bill reminders."""
from datetime import datetime, timedelta
from typing import List, Optional
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import os
import logging

logger = logging.getLogger(__name__)

SCOPES = ['https://www.googleapis.com/auth/calendar']

class CalendarAgent:
    """Agent for managing Google Calendar events."""
    
    def __init__(self):
        """Initialize the calendar agent."""
        self.service = None
        self.creds = None
    
    def authenticate(self):
        """Authenticate with Google Calendar API."""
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
        
        self.service = build('calendar', 'v3', credentials=self.creds)
        logger.info("Google Calendar authentication successful")
    
    def create_bill_reminder(
        self,
        vendor_name: str,
        amount: float,
        due_date: datetime,
        description: Optional[str] = None
    ) -> Optional[str]:
        """
        Create a calendar event for a bill with 7-day advance notification.
        
        Args:
            vendor_name: Name of the vendor
            amount: Bill amount
            due_date: Bill due date
            description: Optional bill description
            
        Returns:
            Event ID or None if creation failed
        """
        if not self.service:
            self.authenticate()
        
        # Create due date event with 7-day advance notification
        due_date_event_id = self._create_event(
            summary=f"Bill Due: {vendor_name} - ${amount:.2f}",
            description=description or f"Payment due for {vendor_name}",
            start_date=due_date,
            all_day=True,
            reminder_minutes=10080  # 7 days = 10080 minutes
        )
        
        logger.info(f"Created calendar event for {vendor_name} with 7-day notification: {due_date_event_id}")
        
        return due_date_event_id
    
    def _create_event(
        self,
        summary: str,
        description: str,
        start_date: datetime,
        all_day: bool = True,
        reminder_minutes: Optional[int] = None
    ) -> Optional[str]:
        """
        Create a single calendar event.
        
        Args:
            summary: Event title
            description: Event description
            start_date: Event start date
            all_day: Whether this is an all-day event
            reminder_minutes: Minutes before event to send notification (default: 60)
            
        Returns:
            Event ID or None if creation failed
        """
        try:
            # Set default reminder if not specified
            if reminder_minutes is None:
                reminder_minutes = 60
            
            if all_day:
                event = {
                    'summary': summary,
                    'description': description,
                    'start': {
                        'date': start_date.strftime('%Y-%m-%d'),
                        'timeZone': 'America/New_York',
                    },
                    'end': {
                        'date': start_date.strftime('%Y-%m-%d'),
                        'timeZone': 'America/New_York',
                    },
                    'reminders': {
                        'useDefault': False,
                        'overrides': [
                            {'method': 'popup', 'minutes': reminder_minutes},
                        ],
                    },
                }
            else:
                event = {
                    'summary': summary,
                    'description': description,
                    'start': {
                        'dateTime': start_date.isoformat(),
                        'timeZone': 'America/New_York',
                    },
                    'end': {
                        'dateTime': (start_date + timedelta(hours=1)).isoformat(),
                        'timeZone': 'America/New_York',
                    },
                }
            
            created_event = self.service.events().insert(
                calendarId='primary',
                body=event
            ).execute()
            
            return created_event['id']
        
        except HttpError as error:
            logger.error(f"Error creating calendar event: {error}")
            return None
    
    def delete_event(self, event_id: str) -> bool:
        """
        Delete a calendar event.
        
        Args:
            event_id: Google Calendar event ID
            
        Returns:
            True if successful, False otherwise
        """
        if not self.service:
            self.authenticate()
        
        try:
            self.service.events().delete(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            logger.info(f"Deleted calendar event: {event_id}")
            return True
        
        except HttpError as error:
            logger.error(f"Error deleting calendar event {event_id}: {error}")
            return False
    
    def delete_bill_reminder(self, event_id: str) -> bool:
        """
        Delete a bill reminder calendar event.
        
        Args:
            event_id: Event ID to delete
            
        Returns:
            True if successful, False otherwise
        """
        result = self.delete_event(event_id)
        
        if result:
            logger.info(f"Deleted bill reminder calendar event: {event_id}")
        
        return result
    
    def delete_bill_reminders(self, event_ids: List[str]) -> int:
        """
        Delete multiple calendar events (for backward compatibility).
        
        Args:
            event_ids: List of event IDs to delete
            
        Returns:
            Number of successfully deleted events
        """
        deleted_count = 0
        
        for event_id in event_ids:
            if self.delete_event(event_id):
                deleted_count += 1
        
        logger.info(f"Deleted {deleted_count}/{len(event_ids)} calendar events")
        return deleted_count
