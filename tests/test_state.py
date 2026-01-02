"""Tests for state management module."""
import unittest
from unittest.mock import patch, mock_open
from datetime import datetime
import json
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from state import StateManager


class TestStateManager(unittest.TestCase):
    """Test cases for StateManager class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_state_file = "test_state.json"
        self.state_manager = StateManager(self.test_state_file)
    
    def tearDown(self):
        """Clean up test files."""
        if os.path.exists(self.test_state_file):
            os.remove(self.test_state_file)
    
    def test_initial_state_empty(self):
        """Test that initial state is empty."""
        last_scan = self.state_manager.get_last_email_scan()
        self.assertIsNone(last_scan)
    
    def test_set_and_get_last_email_scan(self):
        """Test setting and getting last email scan date."""
        test_date = datetime(2026, 1, 1, 12, 0, 0)
        self.state_manager.set_last_email_scan(test_date)
        
        retrieved_date = self.state_manager.get_last_email_scan()
        self.assertEqual(retrieved_date, test_date)
    
    def test_set_and_get_last_qb_check(self):
        """Test setting and getting last QuickBooks check date."""
        test_date = datetime(2026, 1, 2, 14, 30, 0)
        self.state_manager.set_last_qb_check(test_date)
        
        retrieved_date = self.state_manager.get_last_qb_check()
        self.assertEqual(retrieved_date, test_date)
    
    def test_get_with_default(self):
        """Test getting state with default value."""
        default_date = datetime(2025, 12, 1)
        retrieved_date = self.state_manager.get_last_email_scan(default=default_date)
        self.assertEqual(retrieved_date, default_date)
    
    def test_state_persistence(self):
        """Test that state persists across instances."""
        test_date = datetime(2026, 1, 1, 10, 0, 0)
        self.state_manager.set_last_email_scan(test_date)
        
        # Create new instance with same file
        new_manager = StateManager(self.test_state_file)
        retrieved_date = new_manager.get_last_email_scan()
        
        self.assertEqual(retrieved_date, test_date)
    
    def test_reset_state(self):
        """Test resetting state."""
        self.state_manager.set_last_email_scan(datetime.now())
        self.state_manager.set_last_qb_check(datetime.now())
        
        self.state_manager.reset()
        
        self.assertIsNone(self.state_manager.get_last_email_scan())
        self.assertIsNone(self.state_manager.get_last_qb_check())
    
    @patch('builtins.open', side_effect=IOError("File error"))
    def test_load_state_error_handling(self, mock_file):
        """Test error handling when loading state fails."""
        manager = StateManager("nonexistent.json")
        # Should not raise exception, just return empty state
        self.assertEqual(manager.state, {})


if __name__ == '__main__':
    unittest.main()
