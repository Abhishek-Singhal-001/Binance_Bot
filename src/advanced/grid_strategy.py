"""
Grid Trading Strategy Module
Automated buy-low/sell-high strategy within a price range
"""

import argparse
from typing import Dict, Any, List, Optional
from decimal import Decimal

from api_client import api_client
from config import validator, config
from logger import logger


class GridTradingExecutor:
    """
    Grid Trading strategy executor
    Places multiple buy and sell orders at predefined intervals within a price range
    """
    
    def __init__(self):
        self.client = api_client
        self.grid_orders: List[Dict[str, Any]] = []
    
    def validate_grid_params(self, symbol: str, lower_price: float, upper_price: float,
                           grid_levels: int, quantity_per_grid: float) -> bool:
        """
        Validate grid trading parameters
        
        Args:
            symbol: Trading symbol
            lower_price: Lower bound of price range
            upper_price: Upper bound of price range
            grid_levels: Number of grid levels
            quantity_per_grid: Quantity for each grid order
            
        Returns:
            True if valid, False otherwise
        """
        if not validator.validate_symbol(symbol):
            logger.log_validation_error('SYMBOL', f'Invalid symbol: {symbol}')
            return False
        
        if not validator.validate_price(lower_price):
            logger.log_validation_error('LOWER_PRICE', f'Invalid lower price: {lower_price}')
            return False
        
        if not validator.validate_price(upper_price):
            logger.log_validation_error('UPPER_PRICE', f'Invalid upper price: {upper_price}')
            return False
        
        if lower_price >= upper_price:
            logger.log_validation_error(
                'PRICE_RANGE',
                f'Lower price ({lower_price}) must be less than upper price ({upper_price})'
            )
            return False
        
        if grid_levels < config.GRID_DEFAULT_LEVELS:
            logger.log_validation_error(
                'GRID_LEVELS',
                f'Grid levels must be at least {config.GRID_DEFAULT_LEVELS}, got: {grid_levels}'
            )
            return False
        
        if not validator.validate_quantity(quantity_per_grid):
            logger.log_validation_error('QUANTITY', f'Invalid quantity per grid: {quantity_per_grid}')
            return False
        
        # Check minimum price difference
        price_step = (upper_price - lower_price) / (grid_levels - 1)
        if price_step / lower_price < config.GRID_MIN_PRICE_DIFF:
            logger.log_validation_error(
                'PRICE_STEP',
                f'Price step too small: {price_step}. Increase range or reduce grid levels.'
            )
            return False
        
        return True
    
    def calculate_grid_prices(self, lower_price: float, upper_price: float,
                            grid_levels: int) -> List[float]:
        """
        Calculate evenly spaced grid prices
        
        Args:
            lower_price: Lower bound
            upper_price: Upper bound
            grid_levels: Number of levels
            
        Returns:
            List of grid prices
        """
        if grid_levels == 1:
            return [(lower_price + upper_price) / 2]
        
        step = (upper_price - lower_price) / (grid_levels - 1)
        prices = [lower_price + (step * i) for i in range(grid_levels)]
        
        logger.debug(f"Calculated grid prices: {prices}")
        return prices
    
    def setup_grid(self, symbol: str, lower_price: float, upper_price: float,
                   grid_levels: int, quantity_per_grid: float,
                   position_side: str = 'BOTH',
                   dry_run: bool = False) -> Dict[str, Any]:
        """
        Set up grid trading orders
        
        Args:
            symbol: Trading symbol
            lower_price: Lower bound of price range
            upper_price: Upper bound of price range
            grid_levels: Number of grid levels
            quantity_per_grid: Quantity for each grid order
            position_side: Position side (BOTH, LONG, SHORT)
            dry_run: If True, simulate without placing real orders
            
        Returns:
            Dictionary containing setup results
        """
        # Validate parameters
        if not self.validate_grid_params(symbol, lower_price, upper_price, 
                                        grid_levels, quantity_per_grid):
            return {'status': 'failed', 'reason': 'validation_error'}
        
        # Get current price
        try:
            current_price = self.client.get_symbol_price(symbol)
        except:
            current_price = (lower_price + upper_price) / 2
            logger.warning(f"Could not fetch current price, using midpoint: {current_price}")
        
        # Calculate grid prices
        grid_prices = self.calculate_grid_prices(lower_price, upper_price, grid_levels)
        
        # Log strategy execution
        logger.log_strategy_execution(
            strategy_name='GRID_TRADING',
            symbol=symbol,
            parameters={
                'lower_price': lower_price,
                'upper_price': upper_price,
                'current_price': current_price,
                'grid_levels': grid_levels,
                'quantity_per_grid': quantity_per_grid,
                'grid_prices': grid_prices,
                'dry_run': dry_run
            }
        )
        
        print(f"\n{'='*70}")
        print(f"Grid Trading Setup")
        print(f"{'='*70}")
        print(f"Symbol: {symbol}")
        print(f"Current Price: ${current_price:,.2f}")
        print(f"Price Range: ${lower_price:,.2f} - ${upper_price:,.2f}")
        print(f"Grid Levels: {grid_levels}")
        print(f"Quantity per Grid: {quantity_per_grid}")
        print(f"Dry Run: {dry_run}")
        print(f"{'='*70}\n")
        
        buy_orders = []
        sell_orders = []
        
        # Place grid orders
        for i, price in enumerate(grid_prices, 1):
            # Determine order type based on price relative to current price
            if price < current_price:
                # Buy orders below current price
                side = 'BUY'
                order_list = buy_orders
            else:
                # Sell orders above current price
                side = 'SELL'
                order_list = sell_orders
            
            print(f"Grid {i}/{grid_levels}: {side} @ ${price:,.2f}")
            
            if dry_run:
                # Simulate order
                order = {
                    'orderId': f'GRID_DRY_{i}',
                    'symbol': symbol,
                    'side': side,
                    'price': price,
                    'quantity': quantity_per_grid,
                    'status': 'SIMULATED',
                    'grid_level': i
                }
                logger.info(f"DRY RUN: Simulated grid order {i}/{grid_levels}")
            else:
                # Place real limit order
                try:
                    order_params = {
                        'symbol': symbol.upper(),
                        'side': side,
                        'type': 'LIMIT',
                        'quantity': quantity_per_grid,
                        'price': price,
                        'timeInForce': 'GTC',
                        'positionSide': position_side
                    }
                    
                    order = self.client.place_order(order_params)
                    order['grid_level'] = i
                    
                    logger.log_order_success(
                        order_id=str(order.get('orderId')),
                        order_type=f'GRID_{side}_{i}',
                        symbol=symbol,
                        response=order
                    )
                    
                    print(f"  ✓ Order ID: {order.get('orderId')}")
                    
                except Exception as e:
                    logger.log_order_failure(
                        order_type=f'GRID_{side}_{i}',
                        symbol=symbol,
                        error=e
                    )
                    print(f"  ✗ Error: {str(e)}")
                    continue
            
            order_list.append(order)
            self.grid_orders.append(order)
        
        # Summary
        print(f"\n{'='*70}")
        print(f"Grid Setup Complete")
        print(f"{'='*70}")
        print(f"Total Orders Placed: {len(self.grid_orders)}")
        print(f"Buy Orders (below current): {len(buy_orders)}")
        print(f"Sell Orders (above current): {len(sell_orders)}")
        print(f"{'='*70}\n")
        
        if not dry_run:
            print("⚠ Important: Monitor and manage grid orders manually.")
            print("   Consider implementing order monitoring to replace filled orders.")
        
        return {
            'status': 'success',
            'symbol': symbol,
            'current_price': current_price,
            'grid_prices': grid_prices,
            'total_orders': len(self.grid_orders),
            'buy_orders': buy_orders,
            'sell_orders': sell_orders,
            'dry_run': dry_run
        }
    
    def cancel_all_grid_orders(self, symbol: str) -> Dict[str, Any]:
        """
        Cancel all grid orders for a symbol
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Cancellation summary
        """
        logger.info(f"Cancelling all grid orders for {symbol}")
        
        try:
            result = self.client.cancel_all_orders(symbol)
            print(f"✓ All grid orders cancelled for {symbol}")
            return result
        except Exception as e:
            logger.error(f"Failed to cancel grid orders: {str(e)}")
            raise
    
    def get_grid_status(self, symbol: str) -> List[Dict[str, Any]]:
        """
        Get status of all grid orders
        
        Args:
            symbol: Trading symbol
            
        Returns:
            List of order statuses
        """
        try:
            open_orders = self.client.get_open_orders(symbol)
            return open_orders
        except Exception as e:
            logger.error(f"Failed to get grid status: {str(e)}")
            return []


