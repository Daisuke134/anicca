import test from 'node:test';
import assert from 'node:assert/strict';
import { checkQuote } from '../scripts/check-quotes.mjs';
const status = (text, ref) => checkQuote({ text, ref }).status;
test('a real verse passes, with or without a ref', () => {
  assert.equal(status('All conditions are impermanent', 'dhp277'), 'verified');
  assert.equal(status('unfold a boundless heart', 'snp1.8'), 'verified');
  assert.equal(status('Let go of the past, let go of the future, let go of the present'), 'verified');
});
test('well-known misattributed quotes fail', () => {
  for (const q of ['The mind is everything. What you think, you become.', 'Three things cannot be long hidden: the sun, the moon, and the truth.', 'This too shall pass.'])
    assert.equal(status(q), 'not_found', q);
});
test('a real verse with the wrong number fails', () => {
  assert.equal(status('Better than a thousand meaningless sayings', 'dhp1'), 'wrong_ref');
});
test('strings too short to identify are not verified', () => {
  assert.equal(status('impermanent'), 'too_short');
  assert.equal(status(undefined), 'too_short');
});
