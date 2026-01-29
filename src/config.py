"""
Configuration module for Binance Futures Trading Bot
Handles API credentials, trading parameters, and system settings
"""

import os
from typing import Dict, Optional
from dataclasses import dataclass
import logging

@dataclass
class BinanceConfig:
    """Configuration class for Binance API credentials and settings"""
    
    # API Credentials (Use environment variables in production)
    API_KEY: str = os.getenv('BINANCE_API_KEY', '')
    API_SECRET: str = os.getenv('BINANCE_API_SECRET', '')
    
    # API Endpoints
    BASE_URL: str = 'https://fapi.binance.com'
    TESTNET_URL: str = 'https://testnet.binancefuture.com'
    USE_TESTNET: bool = True  # Set to False for production
    
    # Trading Parameters
    DEFAULT_LEVERAGE: int = 10
    MAX_LEVERAGE: int = 125
    MIN_LEVERAGE: int = 1
    
    # Order Parameters
    MIN_NOTIONAL: float = 5.0  # Minimum order value in USDT
    MAX_RETRY_ATTEMPTS: int = 3
    REQUEST_TIMEOUT: int = 10
    
    # Logging Configuration
    LOG_FILE: str = 'bot.log'
    LOG_LEVEL: str = 'INFO'
    LOG_FORMAT: str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    LOG_DATE_FORMAT: str = '%Y-%m-%d %H:%M:%S'
    
    # Risk Management
    MAX_POSITION_SIZE: float = 1000.0  # Maximum position size in USDT
    STOP_LOSS_PERCENTAGE: float = 2.0  # Default stop loss percentage
    TAKE_PROFIT_PERCENTAGE: float = 5.0  # Default take profit percentage
    
    # TWAP Configuration
    TWAP_DEFAULT_INTERVALS: int = 10  # Number of intervals for TWAP
    TWAP_MIN_INTERVAL_SECONDS: int = 60  # Minimum time between TWAP orders
    
    # Grid Trading Configuration
    GRID_DEFAULT_LEVELS: int = 5  # Number of grid levels
    GRID_MIN_PRICE_DIFF: float = 0.01  # Minimum price difference between grids
    
    def get_base_url(self) -> str:
        """Get the appropriate base URL based on testnet setting"""
        return self.TESTNET_URL if self.USE_TESTNET else self.BASE_URL
    
    def validate_credentials(self) -> bool:
        """Validate that API credentials are set"""
        return bool(self.API_KEY and self.API_SECRET)
    
    @staticmethod
    def get_supported_symbols() -> list:
        """Return list of commonly supported symbols"""
        return [
            'BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT', 'DOGEUSDT',
            'XRPUSDT', 'DOTUSDT', 'UNIUSDT', 'LTCUSDT', 'LINKUSDT'
        ]


class ConfigValidator:
    """Validator for configuration parameters"""
    
    @staticmethod
    def validate_symbol(symbol: str) -> bool:
        """Validate trading symbol format"""
        if not symbol or not isinstance(symbol, str):
            return False
        
        # Symbol should end with USDT for USDT-M futures
        if not symbol.endswith('USDT'):
            return False
        
        # Symbol should be uppercase
        if symbol != symbol.upper():
            return False
        
        return True
    
    @staticmethod
    def validate_quantity(quantity: float, min_qty: float = 0.001) -> bool:
        """Validate order quantity"""
        try:
            qty = float(quantity)
            return qty >= min_qty
        except (ValueError, TypeError):
            return False
    
    @staticmethod
    def validate_price(price: float) -> bool:
        """Validate price value"""
        try:
            p = float(price)
            return p > 0
        except (ValueError, TypeError):
            return False
    
    @staticmethod
    def validate_side(side: str) -> bool:
        """Validate order side (BUY/SELL)"""
        return side.upper() in ['BUY', 'SELL']
    
    @staticmethod
    def validate_leverage(leverage: int) -> bool:
        """Validate leverage value"""
        try:
            lev = int(leverage)
            return BinanceConfig.MIN_LEVERAGE <= lev <= BinanceConfig.MAX_LEVERAGE
        except (ValueError, TypeError):
            return False


# Global configuration instance
config = BinanceConfig()
validator = ConfigValidator()
