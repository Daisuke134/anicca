import { describe, expect, it } from 'vitest';
import { consentAllows, consentScopeOf } from '../consentScope.js';

describe('consentAllows', () => {
  it('blocks when consent_scope is present and empty', () => {
    expect(consentAllows({ consent_scope: [] })).toBe(false);
  });
  it('allows when consent_scope has entries', () => {
    expect(consentAllows({ consent_scope: ['intervention_log'] })).toBe(true);
  });
  it('allows legacy users without the key', () => {
    expect(consentAllows({})).toBe(true);
    expect(consentAllows(undefined)).toBe(true);
  });
});

describe('consentScopeOf', () => {
  it('returns the array or empty', () => {
    expect(consentScopeOf({ consent_scope: ['a'] })).toEqual(['a']);
    expect(consentScopeOf({})).toEqual([]);
  });
});
