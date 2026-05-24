# Web3 Transaction & Wallet Monitor

A high-performance Python script for monitoring Ethereum wallet addresses and smart contract transactions using Web3.py. This production-ready tool tracks specific wallet addresses for incoming/outgoing transactions and monitors ERC-20/ERC-721 Transfer events from specified contracts.

## 🚀 Features

- **Real-time Wallet Monitoring**: Tracks transactions for specific Ethereum wallet addresses
- **ERC-20/ERC-721 Event Tracking**: Monitors Transfer events from specified smart contracts
- **High Performance**: Optimized block processing to minimize RPC calls
- **Robust Error Handling**: Automatic reconnection and retry mechanisms
- **Configurable**: Environment variable based configuration for security
- **Detailed Logging**: Comprehensive console and file logging
- **Graceful Shutdown**: Proper signal handling for clean termination
- **Multi-network Support**: Works with Ethereum mainnet, testnets, and EVM-compatible chains (BSC, Polygon, etc.)

## 📋 Prerequisites

- Python 3.8 or higher
- Web3.py library
- Access to an Ethereum node (Infura, Alchemy, QuickNode, or self-hosted)
- Environment variables configured (see Installation)

## 🛠️ Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/web3-transaction-monitor.git
   cd web3-transaction-monitor
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Create a `.env` file** based on the example below:
   ```env
   NODE_URL=https://mainnet.infura.io/v3/YOUR_INFURA_PROJECT_ID
   POLL_INTERVAL=15
   MAX_RETRIES=5
   RETRY_DELAY=10
   IS_POA_NETWORK=false
   WALLET_ADDRESSES=0x742d35Cc6634C0532925a3b8D4C0532950532950,0x8ba1f109551bD432803012645Ac136ddd64DBA72
   CONTRACT_ADDRESSES=0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48,0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2
   ```

4. **Configure your environment variables**:
   - `NODE_URL`: Your Ethereum node endpoint (Infura, Alchemy, etc.)
   - `WALLET_ADDRESSES`: Comma-separated list of wallet addresses to monitor
   - `CONTRACT_ADDRESSES`: Comma-separated list of contract addresses to monitor for Transfer events
   - `POLL_INTERVAL`: Seconds between block checks (default: 15)
   - `MAX_RETRIES`: Maximum connection retry attempts (default: 5)
   - `RETRY_DELAY`: Seconds to wait between retries (default: 10)
   - `IS_POA_NETWORK`: Set to `true` for PoA networks like BSC, Polygon (default: false)

## 📦 Dependencies

```
web3>=6.0.0
python-dotenv>=1.0.0
```

Install with:
```bash
pip install web3 python-dotenv
```

Or create a `requirements.txt` file:
```
web3>=6.0.0
python-dotenv>=1.0.0
```

## ▶️ Usage

Run the monitor:
```bash
python web3_monitor.py
```

The script will:
1. Connect to your configured Ethereum node
2. Start monitoring from the latest block
3. Log all transactions involving your watched addresses
4. Log all Transfer events from your watched contracts
5. Continue running until interrupted (Ctrl+C)

## 📊 Sample Output

```
2026-05-24 10:30:15,123 - web3_monitor - INFO - Successfully connected to Ethereum node at https://mainnet.infura.io/v3/...
2026-05-24 10:30:15,124 - web3_monitor - INFO - Chain ID: 1
2026-05-24 10:30:15,124 - web3_monitor - INFO - Latest block: 18500000
2026-05-24 10:30:15,124 - web3_monitor - INFO - Starting monitoring from block 18500000
2026-05-24 10:30:15,124 - web3_monitor - INFO - Configured to monitor 2 wallet addresses
2026-05-24 10:30:15,124 - web3_monitor - INFO - Configured to monitor 2 contracts
2026-05-24 10:30:30,456 - web3_monitor - INFO - WALLET TRANSACTION -- Block: 18500001 | TxHash: 0xabc123... | From: 0x742d35Cc6634C0532925a3b8D4C0532950532950 | To: 0x8ba1f109551bD432803012645Ac136ddd64DBA72 | Value: 1.5 ETH | Gas: 21000 | Type: CALL | Status: SUCCESS
2026-05-24 10:30:45,789 - web3_monitor - INFO - TRANSFER EVENT -- Contract: 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 | Block: 18500002 | TxHash: 0xdef456... | From: 0x1111... | To: 0x2222... | Value/TokenID: 1000000
```

## 🏗️ Architecture

```
web3_monitor.py
├── Web3Monitor Class
│   ├── Initialization & Configuration
│   ├── Web3 Connection Management
│   ├── Filter Setup (Blocks & Contract Events)
│   ├── Transaction Processing
│   ├── Event Processing
│   └── Main Monitoring Loop
├── Logging Configuration
├── Signal Handling (Graceful Shutdown)
└── Environment Variable Management
```

### Key Components

1. **Web3 Connection**: Manages connection to Ethereum node with retry logic
2. **Block Filter**: Watches for new blocks and processes transactions
3. **Contract Filters**: Monitors specific contracts for Transfer events
4. **Address Watchlist**: Efficiently checks if addresses are in monitoring list
5. **Logging System**: Dual output to console and file with timestamps
6. **Signal Handler**: Captures SIGINT/SIGTERM for clean shutdown

## ⚙️ Configuration Options

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `NODE_URL` | Ethereum node endpoint | (required) | `https://mainnet.infura.io/v3/your-key` |
| `WALLET_ADDRESSES` | Comma-separated wallet addresses | (empty) | `0x742d...,0x8ba1...` |
| `CONTRACT_ADDRESSES` | Comma-separated contract addresses | (empty) | `0xA0b8...,0xC02a...` |
| `POLL_INTERVAL` | Seconds between block checks | `15` | `10` |
| `MAX_RETRIES` | Max connection retries | `5` | `3` |
| `RETRY_DELAY` | Seconds between retries | `10` | `5` |
| `IS_POA_NETWORK` | PoA network flag (BSC, Polygon) | `false` | `true` |

## 🔒 Security Notes

- **Never commit your `.env` file** to version control
- Use environment variables for sensitive configuration
- Consider using a secrets manager for production deployments
- The monitor only reads blockchain data - it cannot modify or send transactions
- RPC endpoints should be rate-limited appropriately for your provider

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgements

- [Web3.py](https://web3py.readthedocs.io/) - Ethereum Python library
- [Infura](https://infura.io/) - Ethereum node infrastructure
- [python-dotenv](https://pypi.org/project/python-dotenv/) - Environment variable management

---

**Developed with ❤️ for blockchain developers and security professionals**

*Monitor your digital assets with confidence and precision*
