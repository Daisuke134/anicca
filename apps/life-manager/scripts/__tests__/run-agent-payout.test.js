const { promises: fs } = require("node:fs");
const { join } = require("node:path");
const os = require("node:os");
const { generateAgentWallet } = require("../lib/agent-wallet.js");
const { readProtectedWallet } = require("../run-agent-payout.js");

describe("readProtectedWallet", () => {
  const tmpDir = join(os.tmpdir(), `anicca-test-${Date.now()}`);
  const walletPath = join(tmpDir, "wallet.json");

  beforeAll(async () => {
    await fs.mkdir(tmpDir, { recursive: true });
  });

  afterAll(async () => {
    // Cleanup the temporary directory.
    try {
      await fs.rm(tmpDir, { recursive: true, force: true });
    } catch (_) {}
  });

  test("creates a new wallet when none exists", async () => {
    // Ensure the file does not exist.
    await fs.rm(walletPath, { force: true }).catch(() => {});
    const result = await readProtectedWallet(walletPath);
    expect(result).toHaveProperty("address");
    expect(result).toHaveProperty("privateKey");
    // Verify that the address matches the derived address.
    const derived = generateAgentWallet().address; // generate a fresh key for comparison
    // The generated address must correspond to the private key we just read.
    const { address, privateKey } = result;
    const { deriveAddress } = require("../lib/agent-wallet.js");
    expect(deriveAddress(privateKey)).toBe(address);
    // Ensure the file now exists with correct permissions.
    const stat = await fs.stat(walletPath);
    expect((stat.mode & 0o777)).toBe(0o600);
  });

  test("reads an existing valid wallet", async () => {
    const { address, privateKey } = generateAgentWallet();
    await fs.writeFile(walletPath, JSON.stringify({ address, privateKey }, null, 2), {
      mode: 0o600,
      encoding: "utf8",
    });
    const result = await readProtectedWallet(walletPath);
    expect(result).toEqual({ address, privateKey });
  });
});