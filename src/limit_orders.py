"""
Limit Orders Module
Handles limit buy and sell orders for Binance Futures
"""

import argparse
from typing import Dict, Any, Optional

from api_client import api_client
from config import validator
from logger import logger


class LimitOrderExecutor:
    """
    Executor for limit orders
    Limit orders execute at a specified price or better
    """
    
    def __init__(self):
        self.client = api_client
    
    def validate_order_params(self, symbol: str, side: str, 
                             quantity: float, price: float) -> bool:
        """
        Validate limit order parameters
        
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: Order side (BUY/SELL)
            quantity: Order quantity
            price: Limit price
            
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
        
        if not validator.validate_price(price):
            logger.log_validation_error('PRICE', f'Invalid price: {price}')
            return False
        
        return True
    
    def place_limit_order(self, symbol: str, side: str, quantity: float, price: float,
                         time_in_force: str = 'GTC',
                         position_side: str = 'BOTH',
                         reduce_only: bool = False,
                         post_only: bool = False) -> Optional[Dict[str, Any]]:
        """
        Place a limit order
        
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: BUY or SELL
            quantity: Order quantity
            price: Limit price
            time_in_force: GTC (Good Till Cancel), IOC (Immediate or Cancel), 
                          FOK (Fill or Kill), GTX (Post Only)
            position_side: BOTH, LONG, or SHORT (for hedge mode)
            reduce_only: If true, order will only reduce position
            post_only: If true, order will be maker-only
            
        Returns:
            Order response or None if validation fails
        """
        # Validate parameters
        if not self.validate_order_params(symbol, side, quantity, price):
            return None
        
        # Set time in force for post-only
        if post_only:
            time_in_force = 'GTX'
        
        # Log order placement
        logger.log_order_placement(
            order_type='LIMIT',
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            additional_params={
                'time_in_force': time_in_force,
                'position_side': position_side,
                'reduce_only': reduce_only,
                'post_only': post_only
            }
        )
        
        # Prepare order parameters
        order_params = {
            'symbol': symbol.upper(),
            'side': side.upper(),
            'type': 'LIMIT',
            'quantity': quantity,
            'price': price,
            'timeInForce': time_in_force,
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
                order_type='LIMIT',
                symbol=symbol,
                response=response
            )
            
            return response
            
        except Exception as e:
            # Log failure
            logger.log_order_failure(
                order_type='LIMIT',
                symbol=symbol,
                error=e
            )
            raise
    
    def buy_limit(self, symbol: str, quantity: float, price: float, 
                  **kwargs) -> Optional[Dict[str, Any]]:
        """
        Place a limit buy order
        
        Args:
            symbol: Trading symbol
            quantity: Order quantity
            price: Limit price
            **kwargs: Additional order parameters
            
        Returns:
            Order response
        """
        return self.place_limit_order(symbol, 'BUY', quantity, price, **kwargs)
    
    def sell_limit(self, symbol: str, quantity: float, price: float,
                   **kwargs) -> Optional[Dict[str, Any]]:
        """
        Place a limit sell order
        
        Args:
            symbol: Trading symbol
            quantity: Order quantity
            price: Limit price
            **kwargs: Additional order parameters
            
        Returns:
            Order response
        """
        return self.place_limit_order(symbol, 'SELL', quantity, price, **kwargs)
    
    def cancel_order(self, symbol: str, order_id: Optional[int] = None,
                    client_order_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Cancel a limit order
        
        Args:
            symbol: Trading symbol
            order_id: Order ID
            client_order_id: Client order ID
            
        Returns:
            Cancellation response
        """
        logger.info(f"Cancelling order for {symbol}, order_id={order_id}, client_order_id={client_order_id}")
        
        try:
            response = self.client.cancel_order(
                symbol=symbol,
                order_id=order_id,
                orig_client_order_id=client_order_id
            )
            
            logger.info(f"Order cancelled successfully: {response}")
            return response
            
        except Exception as e:
            logger.error(f"Failed to cancel order: {str(e)}")
            raise
    
    def get_order_status(self, symbol: str, order_id: Optional[int] = None,
                        client_order_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get status of a limit order
        
        Args:
            symbol: Trading symbol
            order_id: Order ID
            client_order_id: Client order ID
            
        Returns:
            Order status
        """
        return self.client.get_order(
            symbol=symbol,
            order_id=order_id,
            orig_client_order_id=client_order_id
        )


def main():
    """CLI entry point for limit orders"""
    parser = argparse.ArgumentParser(
        description='Place limit orders on Binance Futures',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Buy 0.01 BTC at $50000
  python limit_orders.py BTCUSDT BUY 0.01 50000
  
  # Sell 0.5 ETH at $3000 with GTX (post-only)
  python limit_orders.py ETHUSDT SELL 0.5 3000 --time-in-force GTX
  
  # Buy with reduce-only flag
  python limit_orders.py BTCUSDT BUY 0.01 50000 --reduce-only
  
  # Cancel an order
  python limit_orders.py BTCUSDT --cancel --order-id 12345678
        """
    )
    
    parser.add_argument('symbol', type=str, help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('side', type=str, nargs='?', 
                       choices=['BUY', 'SELL', 'buy', 'sell'],
                       help='Order side (BUY or SELL)')
    parser.add_argument('quantity', type=float, nargs='?', help='Order quantity')
    parser.add_argument('price', type=float, nargs='?', help='Limit price')
    parser.add_argument('--time-in-force', type=str, default='GTC',
                       choices=['GTC', 'IOC', 'FOK', 'GTX'],
                       help='Time in force (default: GTC)')
    parser.add_argument('--position-side', type=str, default='BOTH',
                       choices=['BOTH', 'LONG', 'SHORT'],
                       help='Position side for hedge mode (default: BOTH)')
    parser.add_argument('--reduce-only', action='store_true',
                       help='Only reduce existing position')
    parser.add_argument('--post-only', action='store_true',
                       help='Maker-only order (same as GTX)')
    parser.add_argument('--cancel', action='store_true',
                       help='Cancel an order instead of placing')
    parser.add_argument('--order-id', type=int, help='Order ID for cancellation')
    parser.add_argument('--client-order-id', type=str, 
                       help='Client order ID for cancellation')
    
    args = parser.parse_args()
    
    # Initialize executor
    executor = LimitOrderExecutor()
    
    # Handle cancel operation
    if args.cancel:
        if not args.order_id and not args.client_order_id:
            print("Error: Either --order-id or --client-order-id must be provided for cancellation")
            return 1
        
        try:
            result = executor.cancel_order(
                symbol=args.symbol,
                order_id=args.order_id,
                client_order_id=args.client_order_id
            )
            print(f"\n✓ Order cancelled successfully!")
            print(f"Order ID: {result.get('orderId')}")
            print(f"Symbol: {result.get('symbol')}")
            return 0
        except Exception as e:
            print(f"\n✗ Error cancelling order: {str(e)}")
            return 1
    
    # Validate required arguments for placing order
    if not all([args.side, args.quantity, args.price]):
        parser.error("side, quantity, and price are required when not using --cancel")
    
    # Place order
    try:
        result = executor.place_limit_order(
            symbol=args.symbol,
            side=args.side.upper(),
            quantity=args.quantity,
            price=args.price,
            time_in_force=args.time_in_force,
            position_side=args.position_side,
            reduce_only=args.reduce_only,
            post_only=args.post_only
        )
        
        if result:
            print(f"\n✓ Limit order placed successfully!")
            print(f"Order ID: {result.get('orderId')}")
            print(f"Symbol: {result.get('symbol')}")
            print(f"Side: {result.get('side')}")
            print(f"Quantity: {result.get('origQty')}")
            print(f"Price: {result.get('price')}")
            print(f"Status: {result.get('status')}")
            print(f"Time in Force: {result.get('timeInForce')}")
        else:
            print("\n✗ Order validation failed. Check logs for details.")
            
    except Exception as e:
        print(f"\n✗ Error placing order: {str(e)}")
        print("Check bot.log for detailed error information.")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
