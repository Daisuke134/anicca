const { main } = require('../run-agent-payout');

describe('run-agent-payout main()', () => {
  test('uses protected wallet address when AGENT_WALLET_ADDRESS env var is missing', async () => {
    const mockExecute = jest.fn().mockResolvedValue({});
    const env = {}; // no AGENT_WALLET_ADDRESS
    const deps = {
      runPayout: mockExecute,
      readProtectedWallet: async () => ({
        address: '0x1111111111111111111111111111111111111111',
        privateKey: '0xdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef',
      }),
      readUsdcBalance: jest.fn(),
      readFinancialCostMinor: jest.fn(),
      fetchImpl: jest.fn(),
    };
    await main(['--uid', 'test-uid'], env, deps);
    expect(mockExecute).toHaveBeenCalledWith(
      expect.objectContaining({ walletAddress: '0x1111111111111111111111111111111111111111' }),
      expect.any(Object)
    );
  });

  test('falls back to DEFAULT_AGENT_WALLET when protected wallet cannot be read', async () => {
    const mockExecute = jest.fn().mockResolvedValue({});
    const env = {}; // no AGENT_WALLET_ADDRESS
    const deps = {
      runPayout: mockExecute,
      readProtectedWallet: async () => { throw new Error('cannot read'); },
      readUsdcBalance: jest.fn(),
      readFinancialCostMinor: jest.fn(),
      fetchImpl: jest.fn(),
    };
    await main(['--uid', 'test-uid'], env, deps);
    // The default address is defined in the module; import it for verification.
    const { DEFAULT_AGENT_WALLET } = require('../run-agent-payout');
    expect(mockExecute).toHaveBeenCalledWith(
      expect.objectContaining({ walletAddress: DEFAULT_AGENT_WALLET }),
      expect.any(Object)
    );
  });
});