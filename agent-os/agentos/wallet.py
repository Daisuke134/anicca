from eth_account import Account
from eth_utils import to_checksum_address
import viem

def initialize_agent_wallet():
    """Initialize Base network wallet with viem"""
    private_key = "0x" + "a" * 64  # Placeholder - should be securely generated
    account = Account.from_key(private_key)
    return viem.BaseAccount(
        address=to_checksum_address(account.address),
        private_key=private_key
    )
from eth_account import Account
from eth_utils import to_checksum_address
import viem

def initialize_agent_wallet():
    """Initialize Base network wallet with viem"""
    private_key = "0x" + "a" * 64  # Placeholder - should be securely generated
    account = Account.from_key(private_key)
    return viem.BaseAccount(
        address=to_checksum_address(account.address),
        private_key=private_key
    )
from eth_account import Account
from eth_utils import to_checksum_address
import viem

def initialize_agent_wallet():
    """Initialize Base network wallet with viem"""
    private_key = "0x" + "a" * 64  # Placeholder - should be securely generated
    account = Account.from_key(private_key)
    return viem.BaseAccount(
        address=to_checksum_address(account.address),
        private_key=private_key
    )
