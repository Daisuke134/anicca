import pytest
from budget_checker import check_usdc_balance, FundingRequestRequired


def test_missing_usdc_triggers_funding_request():
    """Test that insufficient USDC balance raises funding request."""
    with pytest.raises(FundingRequestRequired) as exc_info:
        check_usdc_balance("0xa3CDd4Ec6b94F01826Aaf90a6d5538A2Aa8C4C21")
    
    assert exc_info.value.required_amount == 5.00
    assert "compute buffer" in exc_info.value.message


def test_low_usdc_triggers_deposit_recommendation():
    """Test that low USDC balance triggers deposit recommendation."""
    with patch("budget_checker.recommend_deposit") as mock_recommend:
        check_usdc_balance("0xa3CDd4Ec6b94F01826Aaf90a6d5538A2Aa8C4C21")
        mock_recommend.assert_called_once_with(
            "0xa3CDd4Ec6b94F01826Aaf90a6d5538A2Aa8C4C21",
            "yield_vault",
            min_amount=4.00  # 5.00 - 1.00
        )