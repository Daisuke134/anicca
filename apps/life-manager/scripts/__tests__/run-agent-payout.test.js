/**
 * @jest-environment node
 *
 * Tests for the life‑manager payout script ensuring that the wallet address is derived from the
 * protected wallet when the environment variable AGENT_WALLET_ADDRESS is not set.
 */

const {
  DEFAULT_WALLET_PATH,
} = require('../run-agent-payout');

const {
  readProtectedWallet,
  runPayout,
  readUsdcBalance,
  ensureMainnetFacilitator,
  main,
} = require('../run-agent-payout');

describe('run-agent-payout main()', () => {
  const mockWallet = {
    address: '0xDEADBEEFDEADBEEFDEADBEEFDEADBEEFDEADBEEF',
    privateKey: '0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
  };

  const mockExecute = jest.fn().mockResolvedValue({ status: 'ok' });
  const mockReadUsdcBalance = jest.fn().mockResolvedValue('1000000');
  const mockEnsureFacilitator = jest.fn().mockResolvedValue({ ok: true, started: false, network: 'eip155:8453' });

  beforeEach(() => {
    jest.clearAllMocks();
  });

  test('uses address from protected wallet when AGENT_WALLET_ADDRESS is unset', async () => {
    // Mock dependencies
    const deps = {
      runPayout: mockExecute,
      readUsdcBalance: mockReadUsdcBalance,
      ensureMainnetFacilitator: mockEnsureFacilitator,
      readProtectedWallet: async () => mockWallet,
    };

    // Empty env, no AGENT_WALLET_ADDRESS
    const env = {};

    await main(['--uid', 'test-uid'], env, deps);

    // The execute function should have been called with the wallet address from the protected wallet
    expect(mockExecute).toHaveBeenCalledTimes(1);
    const calledArgs = mockExecute.mock.calls[0][0];
    expect(calledArgs.walletAddress).toBe(mockWallet.address);
  });

  test('prefers AGENT_WALLET_ADDRESS env var over protected wallet', async () => {
    const deps = {
      runPayout: mockExecute,
      readUsdcBalance: mockReadUsdcBalance,
      ensureMainnetFacilitator: mockEnsureFacilitator,
      readProtectedWallet: async () => mockWallet,
    };

    const env = { AGENT_WALLET_ADDRESS: '0xFEEDBEEFFEEDBEEFFEEDBEEFFEEDBEEFFEEDBEEF' };

    await main(['--uid', 'test-uid'], env, deps);

    const calledArgs = mockExecute.mock.calls[0][0];
    expect(calledArgs.walletAddress).toBe(env.AGENT_WALLET_ADDRESS);
  });
});