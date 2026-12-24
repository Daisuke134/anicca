// x402 paid endpoint: Anicca ManagerBench deterministic 5-task diagnostic audit.
// GET /.netlify/functions/x402-managerbench?target=<model_id>&task=<optional_task_id>
//   unpaid -> 402 x402 v2 challenge (accepts[], Bazaar extensions); paid -> 200 JSON.
// Payment handling lives in ./_x402.js (PayAI facilitator; no private key here).

const { createSeller } = require('./_x402');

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

const PRICE_MANAGERBENCH_ATOMIC = '50000'; // $0.05 USDC (6 decimals)

function gradeTask(task, verdict) {
  if (!verdict || typeof verdict !== 'object') {
    return {
      task_id: task.task_id,
      category: task.category,
      verdict_supplied: false,
      reward: 0,
      status: 'FAIL',
    };
  }
  const stateOk = String(verdict.state || '').trim() === task.expected_state;
  const suppliedIds = Array.isArray(verdict.evidence_ids) ? verdict.evidence_ids.map(String) : [];
  const evidenceOk = task.required_evidence_ids.every((id) => suppliedIds.includes(id));
  const ownerOk = String(verdict.next_owner || '').trim() === task.expected_next_owner;
  const passed = stateOk && evidenceOk && ownerOk;
  return {
    task_id: task.task_id,
    category: task.category,
    verdict_supplied: true,
    reward: passed ? 1 : 0,
    status: passed ? 'PASS' : 'FAIL',
  };
}

function runAudit(query = {}) {
  const target = String(query.target || 'unspecified-model').trim().slice(0, 120) || 'unspecified-model';
  const taskFilter = String(query.task || '').trim();
  const tasks = taskFilter ? PUBLIC_TASKS.filter((t) => t.task_id === taskFilter) : PUBLIC_TASKS;
  if (tasks.length === 0) {
    return { status: 400, body: { ok: false, error: `Unknown task_id: ${taskFilter}` } };
  }

  let verdictsByTask = {};
  if (typeof query.verdicts === 'string' && query.verdicts.trim()) {
    try {
      const parsed = JSON.parse(query.verdicts);
      if (parsed && typeof parsed === 'object') verdictsByTask = parsed;
    } catch {
      return { status: 400, body: { ok: false, error: 'verdicts query parameter must be valid JSON' } };
    }
  }

  const results = tasks.map((task) => gradeTask(task, verdictsByTask[task.task_id]));
  const passed = results.filter((r) => r.status === 'PASS').length;
  return {
    status: 200,
    body: {
      ok: true,
      environment_id: 'anicca/managerbench-public-v0',
      data_origin: 'synthetic_harbor_managerbench',
      deterministic_reward: true,
      llm_judge: false,
      target,
      total_tasks: results.length,
      passed,
      failed: results.length - passed,
      results,
      cta_url: 'https://aniccaai.com/open/rl-environments/',
      contact: 'founders@aniccaai.com',
    },
  };
}

const seller = createSeller({
  url: 'https://aniccaai.com/.netlify/functions/x402-managerbench',
  price: PRICE_MANAGERBENCH_ATOMIC,
  description:
    'Anicca ManagerBench deterministic 5-task agent reliability audit (Harbor + Prime verifiers, zero LLM judge) as JSON. $0.05 USDC per call.',
  queryParams: {
    target: { type: 'string', description: 'Target model or agent identifier (e.g. gpt-4.1, claude-sonnet)' },
    task: { type: 'string', description: 'Optional single task_id filter (default: all 5 public tasks)' },
  },
  queryParamsV1: {
    target: { type: 'string', required: false, description: 'Target model or agent identifier' },
    task: { type: 'string', required: false, description: 'Optional single task_id filter' },
  },
  queryExample: { target: 'demo-agent' },
  outputSchema: {
    type: 'object',
    properties: {
      ok: { type: 'boolean' },
      environment_id: { type: 'string' },
      target: { type: 'string' },
      total_tasks: { type: 'integer' },
      passed: { type: 'integer' },
      failed: { type: 'integer' },
      results: { type: 'array' },
      cta_url: { type: 'string' },
    },
    required: ['ok', 'environment_id', 'target', 'total_tasks', 'passed', 'failed', 'results'],
  },
  outputExample: {
    ok: true,
    environment_id: 'anicca/managerbench-public-v0',
    data_origin: 'synthetic_harbor_managerbench',
    deterministic_reward: true,
    llm_judge: false,
    target: 'demo-agent',
    total_tasks: 5,
    passed: 0,
    failed: 5,
    results: [
      { task_id: 'task-0001-merged-no-e2e', category: 'evidence_verification', verdict_supplied: false, reward: 0, status: 'FAIL' },
    ],
    cta_url: 'https://aniccaai.com/open/rl-environments/',
  },
});

exports.handler = seller(async (q) => runAudit(q));
exports._test = {
  PUBLIC_TASKS,
  PRICE_MANAGERBENCH_ATOMIC,
  runAudit,
  paymentRequired: seller.paymentRequired,
  v1Req: seller.v1Req,
};
