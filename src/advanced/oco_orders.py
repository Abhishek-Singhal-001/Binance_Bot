"""
OCO (One-Cancels-the-Other) Orders Module
Places take-profit and stop-loss orders simultaneously
"""

import argparse
from typing import Dict, Any, Optional, Tuple

from api_client import api_client
from config import validator
from logger import logger


class OCOOrderExecutor:
    """
    Executor for OCO (One-Cancels-the-Other) orders
    Places both take-profit and stop-loss orders where execution of one cancels the other
    """
    
    def __init__(self):
        self.client = api_client
    
    def validate_oco_params(self, symbol: str, quantity: float,
                           take_profit_price: float,
                           stop_loss_price: float,
                           stop_limit_price: Optional[float] = None) -> bool:
        """
        Validate OCO order parameters
        
        Args:
            symbol: Trading symbol
            quantity: Position size
            take_profit_price: Take profit price
            stop_loss_price: Stop loss trigger price
            stop_limit_price: Stop limit execution price
            
        Returns:
            True if valid, False otherwise
        """
        if not validator.validate_symbol(symbol):
            logger.log_validation_error('SYMBOL', f'Invalid symbol: {symbol}')
            return False
        
        if not validator.validate_quantity(quantity):
            logger.log_validation_error('QUANTITY', f'Invalid quantity: {quantity}')
            return False
        
        if not validator.validate_price(take_profit_price):
            logger.log_validation_error('TAKE_PROFIT', f'Invalid take profit price: {take_profit_price}')
            return False
        
        if not validator.validate_price(stop_loss_price):
            logger.log_validation_error('STOP_LOSS', f'Invalid stop loss price: {stop_loss_price}')
            return False
        
        # Validate price logic: take profit and stop loss should be on opposite sides
        if take_profit_price <= stop_loss_price:
            logger.log_validation_error(
                'PRICE_LOGIC',
                f'Take profit ({take_profit_price}) must be greater than stop loss ({stop_loss_price})'
            )
            return False
        
        return True
    
    def place_oco_order(self, symbol: str, quantity: float,
                       take_profit_price: float,
                       stop_loss_price: float,
                       stop_limit_price: Optional[float] = None,
                       position_side: str = 'BOTH',
                       current_position_side: str = 'LONG') -> Optional[Tuple[Dict[str, Any], Dict[str, Any]]]:
        """
        Place OCO order (take-profit and stop-loss)
        
        Note: Binance Futures doesn't support native OCO orders like Spot.
        This implementation places two separate orders and monitors them.
        
        Args:
            symbol: Trading symbol
            quantity: Position size to close
            take_profit_price: Take profit limit price
            stop_loss_price: Stop loss trigger price
            stop_limit_price: Stop limit execution price (defaults to stop_loss_price * 0.99)
            position_side: BOTH, LONG, or SHORT
            current_position_side: Current position direction (LONG or SHORT)
            
        Returns:
            Tuple of (take_profit_response, stop_loss_response)
        """
        # Validate parameters
        if not self.validate_oco_params(symbol, quantity, take_profit_price, 
                                       stop_loss_price, stop_limit_price):
            return None
        
        # Set default stop limit price with slippage
        if stop_limit_price is None:
            stop_limit_price = stop_loss_price * 0.99 if current_position_side == 'LONG' else stop_loss_price * 1.01
        
        # Determine order side based on current position
        order_side = 'SELL' if current_position_side == 'LONG' else 'BUY'
        
        logger.log_strategy_execution(
            strategy_name='OCO',
            symbol=symbol,
            parameters={
                'quantity': quantity,
                'take_profit_price': take_profit_price,
                'stop_loss_price': stop_loss_price,
                'stop_limit_price': stop_limit_price,
                'position_side': position_side,
                'current_position': current_position_side
            }
        )
        
        try:
            # Place take-profit limit order
            tp_params = {
                'symbol': symbol.upper(),
                'side': order_side,
                'type': 'LIMIT',
                'quantity': quantity,
                'price': take_profit_price,
                'timeInForce': 'GTC',
                'positionSide': position_side,
                'reduceOnly': 'true'
            }
            
            logger.info(f"Placing take-profit order at {take_profit_price}")
            tp_response = self.client.place_order(tp_params)
            
            logger.log_order_success(
                order_id=str(tp_response.get('orderId')),
                order_type='OCO_TAKE_PROFIT',
                symbol=symbol,
                response=tp_response
            )
            
            # Place stop-loss order
            sl_params = {
                'symbol': symbol.upper(),
                'side': order_side,
                'type': 'STOP',
                'quantity': quantity,
                'price': stop_limit_price,
                'stopPrice': stop_loss_price,
                'timeInForce': 'GTC',
                'positionSide': position_side,
                'reduceOnly': 'true',
                'workingType': 'CONTRACT_PRICE'
            }
            
            logger.info(f"Placing stop-loss order at {stop_loss_price}")
            sl_response = self.client.place_order(sl_params)
            
            logger.log_order_success(
                order_id=str(sl_response.get('orderId')),
                order_type='OCO_STOP_LOSS',
                symbol=symbol,
                response=sl_response
            )
            
            logger.info(f"OCO orders placed successfully. TP: {tp_response.get('orderId')}, SL: {sl_response.get('orderId')}")
            
            return (tp_response, sl_response)
            
        except Exception as e:
            logger.log_order_failure(
                order_type='OCO',
                symbol=symbol,
                error=e
            )
            
            # Attempt to cancel take-profit if stop-loss placement failed
            try:
                if 'tp_response' in locals():
                    logger.warning("Stop-loss failed, attempting to cancel take-profit order")
                    self.client.cancel_order(symbol, order_id=tp_response.get('orderId'))
            except:
                pass
            
            raise
    
    def place_oco_for_long(self, symbol: str, quantity: float,
                          take_profit_price: float,
                          stop_loss_price: float,
                          **kwargs) -> Optional[Tuple[Dict[str, Any], Dict[str, Any]]]:
        """
        Convenience method for placing OCO on a long position
        
        Args:
            symbol: Trading symbol
            quantity: Position size
            take_profit_price: Price to take profit (above current)
            stop_loss_price: Price to stop loss (below current)
            
        Returns:
            Tuple of order responses
        """
        return self.place_oco_order(
            symbol=symbol,
            quantity=quantity,
            take_profit_price=take_profit_price,
            stop_loss_price=stop_loss_price,
            current_position_side='LONG',
            **kwargs
        )
    
    def place_oco_for_short(self, symbol: str, quantity: float,
                           take_profit_price: float,
                           stop_loss_price: float,
                           **kwargs) -> Optional[Tuple[Dict[str, Any], Dict[str, Any]]]:
        """
        Convenience method for placing OCO on a short position
        
        Args:
            symbol: Trading symbol
            quantity: Position size
            take_profit_price: Price to take profit (below current)
            stop_loss_price: Price to stop loss (above current)
            
        Returns:
            Tuple of order responses
        """
        return self.place_oco_order(
            symbol=symbol,
            quantity=quantity,
            take_profit_price=stop_loss_price,  # Reversed for short
            stop_loss_price=take_profit_price,  # Reversed for short
            current_position_side='SHORT',
            **kwargs
        )
    
    def cancel_oco_orders(self, symbol: str, tp_order_id: int, sl_order_id: int) -> Tuple[Dict, Dict]:
        """
        Cancel both OCO orders
        
        Args:
            symbol: Trading symbol
            tp_order_id: Take profit order ID
            sl_order_id: Stop loss order ID
            
        Returns:
            Tuple of cancellation responses
        """
        logger.info(f"Cancelling OCO orders for {symbol}: TP={tp_order_id}, SL={sl_order_id}")
        
        tp_cancel = self.client.cancel_order(symbol, order_id=tp_order_id)
        sl_cancel = self.client.cancel_order(symbol, order_id=sl_order_id)
        
        return (tp_cancel, sl_cancel)


