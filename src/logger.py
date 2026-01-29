"""
Logging utility module for Binance Futures Trading Bot
Provides structured logging with timestamps, error tracking, and execution monitoring
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
import json
import traceback

from config import config


class BotLogger:
    """
    Custom logger class for the trading bot
    Provides structured logging with different levels and formatters
    """
    
    def __init__(self, name: str = 'BinanceBot', log_file: Optional[str] = None):
        """
        Initialize the logger
        
        Args:
            name: Logger name
            log_file: Path to log file (defaults to config.LOG_FILE)
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, config.LOG_LEVEL))
        
        # Prevent duplicate handlers
        if self.logger.handlers:
            self.logger.handlers.clear()
        
        # File handler
        log_path = log_file or config.LOG_FILE
        file_handler = logging.FileHandler(log_path, mode='a', encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # Formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - [%(levelname)s] - %(funcName)s:%(lineno)d - %(message)s',
            datefmt=config.LOG_DATE_FORMAT
        )
        
        simple_formatter = logging.Formatter(
            '%(asctime)s - [%(levelname)s] - %(message)s',
            datefmt=config.LOG_DATE_FORMAT
        )
        
        file_handler.setFormatter(detailed_formatter)
        console_handler.setFormatter(simple_formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def log_order_placement(self, order_type: str, symbol: str, side: str, 
                           quantity: float, price: Optional[float] = None, 
                           additional_params: Optional[Dict] = None):
        """Log order placement with structured data"""
        order_data = {
            'timestamp': datetime.now().isoformat(),
            'action': 'ORDER_PLACEMENT',
            'order_type': order_type,
            'symbol': symbol,
            'side': side,
            'quantity': quantity,
            'price': price,
            'additional_params': additional_params or {}
        }
        
        self.logger.info(f"Placing {order_type} order: {json.dumps(order_data, indent=2)}")
    
    def log_order_success(self, order_id: str, order_type: str, symbol: str, 
                         response: Dict[str, Any]):
        """Log successful order execution"""
        success_data = {
            'timestamp': datetime.now().isoformat(),
            'action': 'ORDER_SUCCESS',
            'order_id': order_id,
            'order_type': order_type,
            'symbol': symbol,
            'response': response
        }
        
        self.logger.info(f"Order executed successfully: {json.dumps(success_data, indent=2)}")
    
    def log_order_failure(self, order_type: str, symbol: str, error: Exception):
        """Log order failure with error details"""
        error_data = {
            'timestamp': datetime.now().isoformat(),
            'action': 'ORDER_FAILURE',
            'order_type': order_type,
            'symbol': symbol,
            'error_type': type(error).__name__,
            'error_message': str(error),
            'traceback': traceback.format_exc()
        }
        
        self.logger.error(f"Order failed: {json.dumps(error_data, indent=2)}")
    
    def log_validation_error(self, validation_type: str, details: str):
        """Log validation errors"""
        validation_data = {
            'timestamp': datetime.now().isoformat(),
            'action': 'VALIDATION_ERROR',
            'validation_type': validation_type,
            'details': details
        }
        
        self.logger.warning(f"Validation error: {json.dumps(validation_data, indent=2)}")
    
    def log_api_call(self, endpoint: str, method: str, params: Optional[Dict] = None):
        """Log API calls"""
        api_data = {
            'timestamp': datetime.now().isoformat(),
            'action': 'API_CALL',
            'endpoint': endpoint,
            'method': method,
            'params': params or {}
        }
        
        self.logger.debug(f"API call: {json.dumps(api_data, indent=2)}")
    
    def log_strategy_execution(self, strategy_name: str, symbol: str, 
                              parameters: Dict[str, Any]):
        """Log strategy execution details"""
        strategy_data = {
            'timestamp': datetime.now().isoformat(),
            'action': 'STRATEGY_EXECUTION',
            'strategy': strategy_name,
            'symbol': symbol,
            'parameters': parameters
        }
        
        self.logger.info(f"Executing strategy: {json.dumps(strategy_data, indent=2)}")
    
    def log_risk_check(self, symbol: str, check_type: str, result: bool, details: str):
        """Log risk management checks"""
        risk_data = {
            'timestamp': datetime.now().isoformat(),
            'action': 'RISK_CHECK',
            'symbol': symbol,
            'check_type': check_type,
            'result': 'PASSED' if result else 'FAILED',
            'details': details
        }
        
        level = logging.INFO if result else logging.WARNING
        self.logger.log(level, f"Risk check: {json.dumps(risk_data, indent=2)}")
    
    def info(self, message: str):
        """Log info message"""
        self.logger.info(message)
    
    def warning(self, message: str):
        """Log warning message"""
        self.logger.warning(message)
    
    def error(self, message: str):
        """Log error message"""
        self.logger.error(message)
    
    def debug(self, message: str):
        """Log debug message"""
        self.logger.debug(message)
    
    def critical(self, message: str):
        """Log critical message"""
        self.logger.critical(message)


# Global logger instance
logger = BotLogger()


def log_exception(func):
    """Decorator to log exceptions in functions"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Exception in {func.__name__}: {str(e)}")
            logger.debug(traceback.format_exc())
            raise
    return wrapper
