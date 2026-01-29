# Binance Futures Trading Bot

A professional CLI-based trading bot for Binance USDT-M Futures with support for multiple order types, advanced strategies, and comprehensive logging.

## 📋 Features

### Core Orders (Mandatory)
- ✅ **Market Orders**: Execute immediately at best available price
- ✅ **Limit Orders**: Execute at specified price or better

### Advanced Orders (Bonus)
- ✅ **Stop-Limit Orders**: Trigger limit orders when stop price is reached
- ✅ **OCO (One-Cancels-the-Other)**: Simultaneous take-profit and stop-loss orders
- ✅ **TWAP (Time-Weighted Average Price)**: Split large orders across time intervals
- ✅ **Grid Trading**: Automated buy-low/sell-high within price ranges

### Additional Features
- 🔒 Robust input validation
- 📊 Structured logging with timestamps
- ⚡ Error handling and recovery
- 🔐 Secure API key management
- 📈 Position and risk management
- 🧪 Testnet support for safe testing

## 🏗️ Project Structure

```
binance_bot/
│
├── src/
│   ├── config.py                    # Configuration and validation
│   ├── logger.py                    # Structured logging system
│   ├── api_client.py                # Binance API client
│   ├── market_orders.py             # Market order execution
│   ├── limit_orders.py              # Limit order execution
│   └── advanced/
│       ├── stop_limit_orders.py     # Stop-limit order strategy
│       ├── oco_orders.py            # OCO order strategy
│       ├── twap_strategy.py         # TWAP execution
│       └── grid_strategy.py         # Grid trading strategy
│
├── bot.log                          # Execution logs (auto-generated)
├── README.md                        # This file
└── requirements.txt                 # Python dependencies
```

## 🚀 Setup Instructions

### 1. Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Binance account with Futures trading enabled

### 2. Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/binance-bot.git
cd binance-bot

# Install dependencies
pip install -r requirements.txt
```

### 3. API Configuration

#### Option A: Environment Variables (Recommended)

```bash
# Linux/Mac
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"

# Windows (Command Prompt)
set BINANCE_API_KEY=your_api_key_here
set BINANCE_API_SECRET=your_api_secret_here

# Windows (PowerShell)
$env:BINANCE_API_KEY="your_api_key_here"
$env:BINANCE_API_SECRET="your_api_secret_here"
```

#### Option B: Modify config.py

Edit `src/config.py` and update:
```python
API_KEY: str = 'your_api_key_here'
API_SECRET: str = 'your_api_secret_here'
```

⚠️ **Security Note**: Never commit API keys to version control. Use environment variables in production.

### 4. Getting Binance API Keys

1. Log in to Binance
2. Go to Account → API Management
3. Create a new API key
4. Enable "Enable Futures" permission
5. Save your API Key and Secret Key securely
6. Configure IP whitelist for additional security

### 5. Testnet Configuration

For safe testing, use Binance Futures Testnet:

1. Get testnet API keys from: https://testnet.binancefuture.com/
2. In `src/config.py`, ensure `USE_TESTNET = True`
3. Use testnet credentials in your environment variables

## 📖 Usage Guide

### Market Orders

Execute immediately at the best available price.

```bash
# Buy 0.01 BTC at market price
python src/market_orders.py BTCUSDT BUY 0.01

# Sell 0.5 ETH at market price
python src/market_orders.py ETHUSDT SELL 0.5

# Buy with reduce-only flag (only reduces position)
python src/market_orders.py BTCUSDT BUY 0.01 --reduce-only
```

**Parameters:**
- `symbol`: Trading pair (e.g., BTCUSDT, ETHUSDT)
- `side`: BUY or SELL
- `quantity`: Amount to trade
- `--reduce-only`: (Optional) Only reduce existing position
- `--position-side`: (Optional) BOTH, LONG, or SHORT for hedge mode

### Limit Orders

Execute at a specified price or better.

```bash
# Buy 0.01 BTC at $50,000
python src/limit_orders.py BTCUSDT BUY 0.01 50000

# Sell 0.5 ETH at $3,000 with post-only (maker)
python src/limit_orders.py ETHUSDT SELL 0.5 3000 --time-in-force GTX

# Cancel an order
python src/limit_orders.py BTCUSDT --cancel --order-id 12345678
```

**Parameters:**
- `symbol`: Trading pair
- `side`: BUY or SELL
- `quantity`: Amount to trade
- `price`: Limit price
- `--time-in-force`: GTC (default), IOC, FOK, or GTX
- `--reduce-only`: (Optional) Only reduce position
- `--cancel`: Cancel an order
- `--order-id`: Order ID for cancellation

### Stop-Limit Orders

Trigger a limit order when a stop price is reached.

```bash
# Place stop-loss: trigger at $49,000, execute limit at $48,900
python src/advanced/stop_limit_orders.py BTCUSDT SELL 0.01 48900 49000

# Place stop-buy: trigger at $51,000, execute limit at $51,100
python src/advanced/stop_limit_orders.py BTCUSDT BUY 0.01 51100 51000

# Use mark price instead of contract price
python src/advanced/stop_limit_orders.py ETHUSDT SELL 0.5 2900 3000 --working-type MARK_PRICE
```

**Parameters:**
- `symbol`: Trading pair
- `side`: BUY or SELL
- `quantity`: Amount
- `price`: Limit price to execute at when triggered
- `stop_price`: Price that triggers the order
- `--working-type`: CONTRACT_PRICE (default) or MARK_PRICE
- `--reduce-only`: (Optional) Only reduce position

### OCO Orders

Place take-profit and stop-loss simultaneously.

```bash
# OCO for long position: TP at $52,000, SL at $48,000
python src/advanced/oco_orders.py BTCUSDT 0.01 52000 48000 --position LONG

