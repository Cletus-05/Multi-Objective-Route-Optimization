"""
pytest configuration for MORO backend tests.
Sets up the Python path so tests can import `app.*` without installation.
"""
import sys
import os

# Add backend root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
