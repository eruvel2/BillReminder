"""Tests for configuration module."""
import unittest
from unittest.mock import patch
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import Config, QuickBooksConfig, NotificationConfig


class TestConfig(unittest.TestCase):
    """Test cases for configuration module."""
    
    @patch.dict(os.environ, {
        'QUICKBOOKS_COMPANY_FILES': 'C:\\Company1.qbw,C:\\Company2.qbw',
        'NOTIFICATION_EMAIL': 'test@example.com'
    })
    def test_quickbooks_multiple_files(self):
        """Test parsing multiple QuickBooks company files."""
        qb_config = QuickBooksConfig()
        
        self.assertEqual(len(qb_config.company_files), 2)
        self.assertEqual(qb_config.company_files[0], 'C:\\Company1.qbw')
        self.assertEqual(qb_config.company_files[1], 'C:\\Company2.qbw')
        self.assertTrue(qb_config.has_multiple_files)
    
    @patch.dict(os.environ, {'QUICKBOOKS_COMPANY_FILES': 'C:\\Company1.qbw'})
    def test_quickbooks_single_file(self):
        """Test parsing single QuickBooks company file."""
        qb_config = QuickBooksConfig()
        
        self.assertEqual(len(qb_config.company_files), 1)
        self.assertFalse(qb_config.has_multiple_files)
    
    @patch.dict(os.environ, {'NOTIFICATION_EMAIL': 'user@example.com'})
    def test_notification_config(self):
        """Test notification configuration."""
        notif_config = NotificationConfig()
        
        self.assertEqual(notif_config.email, 'user@example.com')
    
    @patch.dict(os.environ, {
        'GOOGLE_CLIENT_ID': 'test_id',
        'GOOGLE_CLIENT_SECRET': 'test_secret',
        'GOOGLE_AI_API_KEY': 'test_key',
        'DB_PASSWORD': 'test_pass',
        'QUICKBOOKS_COMPANY_FILES': 'C:\\Test.qbw',
        'NOTIFICATION_EMAIL': 'test@example.com'
    })
    def test_config_validation_success(self):
        """Test configuration validation with all required fields."""
        config = Config()
        errors = config.validate()
        
        # Notification email is optional, so no errors expected
        self.assertEqual(len(errors), 0)
    
    @patch.dict(os.environ, {}, clear=True)
    def test_config_validation_missing_fields(self):
        """Test configuration validation with missing fields."""
        config = Config()
        errors = config.validate()
        
        self.assertGreater(len(errors), 0)
        self.assertTrue(any('GOOGLE_CLIENT_ID' in err for err in errors))


if __name__ == '__main__':
    unittest.main()
