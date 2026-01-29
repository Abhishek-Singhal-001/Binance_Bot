"""
Binance Futures API Client
Handles authentication, request signing, and API communication
"""

import hmac
import hashlib
import time
import requests
from typing import Dict, Optional, Any
from urllib.parse import urlencode

from config import config
from logger import logger, log_exception


class BinanceAPIClient:
    """
    Client for interacting with Binance Futures API
    Handles authentication, request signing, and error handling
    """
    
    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        """
        Initialize the API client
        
        Args:
            api_key: Binance API key (defaults to config)
            api_secret: Binance API secret (defaults to config)
        """
        self.api_key = api_key or config.API_KEY
        self.api_secret = api_secret or config.API_SECRET
        self.base_url = config.get_base_url()
        self.session = requests.Session()
        self.session.headers.update({
            'X-MBX-APIKEY': self.api_key,
            'Content-Type': 'application/json'
        })
        
        if not config.validate_credentials():
            logger.warning("API credentials not set. Some operations may fail.")
    
    def _generate_signature(self, params: Dict[str, Any]) -> str:
        """
        Generate HMAC SHA256 signature for request
        
        Args:
            params: Request parameters
            
        Returns:
            Signature string
        """
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def _add_signature(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Add timestamp and signature to parameters
        
        Args:
            params: Request parameters
            
        Returns:
            Parameters with timestamp and signature
        """
        params['timestamp'] = int(time.time() * 1000)
        params['signature'] = self._generate_signature(params)
        return params
    
    @log_exception
    def _request(self, method: str, endpoint: str, signed: bool = False, 
                 params: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Make HTTP request to Binance API
        
        Args:
            method: HTTP method (GET, POST, DELETE)
            endpoint: API endpoint
            signed: Whether request requires signature
            params: Request parameters
            
        Returns:
            API response as dictionary
        """
        params = params or {}
        url = f"{self.base_url}{endpoint}"
        
        if signed:
            params = self._add_signature(params)
        
        logger.log_api_call(endpoint, method, params if not signed else {k: v for k, v in params.items() if k not in ['signature', 'timestamp']})
        
        try:
            if method == 'GET':
                response = self.session.get(url, params=params, timeout=config.REQUEST_TIMEOUT)
            elif method == 'POST':
                response = self.session.post(url, params=params, timeout=config.REQUEST_TIMEOUT)
            elif method == 'DELETE':
                response = self.session.delete(url, params=params, timeout=config.REQUEST_TIMEOUT)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_data = e.response.json()
                    logger.error(f"API error response: {error_data}")
                except:
                    logger.error(f"API error response: {e.response.text}")
            raise
    
    def get_exchange_info(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """Get exchange trading rules and symbol information"""
        endpoint = '/fapi/v1/exchangeInfo'
        params = {'symbol': symbol} if symbol else {}
        return self._request('GET', endpoint, signed=False, params=params)
    
    def get_account_info(self) -> Dict[str, Any]:
        """Get account information including balances and positions"""
        endpoint = '/fapi/v2/account'
        return self._request('GET', endpoint, signed=True)
    
    def get_symbol_price(self, symbol: str) -> float:
        """
        Get current price for a symbol
        
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            
        Returns:
            Current price
        """
        endpoint = '/fapi/v1/ticker/price'
        params = {'symbol': symbol}
        response = self._request('GET', endpoint, signed=False, params=params)
        return float(response['price'])
    
    def get_order_book(self, symbol: str, limit: int = 100) -> Dict[str, Any]:
        """Get order book depth"""
        endpoint = '/fapi/v1/depth'
        params = {'symbol': symbol, 'limit': limit}
        return self._request('GET', endpoint, signed=False, params=params)
    
    def get_klines(self, symbol: str, interval: str, limit: int = 100) -> list:
        """Get candlestick data"""
        endpoint = '/fapi/v1/klines'
        params = {'symbol': symbol, 'interval': interval, 'limit': limit}
        return self._request('GET', endpoint, signed=False, params=params)
    
    def change_leverage(self, symbol: str, leverage: int) -> Dict[str, Any]:
        """
        Change leverage for a symbol
        
        Args:
            symbol: Trading symbol
            leverage: Leverage value (1-125)
            
        Returns:
            API response
        """
        endpoint = '/fapi/v1/leverage'
        params = {'symbol': symbol, 'leverage': leverage}
        return self._request('POST', endpoint, signed=True, params=params)
    
    def change_margin_type(self, symbol: str, margin_type: str) -> Dict[str, Any]:
        """
        Change margin type (ISOLATED or CROSSED)
        
        Args:
            symbol: Trading symbol
            margin_type: 'ISOLATED' or 'CROSSED'
            
        Returns:
            API response
        """
        endpoint = '/fapi/v1/marginType'
        params = {'symbol': symbol, 'marginType': margin_type}
        return self._request('POST', endpoint, signed=True, params=params)
    
    def place_order(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Place a new order
        
        Args:
            params: Order parameters
            
        Returns:
            Order response
        """
        endpoint = '/fapi/v1/order'
        return self._request('POST', endpoint, signed=True, params=params)
    
    def cancel_order(self, symbol: str, order_id: Optional[int] = None, 
                     orig_client_order_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Cancel an active order
        
        Args:
            symbol: Trading symbol
            order_id: Order ID
            orig_client_order_id: Client order ID
            
        Returns:
            Cancellation response
        """
        endpoint = '/fapi/v1/order'
        params = {'symbol': symbol}
        
        if order_id:
            params['orderId'] = order_id
        elif orig_client_order_id:
            params['origClientOrderId'] = orig_client_order_id
        else:
            raise ValueError("Either order_id or orig_client_order_id must be provided")
        
        return self._request('DELETE', endpoint, signed=True, params=params)
    
    def cancel_all_orders(self, symbol: str) -> Dict[str, Any]:
        """Cancel all open orders for a symbol"""
        endpoint = '/fapi/v1/allOpenOrders'
        params = {'symbol': symbol}
        return self._request('DELETE', endpoint, signed=True, params=params)
    
    def get_order(self, symbol: str, order_id: Optional[int] = None,
                  orig_client_order_id: Optional[str] = None) -> Dict[str, Any]:
        """Get order status"""
        endpoint = '/fapi/v1/order'
        params = {'symbol': symbol}
        
        if order_id:
            params['orderId'] = order_id
        elif orig_client_order_id:
            params['origClientOrderId'] = orig_client_order_id
        else:
            raise ValueError("Either order_id or orig_client_order_id must be provided")
        
        return self._request('GET', endpoint, signed=True, params=params)
    
    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Get all open orders"""
        endpoint = '/fapi/v1/openOrders'
        params = {'symbol': symbol} if symbol else {}
        return self._request('GET', endpoint, signed=True, params=params)
    
    def get_position_info(self, symbol: Optional[str] = None) -> list:
        """Get current position information"""
        endpoint = '/fapi/v2/positionRisk'
        params = {'symbol': symbol} if symbol else {}
        return self._request('GET', endpoint, signed=True, params=params)


# Global API client instance
api_client = BinanceAPIClient()