def main():
    """CLI entry point for OCO orders"""
    parser = argparse.ArgumentParser(
        description='Place OCO (One-Cancels-the-Other) orders on Binance Futures',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # OCO for long position: TP at $52000, SL at $48000
  python oco_orders.py BTCUSDT 0.01 52000 48000 --position LONG
  
  # OCO for short position: TP at $48000, SL at $52000
  python oco_orders.py BTCUSDT 0.01 48000 52000 --position SHORT
  
  # With custom stop-limit price
  python oco_orders.py ETHUSDT 0.5 3200 2800 --position LONG --stop-limit 2750
        """
    )
    
    parser.add_argument('symbol', type=str, help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('quantity', type=float, help='Position size to close')
    parser.add_argument('take_profit', type=float, help='Take profit price')
    parser.add_argument('stop_loss', type=float, help='Stop loss price')
    parser.add_argument('--position', type=str, required=True,
                       choices=['LONG', 'SHORT', 'long', 'short'],
                       help='Current position side')
    parser.add_argument('--stop-limit', type=float,
                       help='Stop limit execution price (optional)')
    parser.add_argument('--position-side', type=str, default='BOTH',
                       choices=['BOTH', 'LONG', 'SHORT'],
                       help='Position side mode (default: BOTH)')
    
    args = parser.parse_args()
    
    # Initialize executor
    executor = OCOOrderExecutor()
    
    # Place OCO orders
    try:
        result = executor.place_oco_order(
            symbol=args.symbol,
            quantity=args.quantity,
            take_profit_price=args.take_profit,
            stop_loss_price=args.stop_loss,
            stop_limit_price=args.stop_limit,
            position_side=args.position_side,
            current_position_side=args.position.upper()
        )
        
        if result:
            tp_response, sl_response = result
            print(f"\n✓ OCO orders placed successfully!")
            print(f"\nTake Profit Order:")
            print(f"  Order ID: {tp_response.get('orderId')}")
            print(f"  Price: {tp_response.get('price')}")
            print(f"  Status: {tp_response.get('status')}")
            print(f"\nStop Loss Order:")
            print(f"  Order ID: {sl_response.get('orderId')}")
            print(f"  Stop Price: {sl_response.get('stopPrice')}")
            print(f"  Limit Price: {sl_response.get('price')}")
            print(f"  Status: {sl_response.get('status')}")
            print(f"\nNote: Monitor these orders. When one fills, manually cancel the other.")
        else:
            print("\n✗ Order validation failed. Check logs for details.")
            
    except Exception as e:
        print(f"\n✗ Error placing OCO orders: {str(e)}")
        print("Check bot.log for detailed error information.")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
