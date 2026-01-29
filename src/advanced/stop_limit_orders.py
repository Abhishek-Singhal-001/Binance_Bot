"""
Stop-Limit Orders Module
Handles stop-limit orders that trigger a limit order when a stop price is reached
"""

import argparse
from typing import Dict, Any, Optional

from api_client import api_client
from config import validator
from logger import logger


class StopLimitOrderExecutor:
    """
    Executor for stop-limit orders
    A stop-limit order triggers a limit order when the stop price is reached
    """
    
    def __init__(self):
        self.client = api_client
    
    def validate_order_params(self, symbol: str, side: str, quantity: float,
                             price: float, stop_price: float) -> bool:
        """
        Validate stop-limit order parameters
        
        Args:
            symbol: Trading symbol
            side: Order side (BUY/SELL)
            quantity: Order quantity
            price: Limit price to execute at
            stop_price: Stop price that triggers the order
            
        Returns:
            True if valid, False otherwise
        """
        if not validator.validate_symbol(symbol):
            logger.log_validation_error('SYMBOL', f'Invalid symbol: {symbol}')
            return False
        
        if not validator.validate_side(side):
            logger.log_validation_error('SIDE', f'Invalid side: {side}')
            return False
        
        if not validator.validate_quantity(quantity):
            logger.log_validation_error('QUANTITY', f'Invalid quantity: {quantity}')
            return False
        
        if not validator.validate_price(price):
            logger.log_validation_error('PRICE', f'Invalid limit price: {price}')
            return False
        
        if not validator.validate_price(stop_price):
            logger.log_validation_error('STOP_PRICE', f'Invalid stop price: {stop_price}')
            return False
        
        # Validate stop price logic
        if side.upper() == 'BUY':
            # For buy orders, stop price should be above current price
            # and limit price should be at or above stop price
            if price < stop_price:
                logger.log_validation_error(
                    'PRICE_LOGIC',
                    f'For BUY stop-limit: limit price ({price}) should be >= stop price ({stop_price})'
                )
                return False
        else:  # SELL
            # For sell orders, stop price should be below current price
            # and limit price should be at or below stop price
            if price > stop_price:
                logger.log_validation_error(
                    'PRICE_LOGIC',
                    f'For SELL stop-limit: limit price ({price}) should be <= stop price ({stop_price})'
                )
                return False
        
        return True
    
    def place_stop_limit_order(self, symbol: str, side: str, quantity: float,
                              price: float, stop_price: float,
                              time_in_force: str = 'GTC',
                              position_side: str = 'BOTH',
                              reduce_only: bool = False,
                              working_type: str = 'CONTRACT_PRICE') -> Optional[Dict[str, Any]]:
        """
        Place a stop-limit order
        
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: BUY or SELL
            quantity: Order quantity
            price: Limit price to execute at when triggered
            stop_price: Stop price that triggers the order
            time_in_force: GTC, IOC, FOK, or GTX
            position_side: BOTH, LONG, or SHORT
            reduce_only: If true, order will only reduce position
            working_type: MARK_PRICE or CONTRACT_PRICE (default: CONTRACT_PRICE)
            
        Returns:
            Order response or None if validation fails
        """
        # Validate parameters
        if not self.validate_order_params(symbol, side, quantity, price, stop_price):
            return None
        
        # Log order placement
        logger.log_order_placement(
            order_type='STOP_LIMIT',
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            additional_params={
                'stop_price': stop_price,
                'time_in_force': time_in_force,
                'position_side': position_side,
                'reduce_only': reduce_only,
                'working_type': working_type
            }
        )
        
        # Prepare order parameters
        order_params = {
            'symbol': symbol.upper(),
            'side': side.upper(),
            'type': 'STOP',
            'quantity': quantity,
            'price': price,
            'stopPrice': stop_price,
            'timeInForce': time_in_force,
            'positionSide': position_side,
            'workingType': working_type
        }
        
        if reduce_only:
            order_params['reduceOnly'] = 'true'
        
        try:
            # Place the order
            response = self.client.place_order(order_params)
            
            # Log success
            logger.log_order_success(
                order_id=str(response.get('orderId', 'N/A')),
                order_type='STOP_LIMIT',
                symbol=symbol,
                response=response
            )
            
            return response
            
        except Exception as e:
            # Log failure
            logger.log_order_failure(
                order_type='STOP_LIMIT',
                symbol=symbol,
                error=e
            )
            raise
    
    def place_stop_loss(self, symbol: str, quantity: float, stop_price: float,
                       limit_price: Optional[float] = None,
                       **kwargs) -> Optional[Dict[str, Any]]:
        """
        Place a stop-loss order (sell when price drops)
        
        Args:
            symbol: Trading symbol
            quantity: Position size to close
            stop_price: Price that triggers the stop
            limit_price: Limit price (defaults to stop_price * 0.99)
            **kwargs: Additional parameters
            
        Returns:
            Order response
        """
        if limit_price is None:
            limit_price = stop_price * 0.99  # 1% slippage allowance
        
        return self.place_stop_limit_order(
            symbol=symbol,
            side='SELL',
            quantity=quantity,
            price=limit_price,
            stop_price=stop_price,
            reduce_only=True,
            **kwargs
        )
    
    def place_stop_buy(self, symbol: str, quantity: float, stop_price: float,
                      limit_price: Optional[float] = None,
                      **kwargs) -> Optional[Dict[str, Any]]:
        """
        Place a stop-buy order (buy when price rises)
        
        Args:
            symbol: Trading symbol
            quantity: Order size
            stop_price: Price that triggers the stop
            limit_price: Limit price (defaults to stop_price * 1.01)
            **kwargs: Additional parameters
            
        Returns:
            Order response
        """
        if limit_price is None:
            limit_price = stop_price * 1.01  # 1% slippage allowance
        
        return self.place_stop_limit_order(
            symbol=symbol,
            side='BUY',
            quantity=quantity,
            price=limit_price,
            stop_price=stop_price,
            **kwargs
        )


