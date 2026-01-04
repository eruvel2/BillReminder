"""Pytest configuration and fixtures."""
import sys
import os

# Get the absolute path to the project root (parent of tests directory)
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# Add project root to Python path if not already there
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Print for debugging (will show in test output)
print(f"Test configuration loaded. Project root: {project_root}")
print(f"Python path: {sys.path[:3]}")  # Show first 3 entries
