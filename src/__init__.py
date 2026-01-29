"""
Binance Futures Trading Bot
Advanced trading bot with support for multiple order types and strategies
"""

__version__ = '1.0.0'
__author__ = 'Your Name'
__license__ = 'MIT'

from .config import config, validator
from .logger import logger
from .api_client import api_client

__all__ = ['config', 'validator', 'logger', 'api_client']
