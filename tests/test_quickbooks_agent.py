"""Tests for QuickBooks agent."""
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.quickbooks_agent import QuickBooksAgent


class TestQuickBooksAgent(unittest.TestCase):
    """Test cases for QuickBooks agent."""
    
    @patch('agents.quickbooks_agent.config')
    def setUp(self, mock_config):
        """Set up test fixtures."""
        mock_config.quickbooks.company_files = [
            'C:\\Test\\Company1.qbw',
            'C:\\Test\\Company2.qbw'
        ]
        self.agent = QuickBooksAgent()
    
    def test_initialization_with_multiple_files(self):
        """Test agent initializes with multiple company files."""
        self.assertEqual(len(self.agent.company_files), 2)
        self.assertFalse(self.agent.connected)
    
    @patch('agents.quickbooks_agent.win32com.client.Dispatch')
    def test_connect_to_first_file(self, mock_dispatch):
        """Test connecting to first company file by default."""
        mock_qb = MagicMock()
        mock_dispatch.return_value = mock_qb
        
        self.agent.connect()
        
        mock_qb.OpenConnection.assert_called_once()
        mock_qb.BeginSession.assert_called_once_with('C:\\Test\\Company1.qbw', 1)
        self.assertTrue(self.agent.connected)
        self.assertEqual(self.agent.current_file, 'C:\\Test\\Company1.qbw')
    
    @patch('agents.quickbooks_agent.win32com.client.Dispatch')
    def test_connect_to_specific_file(self, mock_dispatch):
        """Test connecting to a specific company file."""
        mock_qb = MagicMock()
        mock_dispatch.return_value = mock_qb
        
        self.agent.connect('C:\\Test\\Company2.qbw')
        
        mock_qb.BeginSession.assert_called_once_with('C:\\Test\\Company2.qbw', 1)
        self.assertEqual(self.agent.current_file, 'C:\\Test\\Company2.qbw')
    
    @patch('agents.quickbooks_agent.win32com.client.Dispatch')
    def test_disconnect(self, mock_dispatch):
        """Test disconnecting from QuickBooks."""
        mock_qb = MagicMock()
        mock_dispatch.return_value = mock_qb
        
        self.agent.connect()
        self.agent.disconnect()
        
        mock_qb.EndSession.assert_called_once()
        mock_qb.CloseConnection.assert_called_once()
        self.assertFalse(self.agent.connected)
    
    @patch.object(QuickBooksAgent, 'find_matching_payment')
    @patch.object(QuickBooksAgent, 'disconnect')
    @patch.object(QuickBooksAgent, 'connect')
    def test_find_matching_payment_all_files(self, mock_connect, mock_disconnect, mock_find):
        """Test searching for payment across all company files."""
        # First file returns None, second file returns payment
        mock_find.side_effect = [None, {'check_number': '1234', 'amount': 100.0}]
        
        result = self.agent.find_matching_payment_all_files(
            vendor_name='Test Vendor',
            amount=100.0,
            due_date=datetime(2026, 1, 15)
        )
        
        self.assertIsNotNone(result)
        payment, company_file = result
        self.assertEqual(payment['check_number'], '1234')
        self.assertEqual(company_file, 'C:\\Test\\Company2.qbw')
        self.assertEqual(mock_connect.call_count, 2)
    
    @patch.object(QuickBooksAgent, 'find_matching_payment')
    @patch.object(QuickBooksAgent, 'disconnect')
    @patch.object(QuickBooksAgent, 'connect')
    def test_find_matching_payment_all_files_not_found(self, mock_connect, mock_disconnect, mock_find):
        """Test when payment is not found in any file."""
        mock_find.return_value = None
        
        result = self.agent.find_matching_payment_all_files(
            vendor_name='Test Vendor',
            amount=100.0,
            due_date=datetime(2026, 1, 15)
        )
        
        self.assertIsNone(result)
        self.assertEqual(mock_connect.call_count, 2)


if __name__ == '__main__':
    unittest.main()