# OCO for short position: TP at $48,000, SL at $52,000
python src/advanced/oco_orders.py BTCUSDT 0.01 48000 52000 --position SHORT

# With custom stop-limit price
python src/advanced/oco_orders.py ETHUSDT 0.5 3200 2800 --position LONG --stop-limit 2750
```

**Parameters:**
- `symbol`: Trading pair
- `quantity`: Position size to close
- `take_profit`: Take profit price
- `stop_loss`: Stop loss price
- `--position`: Current position (LONG or SHORT) - **Required**
- `--stop-limit`: (Optional) Custom stop limit price

### TWAP Strategy

Split large orders into smaller chunks executed over time.

```bash
# Buy 1 BTC split into 10 orders over 30 minutes
python src/advanced/twap_strategy.py BTCUSDT BUY 1.0 --intervals 10 --duration 30

# Sell 5 ETH split into 5 orders over 15 minutes
python src/advanced/twap_strategy.py ETHUSDT SELL 5.0 --intervals 5 --duration 15

# Dry run (simulation without real orders)
python src/advanced/twap_strategy.py BTCUSDT BUY 0.5 --intervals 4 --duration 8 --dry-run
```

**Parameters:**
- `symbol`: Trading pair
- `side`: BUY or SELL
- `quantity`: Total quantity to execute
- `--intervals`: Number of intervals to split into - **Required**
- `--duration`: Total duration in minutes - **Required**
- `--dry-run`: (Optional) Simulate without placing real orders

### Grid Trading

Automated buy-low/sell-high within a price range.

```bash
# Set up grid between $48,000-$52,000 with 10 levels, 0.01 BTC each
python src/advanced/grid_strategy.py BTCUSDT 48000 52000 --levels 10 --quantity 0.01

# Grid for ETH with 7 levels
python src/advanced/grid_strategy.py ETHUSDT 2800 3200 --levels 7 --quantity 0.5

# Dry run mode
python src/advanced/grid_strategy.py BTCUSDT 48000 52000 --levels 10 --quantity 0.01 --dry-run

# Cancel all grid orders
python src/advanced/grid_strategy.py BTCUSDT --cancel
```

**Parameters:**
- `symbol`: Trading pair
- `lower_price`: Lower bound of price range
- `upper_price`: Upper bound of price range
- `--levels`: Number of grid levels (default: 5)
- `--quantity`: Quantity for each grid order - **Required**
- `--dry-run`: (Optional) Simulate setup
- `--cancel`: Cancel all grid orders

## 📊 Logging

All operations are logged to `bot.log` with:
- Timestamps
- Order details
- Execution results
- Error traces
- API calls

Example log entry:
```
2026-01-29 10:30:45 - BinanceBot - [INFO] - Placing MARKET order: {
  "timestamp": "2026-01-29T10:30:45",
  "action": "ORDER_PLACEMENT",
  "order_type": "MARKET",
  "symbol": "BTCUSDT",
  "side": "BUY",
  "quantity": 0.01
}
```

## ⚠️ Risk Management

### Best Practices

1. **Start with Testnet**: Always test strategies on testnet first
2. **Small Position Sizes**: Start with minimal quantities
3. **Set Stop Losses**: Always use stop-loss orders
4. **Monitor Positions**: Regularly check open orders and positions
5. **API Security**: 
   - Use IP whitelist
   - Restrict API permissions
   - Never share API keys
   - Rotate keys regularly

### Position Limits

Configure in `src/config.py`:
```python
MAX_POSITION_SIZE: float = 1000.0  # Maximum position in USDT
STOP_LOSS_PERCENTAGE: float = 2.0  # Default stop loss %
TAKE_PROFIT_PERCENTAGE: float = 5.0  # Default take profit %
```

## 🐛 Troubleshooting

### Common Issues

#### API Connection Errors
```
Error: Invalid API key or secret
```
**Solution**: Verify API credentials and permissions

#### Insufficient Balance
```
Error: Account has insufficient balance
```
**Solution**: Check account balance and reduce order size

#### Symbol Not Found
```
Error: Invalid symbol
```
**Solution**: Verify symbol format (must end with USDT and be uppercase)

#### Order Validation Failed
```
Error: Price/quantity does not meet minimum requirements
```
**Solution**: Check minimum notional value (usually $5 USDT)

### Debug Mode

Enable detailed logging:
```python
# In src/config.py
LOG_LEVEL: str = 'DEBUG'
```

## 📚 Resources

- **Binance Futures API Documentation**: https://binance-docs.github.io/apidocs/futures/en/
- **Binance Futures Testnet**: https://testnet.binancefuture.com/
- **Support**: Check bot.log for detailed error information

## 🔒 Security Considerations

1. **Never commit API keys** to version control
2. **Use environment variables** for credentials
3. **Enable IP whitelist** on Binance API settings
4. **Limit API permissions** to only what's needed
5. **Monitor API usage** regularly
6. **Use 2FA** on your Binance account

## 📝 License

This project is for educational purposes. Use at your own risk.

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## ⚠️ Disclaimer

This software is for educational purposes only. Trading cryptocurrencies carries significant risk. Never trade with money you cannot afford to lose. The authors are not responsible for any financial losses incurred through the use of this software.

## 📞 Support

For issues and questions:
- Check bot.log for error details
- Review documentation
- Open an issue on GitHub

---

**Happy Trading! 🚀**
