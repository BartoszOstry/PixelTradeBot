#!/usr/bin/env python3
"""
Test script to verify the symbol format fixes in DataManager
"""

import sys
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def test_data_manager():
    """Test the DataManager symbol conversion functionality"""
    try:
        from data_manager import DataManager
        
        print("=== Testing DataManager Symbol Fixes ===\n")
        
        # Test initialization
        dm = DataManager()
        print("✓ DataManager initialized successfully")
        
        # Test supported symbols format
        symbols = dm.get_supported_symbols()
        print(f"✓ Supported symbols (CCXT format): {symbols}")
        
        # Test symbol mapping
        print("\n=== Testing Symbol Conversion ===")
        
        # Test display to CCXT conversion
        test_display_symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']
        for display_sym in test_display_symbols:
            try:
                ccxt_sym = dm.convert_symbol_to_ccxt(display_sym)
                print(f"✓ {display_sym} -> {ccxt_sym}")
                
                # Test reverse conversion
                converted_back = dm.convert_symbol_to_display(ccxt_sym)
                print(f"✓ {ccxt_sym} -> {converted_back}")
                
            except Exception as e:
                print(f"✗ Error converting {display_sym}: {e}")
        
        # Test validation
        print("\n=== Testing Symbol Validation ===")
        test_symbols = ['BTCUSDT', 'BTC/USDT', 'INVALID']
        for symbol in test_symbols:
            try:
                validated = dm.validate_symbol(symbol)
                print(f"✓ {symbol} validated as: {validated}")
            except Exception as e:
                print(f"✗ {symbol} validation failed: {e}")
        
        print("\n=== Testing Database Parameter Types ===")
        
        from database import DatabaseManager
        db = DatabaseManager()
        
        # Test with integer timestamps (should work now)
        try:
            result = db.get_ohlcv_data('BTCUSDT', '1h', 1234567890000, 1234567900000)
            print("✓ Database accepts integer timestamp parameters")
        except Exception as e:
            print(f"✗ Database timestamp test failed: {e}")
        
        print("\n=== All Tests Completed ===")
        return True
        
    except Exception as e:
        print(f"✗ Critical error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_data_manager()
    sys.exit(0 if success else 1)