"""
TWAP (Time-Weighted Average Price) Strategy Module
Splits large orders into smaller chunks executed over time
"""

import argparse
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from math import floor

from api_client import api_client
from config import validator, config
from logger import logger


class TWAPExecutor:
    """
    TWAP (Time-Weighted Average Price) strategy executor
    Splits large orders into smaller equal chunks and executes them at regular intervals
    """
    
    def __init__(self):
        self.client = api_client
        self.executed_orders: List[Dict[str, Any]] = []
    
    def validate_twap_params(self, symbol: str, side: str, total_quantity: float,
                           intervals: int, duration_minutes: int) -> bool:
        """
        Validate TWAP parameters
        
        Args:
            symbol: Trading symbol
            side: Order side
            total_quantity: Total quantity to execute
            intervals: Number of intervals to split into
            duration_minutes: Total duration in minutes
            
        Returns:
            True if valid, False otherwise
        """
        if not validator.validate_symbol(symbol):
            logger.log_validation_error('SYMBOL', f'Invalid symbol: {symbol}')
            return False
        
        if not validator.validate_side(side):
            logger.log_validation_error('SIDE', f'Invalid side: {side}')
            return False
        
        if not validator.validate_quantity(total_quantity):
            logger.log_validation_error('TOTAL_QUANTITY', f'Invalid total quantity: {total_quantity}')
            return False
        
        if intervals < 2:
            logger.log_validation_error('INTERVALS', f'Intervals must be at least 2, got: {intervals}')
            return False
        
        if duration_minutes < intervals:
            logger.log_validation_error(
                'DURATION',
                f'Duration ({duration_minutes} min) must be >= intervals ({intervals})'
            )
            return False
        
        # Check minimum interval time
        interval_seconds = (duration_minutes * 60) / intervals
        if interval_seconds < config.TWAP_MIN_INTERVAL_SECONDS:
            logger.log_validation_error(
                'INTERVAL_TIME',
                f'Time between orders ({interval_seconds}s) is less than minimum ({config.TWAP_MIN_INTERVAL_SECONDS}s)'
            )
            return False
        
        return True
    
    def calculate_order_sizes(self, total_quantity: float, intervals: int,
                            precision: int = 8) -> List[float]:
        """
        Calculate order sizes for each interval
        
        Args:
            total_quantity: Total quantity to split
            intervals: Number of intervals
            precision: Decimal precision for rounding
            
        Returns:
            List of order sizes
        """
        base_size = total_quantity / intervals
        sizes = []
        remaining = total_quantity
        
        for i in range(intervals - 1):
            size = round(base_size, precision)
            sizes.append(size)
            remaining -= size
        
        # Last order gets the remaining amount to avoid rounding errors
        sizes.append(round(remaining, precision))
        
        logger.debug(f"Calculated TWAP order sizes: {sizes}, Total: {sum(sizes)}")
        return sizes
    
    def execute_twap_market(self, symbol: str, side: str, total_quantity: float,
                           intervals: int, duration_minutes: int,
                           position_side: str = 'BOTH',
                           dry_run: bool = False) -> List[Dict[str, Any]]:
        """
        Execute TWAP strategy using market orders
        
        Args:
            symbol: Trading symbol
            side: BUY or SELL
            total_quantity: Total quantity to execute
            intervals: Number of intervals to split into
            duration_minutes: Total duration in minutes
            position_side: Position side (BOTH, LONG, SHORT)
            dry_run: If True, simulate without placing real orders
            
        Returns:
            List of executed order responses
        """
        # Validate parameters
        if not self.validate_twap_params(symbol, side, total_quantity, intervals, duration_minutes):
            return []
        
        # Calculate interval timing
        interval_seconds = (duration_minutes * 60) / intervals
        
        # Calculate order sizes
        order_sizes = self.calculate_order_sizes(total_quantity, intervals)
        
        # Log strategy execution
        logger.log_strategy_execution(
            strategy_name='TWAP_MARKET',
            symbol=symbol,
            parameters={
                'side': side,
                'total_quantity': total_quantity,
                'intervals': intervals,
                'duration_minutes': duration_minutes,
                'interval_seconds': interval_seconds,
                'order_sizes': order_sizes,
                'dry_run': dry_run
            }
        )
        
        results = []
        start_time = datetime.now()
        
        print(f"\n{'='*60}")
        print(f"TWAP Strategy Execution")
        print(f"{'='*60}")
        print(f"Symbol: {symbol}")
        print(f"Side: {side}")
        print(f"Total Quantity: {total_quantity}")
        print(f"Intervals: {intervals}")
        print(f"Duration: {duration_minutes} minutes")
        print(f"Interval: {interval_seconds:.1f} seconds")
        print(f"Order Sizes: {order_sizes}")
        print(f"Dry Run: {dry_run}")
        print(f"{'='*60}\n")
        
        for i, size in enumerate(order_sizes, 1):
            interval_num = i
            scheduled_time = start_time + timedelta(seconds=interval_seconds * (i - 1))
            
            # Wait until scheduled time
            now = datetime.now()
            if now < scheduled_time:
                wait_seconds = (scheduled_time - now).total_seconds()
                print(f"[{now.strftime('%H:%M:%S')}] Interval {interval_num}/{intervals}: "
                      f"Waiting {wait_seconds:.1f}s until next order...")
                time.sleep(wait_seconds)
            
            # Execute order
            execution_time = datetime.now()
            print(f"[{execution_time.strftime('%H:%M:%S')}] Interval {interval_num}/{intervals}: "
                  f"Executing {side} {size} {symbol}")
            
            if dry_run:
                # Simulate order
                result = {
                    'orderId': f'DRY_RUN_{i}',
                    'symbol': symbol,
                    'side': side,
                    'quantity': size,
                    'status': 'SIMULATED',
                    'executionTime': execution_time.isoformat(),
                    'interval': interval_num
                }
                logger.info(f"DRY RUN: Simulated order {i}/{intervals}")
            else:
                # Place real market order
                try:
                    order_params = {
                        'symbol': symbol.upper(),
                        'side': side.upper(),
                        'type': 'MARKET',
                        'quantity': size,
                        'positionSide': position_side
                    }
                    
                    result = self.client.place_order(order_params)
                    result['interval'] = interval_num
                    result['executionTime'] = execution_time.isoformat()
                    
                    logger.log_order_success(
                        order_id=str(result.get('orderId')),
                        order_type=f'TWAP_MARKET_{interval_num}',
                        symbol=symbol,
                        response=result
                    )
                    
                    print(f"  ✓ Order ID: {result.get('orderId')}, Status: {result.get('status')}")
                    
                except Exception as e:
                    logger.log_order_failure(
                        order_type=f'TWAP_MARKET_{interval_num}',
                        symbol=symbol,
                        error=e
                    )
                    print(f"  ✗ Error: {str(e)}")
                    
                    # Continue with remaining orders despite error
                    result = {
                        'error': str(e),
                        'interval': interval_num,
                        'executionTime': execution_time.isoformat()
                    }
            
            results.append(result)
            self.executed_orders.append(result)
        
        # Summary
        end_time = datetime.now()
        total_duration = (end_time - start_time).total_seconds()
        
        print(f"\n{'='*60}")
        print(f"TWAP Execution Complete")
        print(f"{'='*60}")
        print(f"Start Time: {start_time.strftime('%H:%M:%S')}")
        print(f"End Time: {end_time.strftime('%H:%M:%S')}")
        print(f"Total Duration: {total_duration:.1f} seconds")
        print(f"Orders Executed: {len(results)}/{intervals}")
        
        successful = sum(1 for r in results if 'error' not in r and r.get('status') != 'SIMULATED')
        if not dry_run:
            print(f"Successful: {successful}")
            print(f"Failed: {len(results) - successful}")
        print(f"{'='*60}\n")
        
        return results
    
    def execute_twap_limit(self, symbol: str, side: str, total_quantity: float,
                          intervals: int, duration_minutes: int,
                          price_function: str = 'best_bid_ask',
                          position_side: str = 'BOTH',
                          dry_run: bool = False) -> List[Dict[str, Any]]:
        """
        Execute TWAP strategy using limit orders
        
        Args:
            symbol: Trading symbol
            side: BUY or SELL
            total_quantity: Total quantity to execute
            intervals: Number of intervals
            duration_minutes: Total duration in minutes
            price_function: How to determine limit price ('best_bid_ask', 'mid_price', 'mark_price')
            position_side: Position side
            dry_run: Simulate without placing orders
            
        Returns:
            List of executed order responses
        """
        # Similar to market TWAP but uses limit orders
        # Implementation would follow similar pattern with limit price calculation
        logger.warning("TWAP Limit orders not fully implemented in this version")
        return []
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get summary of executed TWAP orders"""
        if not self.executed_orders:
            return {'message': 'No orders executed yet'}
        
        total_qty = sum(float(order.get('quantity', 0)) for order in self.executed_orders)
        successful = sum(1 for order in self.executed_orders if 'error' not in order)
        
        return {
            'total_orders': len(self.executed_orders),
            'successful_orders': successful,
            'failed_orders': len(self.executed_orders) - successful,
            'total_quantity': total_qty,
            'orders': self.executed_orders
        }


def main():
    """CLI entry point for TWAP strategy"""
    parser = argparse.ArgumentParser(
        description='Execute TWAP (Time-Weighted Average Price) strategy on Binance Futures',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Buy 1 BTC split into 10 orders over 30 minutes
  python twap_strategy.py BTCUSDT BUY 1.0 --intervals 10 --duration 30
  
  # Sell 5 ETH split into 5 orders over 15 minutes
  python twap_strategy.py ETHUSDT SELL 5.0 --intervals 5 --duration 15
  
  # Dry run (simulation) mode
  python twap_strategy.py BTCUSDT BUY 0.5 --intervals 4 --duration 8 --dry-run
        """
    )
    
    parser.add_argument('symbol', type=str, help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('side', type=str, choices=['BUY', 'SELL', 'buy', 'sell'],
                       help='Order side (BUY or SELL)')
    parser.add_argument('quantity', type=float, help='Total quantity to execute')
    parser.add_argument('--intervals', type=int, required=True,
                       help='Number of intervals to split order into')
    parser.add_argument('--duration', type=int, required=True,
                       help='Total duration in minutes')
    parser.add_argument('--position-side', type=str, default='BOTH',
                       choices=['BOTH', 'LONG', 'SHORT'],
                       help='Position side (default: BOTH)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Simulate execution without placing real orders')
    
    args = parser.parse_args()
    
    # Initialize executor
    executor = TWAPExecutor()
    
    # Execute TWAP strategy
    try:
        results = executor.execute_twap_market(
            symbol=args.symbol,
            side=args.side.upper(),
            total_quantity=args.quantity,
            intervals=args.intervals,
            duration_minutes=args.duration,
            position_side=args.position_side,
            dry_run=args.dry_run
        )
        
        if results:
            # Show summary
            summary = executor.get_execution_summary()
            return 0
        else:
            print("\n✗ TWAP execution failed. Check logs for details.")
            return 1
            
    except KeyboardInterrupt:
        print("\n\n⚠ TWAP execution interrupted by user")
        summary = executor.get_execution_summary()
        print(f"\nExecuted {summary['successful_orders']}/{summary['total_orders']} orders before interruption")
        return 1
    except Exception as e:
        print(f"\n✗ Error executing TWAP strategy: {str(e)}")
        print("Check bot.log for detailed error information.")
        return 1


if __name__ == '__main__':
    exit(main())
