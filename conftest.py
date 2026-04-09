import sys
import os

# Add app/fraud-dashboard to path so 'services.auth' can be imported directly
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "app", "fraud-dashboard"))
