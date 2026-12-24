import test from 'node:test';
import assert from 'node:assert/strict';
import { handle as mcpHandle } from '../managerbench-mcp.mjs';

test('managerbench-mcp handles GET discovery, POST tools/call, and rejects batches', async () => {
  const getRes = await mcpHandle(new Request('https://aniccaai.com/.netlify/functions/managerbench-mcp'));
  assert.equal(getRes.status, 200);
  const info = await getRes.json();
  assert.equal(info.ok, true);
  assert.deepEqual(info.tools, ['managerbench_list_tasks', 'managerbench_grade_verdict']);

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

  const batchRes = await mcpHandle(
    new Request('https://aniccaai.com/.netlify/functions/managerbench-mcp', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify([{ jsonrpc: '2.0', id: 2, method: 'ping' }]),
    })
  );
  assert.equal(batchRes.status, 400);
});
