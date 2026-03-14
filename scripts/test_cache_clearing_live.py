"""Test T-MEMORY-001: Run system and verify cache clearing in logs."""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.core import OntogenSystem
from unittest.mock import patch

def test_cache_clearing_live():
    """Run system for 1 step and check if cache_cleared event appears in logs."""
    
    # Clear old logs
    log_path = "logs/latest.log"
    if os.path.exists(log_path):
        os.remove(log_path)
    
    print("Initializing OntogenSystem...")
    system = OntogenSystem()
    
    # Mock input to provide automatic response
    with patch('builtins.input', return_value='/exit'):
        try:
            # Run one step
            print("Running one step...")
            system.run()
        except SystemExit:
            pass
    
    # Check logs
    print("\nChecking logs for cache_cleared events...")
    if os.path.exists(log_path):
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        if 'cache_cleared' in content:
            print("✅ SUCCESS: cache_cleared event found in logs!")
            print("\nCache clearing events:")
            for line in content.split('\n'):
                if 'cache_cleared' in line or 'cache_clear' in line:
                    print(f"  {line}")
            return True
        else:
            print("❌ FAIL: No cache_cleared events found in logs")
            print("\nSearching for saiga.* events:")
            for line in content.split('\n'):
                if 'saiga.' in line:
                    print(f"  {line[:200]}")
            return False
    else:
        print("❌ FAIL: No log file generated")
        return False

if __name__ == "__main__":
    success = test_cache_clearing_live()
    sys.exit(0 if success else 1)
