"""Tests for email parser utilities."""
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from utils.email_parser import (
    is_bill_email,
    extract_bill_details,
    clean_email_body,
    is_payment_confirmation_email,
    extract_payment_confirmation_details
)


class TestEmailParser(unittest.TestCase):
    """Test cases for email parsing utilities."""
    
    def test_clean_email_body(self):
        """Test HTML cleaning from email body."""
        html_body = "<p>Your bill is <b>$100.00</b>&nbsp;due on&nbsp;Jan 15</p>"
        cleaned = clean_email_body(html_body)
        
        self.assertNotIn('<p>', cleaned)
        self.assertNotIn('<b>', cleaned)
        self.assertIn('$100.00', cleaned)
        self.assertIn('due on Jan 15', cleaned)
    
    def test_clean_email_body_entities(self):
        """Test HTML entity decoding."""
        body_with_entities = "Amount: &lt;$50&gt; &amp; fees"
        cleaned = clean_email_body(body_with_entities)
        
        self.assertIn('<$50>', cleaned)
        self.assertIn('& fees', cleaned)
    
    @patch('utils.email_parser.genai.GenerativeModel')
    def test_is_bill_email_positive(self, mock_model):
        """Test bill detection returns True for bill emails."""
        mock_instance = MagicMock()
        mock_instance.generate_content.return_value.text = "YES"
        mock_model.return_value = mock_instance
        
        result = is_bill_email(
            "Your Electric Bill is Ready",
            "Your bill for January is $150.00"
        )
        
        self.assertTrue(result)
    
    @patch('utils.email_parser.genai.GenerativeModel')
    def test_is_bill_email_negative(self, mock_model):
        """Test bill detection returns False for non-bill emails."""
        mock_instance = MagicMock()
        mock_instance.generate_content.return_value.text = "NO"
        mock_model.return_value = mock_instance
        
        result = is_bill_email(
            "Newsletter",
            "Check out our latest products"
        )
        
        self.assertFalse(result)
    
    @patch('utils.email_parser.genai.GenerativeModel')
    def test_extract_bill_details(self, mock_model):
        """Test extracting bill details from email."""
        mock_instance = MagicMock()
        mock_instance.generate_content.return_value.text = """
VENDOR: Electric Company
AMOUNT: 150.00
DUE_DATE: 2026-01-15
ACCOUNT_NUMBER: 123456
DESCRIPTION: January electricity bill
"""
        mock_model.return_value = mock_instance
        
        result = extract_bill_details(
            "Your Electric Bill",
            "Amount due: $150.00",
            datetime(2026, 1, 1)
        )
        
        self.assertIsNotNone(result)
        self.assertEqual(result['vendor_name'], 'Electric Company')
        self.assertEqual(result['amount'], 150.00)
        self.assertEqual(result['due_date'], datetime(2026, 1, 15))
        self.assertEqual(result['account_number'], '123456')
    
    @patch('utils.email_parser.genai.GenerativeModel')
    def test_is_payment_confirmation_positive(self, mock_model):
        """Test payment confirmation detection."""
        mock_instance = MagicMock()
        mock_instance.generate_content.return_value.text = "YES"
        mock_model.return_value = mock_instance
        
        result = is_payment_confirmation_email(
            "Payment Confirmation",
            "Your payment of $100 has been processed"
        )
        
        self.assertTrue(result)
    
    @patch('utils.email_parser.genai.GenerativeModel')
    def test_extract_payment_confirmation_details(self, mock_model):
        """Test extracting payment confirmation details."""
        mock_instance = MagicMock()
        mock_instance.generate_content.return_value.text = """
PAYEE: Electric Company
AMOUNT: 150.00
PAYMENT_DATE: 2026-01-10
PAYMENT_METHOD: Bank Account
CONFIRMATION_NUMBER: CONF123456
"""
        mock_model.return_value = mock_instance
        
        result = extract_payment_confirmation_details(
            "Payment Processed",
            "Payment to Electric Company for $150.00",
            datetime(2026, 1, 10)
        )
        
        self.assertIsNotNone(result)
        self.assertEqual(result['payee_name'], 'Electric Company')
        self.assertEqual(result['amount'], 150.00)
        self.assertEqual(result['payment_date'], datetime(2026, 1, 10))
        self.assertEqual(result['confirmation_number'], 'CONF123456')


if __name__ == '__main__':
    unittest.main()
