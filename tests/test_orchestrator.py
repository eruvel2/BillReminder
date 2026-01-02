"""Tests for orchestrator agent."""
import unittest
from unittest.mock import patch, MagicMock, call
from datetime import datetime
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.orchestrator import BillReminderOrchestrator
from models import Bill, BillStatus, CalendarEvent


class TestBillReminderOrchestrator(unittest.TestCase):
    """Test cases for BillReminderOrchestrator."""
    
    @patch('agents.orchestrator.config')
    @patch('agents.orchestrator.EmailNotifier')
    @patch('agents.orchestrator.QuickBooksAgent')
    @patch('agents.orchestrator.CalendarAgent')
    @patch('agents.orchestrator.EmailAgent')
    def setUp(self, mock_email, mock_calendar, mock_qb, mock_notifier, mock_config):
        """Set up test fixtures."""
        # Mock config to avoid initialization issues
        mock_config.google.ai_api_key = 'test_key'
        self.orchestrator = BillReminderOrchestrator()
    
    @patch('agents.orchestrator.get_db_session')
    def test_process_payment_for_bill(self, mock_session):
        """Test common payment processing method."""
        # Create mock bill
        mock_bill = MagicMock(spec=Bill)
        mock_bill.id = 1
        mock_bill.vendor_name = 'Test Vendor'
        mock_bill.amount = 100.0
        mock_bill.due_date = datetime(2026, 1, 15)
        
        # Create mock session
        mock_db_session = MagicMock()
        mock_session.return_value.__enter__.return_value = mock_db_session
        
        # Mock calendar events
        mock_event = MagicMock(spec=CalendarEvent)
        mock_event.event_id = 'event123'
        mock_db_session.query.return_value.filter_by.return_value.all.return_value = [mock_event]
        
        # Mock calendar agent
        self.orchestrator.calendar_agent.delete_bill_reminders = MagicMock(return_value=1)
        
        # Mock email notifier
        self.orchestrator.email_notifier.send_payment_notification = MagicMock()
        
        # Test payment details
        payment_details = {
            'check_number': '1234',
            'transaction_id': 'TXN123',
            'payee_name': 'Test Vendor',
            'amount': 100.0,
            'check_date': datetime(2026, 1, 10)
        }
        
        # Call the method
        with patch('agents.orchestrator.config') as mock_config:
            mock_config.notification.email = 'test@example.com'
            self.orchestrator._process_payment_for_bill(
                bill=mock_bill,
                payment_details=payment_details,
                session=mock_db_session,
                source='QuickBooks'
            )
        
        # Verify bill status updated
        self.assertEqual(mock_bill.status, BillStatus.PAID)
        
        # Verify calendar events deleted
        self.orchestrator.calendar_agent.delete_bill_reminders.assert_called_once_with(['event123'])
        
        # Verify notification sent
        self.orchestrator.email_notifier.send_payment_notification.assert_called_once()
    
    @patch('agents.orchestrator.state_manager')
    @patch('agents.orchestrator.get_db_session')
    def test_process_new_bills(self, mock_session, mock_state):
        """Test processing new bills from email."""
        # Mock state manager
        mock_state.get_last_email_scan.return_value = datetime(2026, 1, 1)
        
        # Mock email agent
        self.orchestrator.email_agent.scan_for_bills = MagicMock(return_value=[
            {
                'email_id': 'email123',
                'vendor_name': 'Electric Company',
                'amount': 150.0,
                'due_date': datetime(2026, 1, 15),
                'description': 'January bill'
            }
        ])
        
        # Mock calendar agent
        self.orchestrator.calendar_agent.create_bill_reminder = MagicMock(return_value='event123')
        
        # Mock database session
        mock_db_session = MagicMock()
        mock_session.return_value.__enter__.return_value = mock_db_session
        mock_db_session.query.return_value.filter_by.return_value.first.return_value = None
        
        # Call method
        self.orchestrator.process_new_bills()
        
        # Verify email scan called
        self.orchestrator.email_agent.scan_for_bills.assert_called_once()
        
        # Verify calendar event created
        self.orchestrator.calendar_agent.create_bill_reminder.assert_called_once()
        
        # Verify state updated
        mock_state.set_last_email_scan.assert_called_once()
    
    @patch('agents.orchestrator.state_manager')
    @patch('agents.orchestrator.get_db_session')
    def test_check_for_payment_confirmations(self, mock_session, mock_state):
        """Test checking for payment confirmations in email."""
        # Mock state manager
        mock_state.get_last_email_scan.return_value = datetime(2026, 1, 1)
        
        # Mock email agent
        self.orchestrator.email_agent.scan_for_payment_confirmations = MagicMock(return_value=[
            {
                'email_id': 'email456',
                'payee_name': 'Electric Company',
                'amount': 150.0,
                'payment_date': datetime(2026, 1, 10),
                'confirmation_number': 'CONF123'
            }
        ])
        
        # Mock database session with pending bill
        mock_db_session = MagicMock()
        mock_session.return_value.__enter__.return_value = mock_db_session
        
        mock_bill = MagicMock(spec=Bill)
        mock_bill.vendor_name = 'Electric Company'
        mock_bill.amount = 150.0
        mock_bill.due_date = datetime(2026, 1, 15)
        
        mock_db_session.query.return_value.filter_by.return_value.all.return_value = [mock_bill]
        
        # Mock _process_payment_for_bill
        self.orchestrator._process_payment_for_bill = MagicMock()
        
        # Call method
        self.orchestrator.check_for_payment_confirmations()
        
        # Verify payment confirmation scan called
        self.orchestrator.email_agent.scan_for_payment_confirmations.assert_called_once()
        
        # Verify payment processed
        self.orchestrator._process_payment_for_bill.assert_called_once()
        call_args = self.orchestrator._process_payment_for_bill.call_args
        self.assertEqual(call_args[1]['source'], 'Email Confirmation')


if __name__ == '__main__':
    unittest.main()
