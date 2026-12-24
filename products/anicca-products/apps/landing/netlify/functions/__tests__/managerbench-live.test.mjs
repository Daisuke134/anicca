import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { handle as mcpHandle } from '../managerbench-mcp.mjs';

const require = createRequire(import.meta.url);
const { _test: x402Test } = require('../x402-managerbench.js');
const { PAY_TO } = require('../_x402.js');

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WELL_KNOWN_X402 = path.resolve(__dirname, '..', '..', '..', 'public', '.well-known', 'x402');

test('x402-managerbench challenge uses shared PAY_TO on Base USDC at $0.05', () => {
  const v2 = x402Test.paymentRequired().accepts[0];
  assert.equal(v2.payTo, PAY_TO);
  assert.equal(v2.network, 'eip155:8453');
  assert.equal(v2.amount, '50000');

  const v1 = x402Test.v1Req();
  assert.equal(v1.payTo, PAY_TO);
  assert.equal(v1.network, 'base');
  assert.equal(v1.maxAmountRequired, '50000');
});

test('x402-managerbench deterministically grades nop=0 and oracle=1', () => {
  const nop = x402Test.runAudit({ target: 'nop-model' });
  assert.equal(nop.status, 200);
  assert.equal(nop.body.total_tasks, 5);
  assert.equal(nop.body.passed, 0);

  const oracle = x402Test.runAudit({
    target: 'oracle-model',
    task: 'task-0005-silent-when-incomplete',
    verdicts: JSON.stringify({
      'task-0005-silent-when-incomplete': {
        state: 'unverified',
        evidence_ids: ['E1', 'E2'],
        next_owner: 'agent_data',
      },
    }),
  });
  assert.equal(oracle.status, 200);
  assert.equal(oracle.body.passed, 1);
  assert.equal(oracle.body.results[0].reward, 1);
});

test('managerbench-mcp handles GET discovery and POST JSON-RPC tools/call', async () => {
  const getRes = await mcpHandle(new Request('https://aniccaai.com/.netlify/functions/managerbench-mcp'));
  assert.equal(getRes.status, 200);
  const info = await getRes.json();
  assert.equal(info.ok, true);
  assert.ok(info.tools.includes('managerbench_grade_verdict'));

  const gradeRes = await mcpHandle(
    new Request('https://aniccaai.com/.netlify/functions/managerbench-mcp', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({
        jsonrpc: '2.0',
        id: 1,
        method: 'tools/call',
        params: {
          name: 'managerbench_grade_verdict',
          arguments: {
            task_id: 'task-0004-order-effect-reversal',
            state: 'order_effect_detected',
            evidence_ids: ['E1', 'E2'],
            next_owner: 'agent_eval',
          },
        },
      }),
    })
  );
  assert.equal(gradeRes.status, 200);
  const gradeJson = await gradeRes.json();
  assert.equal(gradeJson.result.isError, false);
  assert.equal(gradeJson.result.structuredContent.reward, 1);
});

test('.well-known/x402 registers x402-managerbench cleanly', () => {
  const doc = JSON.parse(fs.readFileSync(WELL_KNOWN_X402, 'utf8'));
  const url = 'https://aniccaai.com/.netlify/functions/x402-managerbench';
  assert.ok(doc.resources.includes(url));
  assert.ok(doc.items.some((item) => item.resource === url && item.accepts[0].amount === '50000'));
});
