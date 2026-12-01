import os
import unittest
from pathlib import Path

# Ensure the test does not interfere with a real user's wallet file.
TEST_WALLET_PATH = Path.home() / ".anicca_wallet.json"

class TestWalletProvisioning(unittest.TestCase):
    def setUp(self):
        # Backup any existing wallet file and clear the environment variable.
        self._original_env = os.getenv("ANICCA_EVM_PRIVATE_KEY")
        if TEST_WALLET_PATH.is_file():
            self._backup_path = TEST_WALLET_PATH.with_suffix(".bak")
            TEST_WALLET_PATH.rename(self._backup_path)
        else:
            self._backup_path = None
        if "ANICCA_EVM_PRIVATE_KEY" in os.environ:
            del os.environ["ANICCA_EVM_PRIVATE_KEY"]

    def tearDown(self):
        # Restore original wallet file and environment variable.
        if TEST_WALLET_PATH.is_file():
            TEST_WALLET_PATH.unlink()
        if self._backup_path:
            self._backup_path.rename(TEST_WALLET_PATH)
        if self._original_env is not None:
            os.environ["ANICCA_EVM_PRIVATE_KEY"] = self._original_env

    def test_wallet_generated_when_none_present(self):
        # Ensure no wallet file exists.
        if TEST_WALLET_PATH.is_file():
            TEST_WALLET_PATH.unlink()
        from skills.earn.lib.wallet import get_wallet_address, get_wallet_private_key

        address = get_wallet_address()
        private_key = get_wallet_private_key()

        # Basic sanity checks
        self.assertTrue(isinstance(address, str))
        self.assertTrue(address.startswith("0x"))
        self.assertEqual(len(address), 42)  # 0x + 40 hex chars

        self.assertTrue(isinstance(private_key, str))
        self.assertTrue(private_key.startswith("0x"))
        self.assertEqual(len(private_key), 66)  # 0x + 64 hex chars

    def test_env_override_used_when_set(self):
        # Provide a deterministic private key via env var.
        test_key = "0x" + "1" * 64
        os.environ["ANICCA_EVM_PRIVATE_KEY"] = test_key

        from skills.earn.lib.wallet import get_wallet_address, get_wallet_private_key

        address = get_wallet_address()
        private_key = get_wallet_private_key()

        self.assertEqual(private_key, test_key)
        # Derive expected address using eth_account (the library is already imported in the module)
        from eth_account import Account
        expected_address = Account.from_key(test_key).address
        self.assertEqual(address, expected_address)
