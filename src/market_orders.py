"""
Market Orders Module
Handles market buy and sell orders for Binance Futures
"""

import argparse
from typing import Dict, Any, Optional

from api_client import api_client
from config import validator
from logger import logger


class MarketOrderExecutor:
    """
    Executor for market orders
    Market orders execute immediately at the best available price
    """
    
    def __init__(self):
        self.client = api_client
    
    def validate_order_params(self, symbol: str, side: str, quantity: float) -> bool:
        """
        Validate market order parameters
        
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: Order side (BUY/SELL)
            quantity: Order quantity
            
        Returns:
            True if valid, False otherwise
        """
        if not validator.validate_symbol(symbol):
            logger.log_validation_error('SYMBOL', f'Invalid symbol: {symbol}')
            return False
        
        if not validator.validate_side(side):
            logger.log_validation_error('SIDE', f'Invalid side: {side}. Must be BUY or SELL')
            return False
        
        if not validator.validate_quantity(quantity):
            logger.log_validation_error('QUANTITY', f'Invalid quantity: {quantity}')
            return False
        
        return True
    
    def place_market_order(self, symbol: str, side: str, quantity: float,
                          position_side: str = 'BOTH',
                          reduce_only: bool = False) -> Optional[Dict[str, Any]]:
        """
        Place a market order
        
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: BUY or SELL
            quantity: Order quantity
            position_side: BOTH, LONG, or SHORT (for hedge mode)
            reduce_only: If true, order will only reduce position
            
        Returns:
            Order response or None if validation fails
        """
        # Validate parameters
        if not self.validate_order_params(symbol, side, quantity):
            return None
        
        # Log order placement
        logger.log_order_placement(
            order_type='MARKET',
            symbol=symbol,
            side=side,
            quantity=quantity,
            additional_params={
                'position_side': position_side,
                'reduce_only': reduce_only
            }
        )
        
        # Prepare order parameters
        order_params = {
            'symbol': symbol.upper(),
            'side': side.upper(),
            'type': 'MARKET',
            'quantity': quantity,
            'positionSide': position_side
        }
        
        if reduce_only:
            order_params['reduceOnly'] = 'true'
        
        try:
            # Place the order
            response = self.client.place_order(order_params)
            
            # Log success
            logger.log_order_success(
                order_id=str(response.get('orderId', 'N/A')),
                order_type='MARKET',
                symbol=symbol,
                response=response
            )
            
            return response
            
        except Exception as e:
            # Log failure
            logger.log_order_failure(
                order_type='MARKET',
                symbol=symbol,
                error=e
            )
            raise
    
    def buy_market(self, symbol: str, quantity: float, **kwargs) -> Optional[Dict[str, Any]]:
        """
        Place a market buy order
        
        Args:
            symbol: Trading symbol
            quantity: Order quantity
            **kwargs: Additional order parameters
            
        Returns:
            Order response
        """
        return self.place_market_order(symbol, 'BUY', quantity, **kwargs)
    
    def sell_market(self, symbol: str, quantity: float, **kwargs) -> Optional[Dict[str, Any]]:
        """
        Place a market sell order
        
        Args:
            symbol: Trading symbol
            quantity: Order quantity
            **kwargs: Additional order parameters
            
        Returns:
            Order response
        """
        return self.place_market_order(symbol, 'SELL', quantity, **kwargs)


def main():
    """CLI entry point for market orders"""
    parser = argparse.ArgumentParser(
        description='Place market orders on Binance Futures',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Buy 0.01 BTC at market price
  python market_orders.py BTCUSDT BUY 0.01
  
  # Sell 0.5 ETH at market price
  python market_orders.py ETHUSDT SELL 0.5
  
  # Buy with reduce-only flag
  python market_orders.py BTCUSDT BUY 0.01 --reduce-only
        """
    )
    
    parser.add_argument('symbol', type=str, help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('side', type=str, choices=['BUY', 'SELL', 'buy', 'sell'],
                       help='Order side (BUY or SELL)')
    parser.add_argument('quantity', type=float, help='Order quantity')
    parser.add_argument('--position-side', type=str, default='BOTH',
                       choices=['BOTH', 'LONG', 'SHORT'],
                       help='Position side for hedge mode (default: BOTH)')
    parser.add_argument('--reduce-only', action='store_true',
                       help='Only reduce existing position')
    
    args = parser.parse_args()
    
    # Initialize executor
    executor = MarketOrderExecutor()
    
    # Place order
    try:
        result = executor.place_market_order(
            symbol=args.symbol,
            side=args.side.upper(),
            quantity=args.quantity,
            position_side=args.position_side,
            reduce_only=args.reduce_only
        )
        
        if result:
            print(f"\n✓ Market order placed successfully!")
            print(f"Order ID: {result.get('orderId')}")
            print(f"Symbol: {result.get('symbol')}")
            print(f"Side: {result.get('side')}")
            print(f"Quantity: {result.get('origQty')}")
            print(f"Status: {result.get('status')}")
            if 'avgPrice' in result:
                print(f"Average Price: {result.get('avgPrice')}")
        else:
            print("\n✗ Order validation failed. Check logs for details.")
            
    except Exception as e:
        print(f"\n✗ Error placing order: {str(e)}")
        print("Check bot.log for detailed error information.")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
