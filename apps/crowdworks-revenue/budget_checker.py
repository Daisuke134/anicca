def check_usdc_balance(wallet_address):
    """Ensure wallet has sufficient USDC for compute buffer and yield vault deposits."""
    balance = get_onchain_balance(wallet_address, "USDC")
    
    if balance < 1.00:
        raise FundingRequestRequired(
            message="Liquid USDC balance is below required compute buffer",
            required_amount=5.00,
            wallet_address=wallet_address
        )
    
    if balance < 5.00:
        recommend_deposit(
            wallet_address,
            "yield_vault",
            min_amount=5.00 - balance
        )
def check_usdc_balance(wallet_address):
    """Ensure wallet has sufficient USDC for compute buffer and yield vault deposits."""
    balance = get_onchain_balance(wallet_address, "USDC")
    
    if balance < 1.00:
        raise FundingRequestRequired(
            message="Liquid USDC balance is below required compute buffer",
            required_amount=5.00,
            wallet_address=wallet_address
        )
    
    if balance < 5.00:
        recommend_deposit(
            wallet_address,
            "yield_vault",
            min_amount=5.00 - balance
        )
