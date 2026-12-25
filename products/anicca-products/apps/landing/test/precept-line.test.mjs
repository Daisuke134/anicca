// The company's precept line on the site (anicca-ops team/RULES.md, RULE CORE-BUDDHIST-INTERVENTIONS):
// no invented deadline, no promise we cannot keep, no collecting bank details for money we do not have.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import test from 'node:test';

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');
const require = createRequire(import.meta.url);

test('the book page shows one price and no invented deadline', () => {
  const page = read('app/monk/page.tsx');
  assert.doesNotMatch(page, /limited[- ]time|16\.99|line-through/i);
  assert.match(page, /\$10\.99/);
});

test('the basic income page collects nothing and promises nothing while sign-ups are paused', () => {
  for (const file of ['app/income/page.tsx', 'app/income/layout.tsx', 'app/income/onboarded/page.tsx']) {
    assert.doesNotMatch(read(file), /run dry|<form|<input|automatically|your share lands/i, file);
  }
  assert.match(read('app/income/page.tsx'), /paused/i);
  assert.doesNotMatch(read('app/transparency/page.tsx'), /run dry/i);
});

test('no page promises payments that have not happened', () => {
  for (const page of ['manifesto', 'manifesto/ja', 'cafe', 'how-it-works', 'account']) {
    assert.doesNotMatch(read(`app/${page}/page.tsx`), /ten percent|10% (to|of every)|ten humans|10 人の人間|receive basic income/i, page);
  }
});

test('the sign-up endpoints refuse new details while paused', async () => {
  delete process.env.INCOME_SIGNUPS_OPEN;
  for (const name of ['income-signup', 'income-apply']) {
    // The functions are CommonJS inside an ES module package, as Netlify bundles them.
    const module = { exports: {} };
    new Function('module', 'exports', 'require', 'process', read(`netlify/functions/${name}.js`))(
      module, module.exports, (id) => (id.startsWith('.') ? {} : require(id)), process);
    const res = await module.exports.handler({ httpMethod: 'POST', body: '{"email":"a@example.com"}' });
    assert.equal(res.statusCode, 410, name);
  }
});
