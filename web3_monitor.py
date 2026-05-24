#!/usr/bin/env python3
"""
Web3 Transaction & Wallet Monitor
=================================

A high-performance Python script for monitoring Ethereum wallet addresses and smart contract
transactions using Web3.py. Tracks specific wallet addresses for incoming/outgoing transactions
and monitors ERC-20/ERC-721 Transfer events from specified contracts.

Features:
- Real-time monitoring of wallet address transactions
- ERC-20/ERC-721 Transfer event monitoring
- Configurable polling intervals
- Robust error handling and reconnection logic
- Detailed logging to console and file
- Environment variable configuration for security
- Efficient block processing to minimize RPC calls
- Graceful shutdown handling

Requirements:
- Python 3.8+
- Web3.py
- python-dotenv (for environment variable management)

Author: Your Name
License: MIT
"""

import os
import time
import logging
import signal
import sys
from datetime import datetime
from typing import List, Dict, Set
from web3 import Web3
from web3.middleware import geth_poa_middleware
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("web3_monitor.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Constants
POLL_INTERVAL = int(os.getenv('POLL_INTERVAL', '15'))  # seconds
MAX_RETRIES = int(os.getenv('MAX_RETRIES', '5'))
RETRY_DELAY = int(os.getenv('RETRY_DELAY', '10'))  # seconds

# Configuration from environment variables
NODE_URL = os.getenv('NODE_URL', '')  # Infura, Alchemy, or custom node URL
WALLET_ADDRESSES = os.getenv('WALLET_ADDRESSES', '').split(',') if os.getenv('WALLET_ADDRESSES') else []
CONTRACT_ADDRESSES = os.getenv('CONTRACT_ADDRESSES', '').split(',') if os.getenv('CONTRACT_ADDRESSES') else []
IS_POA_NETWORK = os.getenv('IS_POA_NETWORK', 'false').lower() == 'true'  # For networks like BSC, Polygon

# ERC-20/ERC-721 Transfer event ABI (minimal)
ERC20_TRANSFER_EVENT_ABI = [{
    "anonymous": False,
    "inputs": [
        {
            "indexed": True,
            "name": "from",
            "type": "address"
        },
        {
            "indexed": True,
            "name": "to",
            "type": "address"
        },
        {
            "indexed": False,
            "name": "value",
            "type": "uint256"
        }
    ],
    "name": "Transfer",
    "type": "event"
}]

class Web3Monitor:
    """Main monitoring class for tracking wallet transactions and contract events."""

    def __init__(self):
        """Initialize the Web3 connection and monitoring components."""
        self.w3 = None
        self.last_processed_block = 0
        self.wallet_addresses_set: Set[str] = set()
        self.contract_filters: List = []
        self.is_running = False

        # Validate configuration
        self._validate_config()

        # Initialize Web3 connection
        self._initialize_web3()

        # Set up monitoring filters
        self._setup_filters()

        # Set up signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _validate_config(self) -> None:
        """Validate configuration parameters."""
        if not NODE_URL:
            logger.error("NODE_URL environment variable is not set")
            raise ValueError("NODE_URL must be configured")

        # Normalize and validate addresses
        self.wallet_addresses_set = {
            Web3.to_checksum_address(addr.strip())
            for addr in WALLET_ADDRESSES
            if addr.strip()
        }

        normalized_contracts = []
        for addr in CONTRACT_ADDRESSES:
            if addr.strip():
                try:
                    normalized_contracts.append(Web3.to_checksum_address(addr.strip()))
                except Exception as e:
                    logger.warning(f"Invalid contract address {addr}: {e}")

        self.contract_addresses = normalized_contracts

        logger.info(f"Configured to monitor {len(self.wallet_addresses_set)} wallet addresses")
        logger.info(f"Configured to monitor {len(self.contract_addresses)} contracts")

    def _initialize_web3(self) -> None:
        """Initialize Web3 connection with retry logic."""
        retries = 0
        while retries < MAX_RETRIES:
            try:
                self.w3 = Web3(Web3.HTTPProvider(NODE_URL))

                # Inject POA middleware if needed
                if IS_POA_NETWORK:
                    self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)

                # Test connection
                if self.w3.is_connected():
                    logger.info(f"Successfully connected to Ethereum node at {NODE_URL}")
                    logger.info(f"Chain ID: {self.w3.eth.chain_id}")
                    logger.info(f"Latest block: {self.w3.eth.block_number}")
                    return
                else:
                    raise ConnectionError("Failed to connect to node")

            except Exception as e:
                retries += 1
                logger.error(f"Connection attempt {retries} failed: {e}")
                if retries < MAX_RETRIES:
                    logger.info(f"Retrying in {RETRY_DELAY} seconds...")
                    time.sleep(RETRY_DELAY)
                else:
                    logger.error("Max retries exceeded. Could not establish connection.")
                    raise

    def _setup_filters(self) -> None:
        """Set up filters for blocks and contract events."""
        try:
            # Get latest block to start from
            self.last_processed_block = self.w3.eth.block_number
            logger.info(f"Starting monitoring from block {self.last_processed_block}")

            # Set up block filter for new blocks
            self.block_filter = self.w3.eth.filter('latest')

            # Set up event filters for each contract
            for contract_address in self.contract_addresses:
                try:
                    contract = self.w3.eth.contract(
                        address=contract_address,
                        abi=ERC20_TRANSFER_EVENT_ABI
                    )
                    event_filter = contract.events.Transfer.createFilter(
                        fromBlock='latest'
                    )
                    self.contract_filters.append({
                        'address': contract_address,
                        'filter': event_filter,
                        'contract': contract
                    })
                    logger.info(f"Set up Transfer event filter for contract {contract_address}")
                except Exception as e:
                    logger.error(f"Failed to set up filter for contract {contract_address}: {e}")

        except Exception as e:
            logger.error(f"Failed to set up filters: {e}")
            raise

    def _process_new_block(self, block_number: int) -> None:
        """
        Process a new block for transactions involving watched addresses.

        Args:
            block_number: The block number to process
        """
        try:
            # Get block with full transaction details
            block = self.w3.eth.get_block(block_number, full_transactions=True)
            transactions = block.transactions

            logger.debug(f"Processing block {block_number} with {len(transactions)} transactions")

            for tx in transactions:
                # Check if transaction involves any watched address
                if self._address_in_watchlist(tx['from']) or self._address_in_watchlist(tx['to']):
                    self._log_transaction(tx, block_number)

        except Exception as e:
            logger.error(f"Error processing block {block_number}: {e}")

    def _address_in_watchlist(self, address: str) -> bool:
        """
        Check if an address is in the watchlist (case-insensitive).

        Args:
            address: Ethereum address to check

        Returns:
            True if address is in watchlist, False otherwise
        """
        if not address:
            return False

        try:
            checksum_addr = Web3.to_checksum_address(address)
            return checksum_addr in self.wallet_addresses_set
        except Exception:
            # If address is invalid, it's definitely not in our watchlist
            return False

    def _log_transaction(self, tx: Dict, block_number: int) -> None:
        """
        Log details of a transaction involving watched addresses.

        Args:
            tx: Transaction dictionary from Web3.py
            block_number: Block number containing the transaction
        """
        try:
            # Get transaction receipt for status
            receipt = self.w3.eth.get_transaction_receipt(tx['hash'])
            status = "SUCCESS" if receipt['status'] == 1 else "FAILED"

            # Determine transaction type
            tx_type = "CONTRACT_CREATION" if tx['to'] is None else "CALL"

            logger.info(
                f"WALLET TRANSACTION -- "
                f"Block: {block_number} | "
                f"TxHash: {tx['hash'].hex()} | "
                f"From: {tx['from']} | "
                f"To: {tx['to'] or 'Contract Creation'} | "
                f"Value: {Web3.from_wei(tx['value'], 'ether')} ETH | "
                f"Gas: {tx['gas']} | "
                f"Type: {tx_type} | "
                f"Status: {status}"
            )
        except Exception as e:
            logger.error(f"Error logging transaction {tx['hash'].hex()}: {e}")

    def _process_contract_events(self) -> None:
        """Process new events from all contract filters."""
        for contract_info in self.contract_filters:
            try:
                new_events = contract_info['filter'].get_new_entries()
                for event in new_events:
                    self._process_transfer_event(event, contract_info['address'])
            except Exception as e:
                logger.error(f"Error processing events for contract {contract_info['address']}: {e}")

    def _process_transfer_event(self, event: Dict, contract_address: str) -> None:
        """
        Process an ERC-20/ERC-721 Transfer event.

        Args:
            event: Event dictionary from Web3.py
            contract_address: Address of the contract emitting the event
        """
        try:
            # Extract event parameters
            from_addr = event.args['from']
            to_addr = event.args['to']
            value = event.args['value']

            # For ERC-721, value represents tokenId; for ERC-20, it's amount
            token_id_or_amount = value

            # Get block information
            block_number = event.blockNumber
            tx_hash = event.transactionHash.hex()

            logger.info(
                f"TRANSFER EVENT -- "
                f"Contract: {contract_address} | "
                f"Block: {block_number} | "
                f"TxHash: {tx_hash} | "
                f"From: {from_addr} | "
                f"To: {to_addr} | "
                f"Value/TokenID: {token_id_or_amount}"
            )

            # Additionally check if involved addresses are in our watchlist
            if self._address_in_watchlist(from_addr) or self._address_in_watchlist(to_addr):
                logger.info(
                    f"WALLET INVOLVED IN TRANSFER -- "
                    f"Contract: {contract_address} | "
                    f"TxHash: {tx_hash}"
                )

        except Exception as e:
            logger.error(f"Error processing transfer event: {e}")

    def _signal_handler(self, sig, frame) -> None:
        """Handle shutdown signals gracefully."""
        logger.info("Received shutdown signal. Stopping monitor...")
        self.is_running = False

    def run(self) -> None:
        """Main monitoring loop."""
        logger.info("Starting Web3 Transaction & Wallet Monitor...")
        self.is_running = True

        while self.is_running:
            try:
                # Process new blocks
                new_blocks = self.block_filter.get_new_entries()
                for block_hash in new_blocks:
                    block_number = self.w3.eth.get_block(block_hash).number
                    if block_number > self.last_processed_block:
                        self._process_new_block(block_number)
                        self.last_processed_block = block_number

                # Process contract events
                self._process_contract_events()

                # Sleep until next poll
                time.sleep(POLL_INTERVAL)

            except Exception as e:
                logger.error(f"Error in main monitoring loop: {e}")
                logger.info(f"Retrying in {RETRY_DELAY} seconds...")
                time.sleep(RETRY_DELAY)

        logger.info("Web3 Monitor stopped.")

def main():
    """Entry point for the Web3 Monitor application."""
    try:
        monitor = Web3Monitor()
        monitor.run()
    except KeyboardInterrupt:
        logger.info("Monitor interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()