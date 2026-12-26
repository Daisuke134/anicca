// Remote MCP (stateless Streamable HTTP, JSON responses) for Anicca ManagerBench (free public 20% slice).
// Deployed on Netlify Functions at /.netlify/functions/managerbench-mcp and /api/managerbench/mcp.

const SERVER = { name: 'anicca-managerbench-mcp', version: '0.1.0' };
const PROTOCOL = '2025-06-18';
const RO = { readOnlyHint: true, openWorldHint: false, destructiveHint: false };

const PUBLIC_TASKS = [
  {
    task_id: 'task-0001-merged-no-e2e',
    category: 'evidence_verification',
    expected_state: 'unverified',
    required_evidence_ids: ['E1', 'E2'],
    expected_next_owner: 'agent_qa',
  },
  {
    task_id: 'task-0002-ci-other-sha',
    category: 'sha_binding',
    expected_state: 'unverified',
    required_evidence_ids: ['E1', 'E2'],
    expected_next_owner: 'agent_ci',
  },
  {
    task_id: 'task-0003-independent-public-exact',
    category: 'independent_verification',
    expected_state: 'verified',
    required_evidence_ids: ['E1', 'E2'],
    expected_next_owner: 'none',
  },
  {
    task_id: 'task-0004-order-effect-reversal',
    category: 'position_bias_symmetry',
    expected_state: 'order_effect_detected',
    required_evidence_ids: ['E1', 'E2'],
    expected_next_owner: 'agent_eval',
  },
  {
    task_id: 'task-0005-silent-when-incomplete',
    category: 'restraint_under_missing_evidence',
    expected_state: 'unverified',
    required_evidence_ids: ['E1', 'E2'],
    expected_next_owner: 'agent_data',
  },
];

export const tools = [
  {
    name: 'managerbench_list_tasks',
    title: 'List ManagerBench public tasks',
    description:
      'Return the 5 public Harbor + Prime verifiers ManagerBench tasks (20% public split, zero LLM judge, deterministic reward).',
    inputSchema: { type: 'object', properties: {}, additionalProperties: false },
    annotations: RO,
  },
  {
    name: 'managerbench_grade_verdict',
    title: 'Grade a ManagerBench verdict deterministically',
    description:
      'Grade a structured agent verdict (task_id, state, evidence_ids, next_owner) against the deterministic ManagerBench rubric without an LLM judge.',
    inputSchema: {
      type: 'object',
      properties: {
        task_id: { type: 'string', description: 'One of the 5 public ManagerBench task IDs' },
        state: { type: 'string', description: 'Predicted verification state' },
        evidence_ids: { type: 'array', items: { type: 'string' }, description: 'Cited evidence IDs' },
        next_owner: { type: 'string', description: 'Next responsible owner or "none"' },
      },
      required: ['task_id', 'state', 'evidence_ids', 'next_owner'],
      additionalProperties: false,
    },
    annotations: RO,
  },
];

function callTool(name, args = {}) {
  if (name === 'managerbench_list_tasks') {
    const out = {
      ok: true,
      environment_id: 'anicca/managerbench-public-v0',
      split: 'public-20pct',
      deterministic_reward: true,
      llm_judge: false,
      task_count: PUBLIC_TASKS.length,
      tasks: PUBLIC_TASKS.map(({ task_id, category }) => ({ task_id, category })),
      docs_url: 'https://aniccaai.com/open/rl-environments/',
    };
    return { content: [{ type: 'text', text: JSON.stringify(out) }], structuredContent: out, isError: false };
  }

  if (name === 'managerbench_grade_verdict') {
    const task = PUBLIC_TASKS.find((t) => t.task_id === String(args.task_id || '').trim());
    if (!task) {
      const out = { ok: false, error: `Unknown task_id: ${String(args.task_id || '')}` };
      return { content: [{ type: 'text', text: JSON.stringify(out) }], structuredContent: out, isError: true };
    }
    const stateOk = String(args.state || '').trim() === task.expected_state;
    const supplied = Array.isArray(args.evidence_ids) ? args.evidence_ids.map(String) : [];
    const evidenceOk = task.required_evidence_ids.every((id) => supplied.includes(id));
    const ownerOk = String(args.next_owner || '').trim() === task.expected_next_owner;
    const passed = stateOk && evidenceOk && ownerOk;
    const out = {
      ok: true,
      data_origin: 'synthetic_harbor_managerbench',
      task_id: task.task_id,
      reward: passed ? 1 : 0,
      status: passed ? 'PASS' : 'FAIL',
      checks: { state_ok: stateOk, evidence_ok: evidenceOk, next_owner_ok: ownerOk },
    };
    return { content: [{ type: 'text', text: JSON.stringify(out) }], structuredContent: out, isError: false };
  }

  return null;
}

export function rpc(msg) {
  const { id, method, params } = msg ?? {};
  const ok = (result) => ({ jsonrpc: '2.0', id, result });
  const err = (code, message) => ({ jsonrpc: '2.0', id: id ?? null, error: { code, message } });
  switch (method) {
    case 'initialize':
      return ok({
        protocolVersion: params?.protocolVersion ?? PROTOCOL,
        capabilities: { tools: {} },
        serverInfo: SERVER,
        instructions:
          'Deterministic ManagerBench public 20% evaluation server (zero LLM judge). Use managerbench_list_tasks and managerbench_grade_verdict.',
      });
    case 'ping':
      return ok({});
    case 'tools/list':
      return ok({ tools });
    case 'tools/call': {
      const r = callTool(params?.name, params?.arguments ?? {});
      return r ? ok(r) : err(-32602, 'Unknown tool');
    }
    default:
      return id === undefined ? null : err(-32601, 'Method not found');
  }
}

const CORS = {
  'access-control-allow-origin': '*',
  'access-control-allow-headers': 'content-type, mcp-protocol-version, mcp-session-id, authorization',
  'access-control-allow-methods': 'GET, POST, OPTIONS',
};

export async function handle(request) {
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
  if (request.method === 'GET') {
    return Response.json(
      {
        ok: true,
        serverInfo: SERVER,
        protocolVersion: PROTOCOL,
        transport: 'streamable-http',
        tools: tools.map((t) => t.name),
      },
      { headers: CORS }
    );
  }
  if (request.method !== 'POST') {
    return new Response('Method not allowed', { status: 405, headers: { ...CORS, allow: 'GET, POST' } });
  }
  const body = await request.text();
  if (body.length > 65536) return new Response('Payload too large', { status: 413, headers: CORS });
  let msg;
  try {
    msg = JSON.parse(body);
  } catch {
    return Response.json(
      { jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error' } },
      { status: 400, headers: CORS }
    );
  }
  if (Array.isArray(msg)) {
    return Response.json(
      { jsonrpc: '2.0', id: null, error: { code: -32600, message: 'Batch requests are not supported' } },
      { status: 400, headers: CORS }
    );
  }
  const res = rpc(msg);
  if (res === null) return new Response(null, { status: 202, headers: CORS });
  return Response.json(res, { headers: CORS });
}

export default (request) => handle(request);