def main():
    """CLI entry point for stop-limit orders"""
    parser = argparse.ArgumentParser(
        description='Place stop-limit orders on Binance Futures',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Place a stop-loss at $49000, limit at $48900
  python stop_limit_orders.py BTCUSDT SELL 0.01 48900 49000
  
  # Place a stop-buy at $51000, limit at $51100
  python stop_limit_orders.py BTCUSDT BUY 0.01 51100 51000
  
  # Use mark price instead of contract price
  python stop_limit_orders.py ETHUSDT SELL 0.5 2900 3000 --working-type MARK_PRICE
  
  # Reduce-only stop-loss
  python stop_limit_orders.py BTCUSDT SELL 0.01 48900 49000 --reduce-only
        """
    )
    
    parser.add_argument('symbol', type=str, help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('side', type=str, choices=['BUY', 'SELL', 'buy', 'sell'],
                       help='Order side (BUY or SELL)')
    parser.add_argument('quantity', type=float, help='Order quantity')
    parser.add_argument('price', type=float, help='Limit price to execute at')
    parser.add_argument('stop_price', type=float, help='Stop price that triggers the order')
    parser.add_argument('--time-in-force', type=str, default='GTC',
                       choices=['GTC', 'IOC', 'FOK', 'GTX'],
                       help='Time in force (default: GTC)')
    parser.add_argument('--position-side', type=str, default='BOTH',
                       choices=['BOTH', 'LONG', 'SHORT'],
                       help='Position side (default: BOTH)')
    parser.add_argument('--reduce-only', action='store_true',
                       help='Only reduce existing position')
    parser.add_argument('--working-type', type=str, default='CONTRACT_PRICE',
                       choices=['CONTRACT_PRICE', 'MARK_PRICE'],
                       help='Price type for trigger (default: CONTRACT_PRICE)')
    
    args = parser.parse_args()
    
    # Initialize executor
    executor = StopLimitOrderExecutor()
    
    # Place order
    try:
        result = executor.place_stop_limit_order(
            symbol=args.symbol,
            side=args.side.upper(),
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.time_in_force,
            position_side=args.position_side,
            reduce_only=args.reduce_only,
            working_type=args.working_type
        )
        
        if result:
            print(f"\n✓ Stop-limit order placed successfully!")
            print(f"Order ID: {result.get('orderId')}")
            print(f"Symbol: {result.get('symbol')}")
            print(f"Side: {result.get('side')}")
            print(f"Quantity: {result.get('origQty')}")
            print(f"Stop Price: {result.get('stopPrice')}")
            print(f"Limit Price: {result.get('price')}")
            print(f"Status: {result.get('status')}")
            print(f"Working Type: {result.get('workingType', 'CONTRACT_PRICE')}")
        else:
            print("\n✗ Order validation failed. Check logs for details.")
            
    except Exception as e:
        print(f"\n✗ Error placing order: {str(e)}")
        print("Check bot.log for detailed error information.")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