def main():
    """CLI entry point for grid trading strategy"""
    parser = argparse.ArgumentParser(
        description='Execute Grid Trading strategy on Binance Futures',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Set up grid between $48000-$52000 with 10 levels, 0.01 BTC each
  python grid_strategy.py BTCUSDT 48000 52000 --levels 10 --quantity 0.01
  
  # Grid for ETH with 7 levels
  python grid_strategy.py ETHUSDT 2800 3200 --levels 7 --quantity 0.5
  
  # Dry run (simulation) mode
  python grid_strategy.py BTCUSDT 48000 52000 --levels 10 --quantity 0.01 --dry-run
  
  # Cancel all grid orders
  python grid_strategy.py BTCUSDT --cancel
        """
    )
    
    parser.add_argument('symbol', type=str, help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('lower_price', type=float, nargs='?',
                       help='Lower bound of price range')
    parser.add_argument('upper_price', type=float, nargs='?',
                       help='Upper bound of price range')
    parser.add_argument('--levels', type=int, default=config.GRID_DEFAULT_LEVELS,
                       help=f'Number of grid levels (default: {config.GRID_DEFAULT_LEVELS})')
    parser.add_argument('--quantity', type=float,
                       help='Quantity for each grid order')
    parser.add_argument('--position-side', type=str, default='BOTH',
                       choices=['BOTH', 'LONG', 'SHORT'],
                       help='Position side (default: BOTH)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Simulate setup without placing real orders')
    parser.add_argument('--cancel', action='store_true',
                       help='Cancel all grid orders for the symbol')
    
    args = parser.parse_args()
    
    # Initialize executor
    executor = GridTradingExecutor()
    
    # Handle cancel operation
    if args.cancel:
        try:
            executor.cancel_all_grid_orders(args.symbol)
            return 0
        except Exception as e:
            print(f"\n✗ Error cancelling orders: {str(e)}")
            return 1
    
    # Validate required arguments
    if not all([args.lower_price, args.upper_price, args.quantity]):
        parser.error("lower_price, upper_price, and --quantity are required when not using --cancel")
    
    # Set up grid
    try:
        result = executor.setup_grid(
            symbol=args.symbol,
            lower_price=args.lower_price,
            upper_price=args.upper_price,
            grid_levels=args.levels,
            quantity_per_grid=args.quantity,
            position_side=args.position_side,
            dry_run=args.dry_run
        )
        
        if result['status'] == 'success':
            return 0
        else:
            print(f"\n✗ Grid setup failed: {result.get('reason', 'Unknown error')}")
            return 1
            
    except Exception as e:
        print(f"\n✗ Error setting up grid: {str(e)}")
        print("Check bot.log for detailed error information.")
        return 1


if __name__ == '__main__':
    exit(main())
