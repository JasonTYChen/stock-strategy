import pytest
import sys
import os

# Add the project root to the python path so imports work correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app

@pytest.fixture
def client():
    """Configures the app for testing and returns a test client."""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client
