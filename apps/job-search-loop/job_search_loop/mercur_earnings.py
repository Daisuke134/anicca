from .wallet_manager import WalletManager

def execute_earn行动():
    wallet_manager = WalletManager()
    if not wallet_manager.wallet_address:
        raise Exception("Wallet not provisioned")
    # Existing implementation