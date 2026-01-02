"""State management for tracking last scan dates."""
import json
from datetime import datetime
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)

STATE_FILE = "bill_reminder_state.json"

class StateManager:
    """Manages application state for tracking scan dates."""
    
    def __init__(self, state_file: str = STATE_FILE):
        """Initialize state manager."""
        self.state_file = Path(state_file)
        self.state = self._load_state()
    
    def _load_state(self) -> dict:
        """Load state from file."""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                    # Convert ISO strings back to datetime
                    if 'last_email_scan' in state and state['last_email_scan']:
                        state['last_email_scan'] = datetime.fromisoformat(state['last_email_scan'])
                    if 'last_qb_check' in state and state['last_qb_check']:
                        state['last_qb_check'] = datetime.fromisoformat(state['last_qb_check'])
                    return state
            except Exception as e:
                logger.error(f"Error loading state file: {e}")
                return {}
        return {}
    
    def _save_state(self):
        """Save state to file."""
        try:
            # Convert datetime to ISO strings for JSON serialization
            state_to_save = {}
            for key, value in self.state.items():
                if isinstance(value, datetime):
                    state_to_save[key] = value.isoformat()
                else:
                    state_to_save[key] = value
            
            with open(self.state_file, 'w') as f:
                json.dump(state_to_save, f, indent=2)
            logger.debug(f"State saved to {self.state_file}")
        except Exception as e:
            logger.error(f"Error saving state file: {e}")
    
    def get_last_email_scan(self, default: Optional[datetime] = None) -> Optional[datetime]:
        """
        Get the last email scan date.
        
        Args:
            default: Default date to return if no scan has been recorded
            
        Returns:
            Last scan datetime or default
        """
        return self.state.get('last_email_scan', default)
    
    def set_last_email_scan(self, scan_date: datetime):
        """
        Set the last email scan date.
        
        Args:
            scan_date: Date of the scan
        """
        self.state['last_email_scan'] = scan_date
        self._save_state()
        logger.info(f"Updated last email scan date: {scan_date}")
    
    def get_last_qb_check(self, default: Optional[datetime] = None) -> Optional[datetime]:
        """
        Get the last QuickBooks check date.
        
        Args:
            default: Default date to return if no check has been recorded
            
        Returns:
            Last check datetime or default
        """
        return self.state.get('last_qb_check', default)
    
    def set_last_qb_check(self, check_date: datetime):
        """
        Set the last QuickBooks check date.
        
        Args:
            check_date: Date of the check
        """
        self.state['last_qb_check'] = check_date
        self._save_state()
        logger.info(f"Updated last QuickBooks check date: {check_date}")
    
    def reset(self):
        """Reset all state."""
        self.state = {}
        self._save_state()
        logger.info("State reset")

# Global state manager instance
state_manager = StateManager()
