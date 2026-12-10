import { describe, it, expect, vi } from 'vitest';
import * as guard from '../loop_guard.js';

describe('loop_guard utilities', () => {
  it('should_pause returns true when balance is below buffer', () => {
    expect(guard.should_pause(0.5, 5)).toBe(true);
    expect(guard.should_pause(5, 5)).toBe(false);
    expect(guard.should_pause(10, 5)).toBe(false);
  });

  it('check_and_pause uses ledger defaults when ledger is unavailable', async () => {
    // Mock the ledger functions to simulate environment without real ledger
    vi.doMock('../ledger.js', () => ({
      get_liquid_balance: () => 3,
      COMPUTE_BUFFER: 5,
    }));
    const { check_and_pause } = await import('../loop_guard.js');
    const [shouldPause, balance] = check_and_pause();
    expect(balance).toBe(3);
    expect(shouldPause).toBe(true);
  });
});