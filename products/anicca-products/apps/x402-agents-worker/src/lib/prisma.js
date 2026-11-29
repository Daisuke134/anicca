// Cloudflare Workers port: Prisma replaced by a tiny D1-backed shim that
// implements only what this service uses (agent_audit_logs + health ping).
import { env } from 'cloudflare:workers';

function db() {
  if (!env.DB) throw new Error('D1 binding DB missing');
  return env.DB;
}

const agentAuditLog = {
  async create({ data }) {
    const id = crypto.randomUUID();
    const createdAt = new Date().toISOString();
    await db().prepare(
      'INSERT INTO agent_audit_logs (id, event_type, platform, request_payload, response_payload, executed_by, duration_ms, created_at) VALUES (?,?,?,?,?,?,?,?)',
    ).bind(
      id,
      data.eventType,
      data.platform ?? null,
      data.requestPayload == null ? null : JSON.stringify(data.requestPayload),
      data.responsePayload == null ? null : JSON.stringify(data.responsePayload),
      data.executedBy ?? null,
      data.durationMs ?? null,
      createdAt,
    ).run();
    return { id, ...data, createdAt: new Date(createdAt) };
  },
  async findMany({ where = {}, take = 100 } = {}) {
    const { results } = await db().prepare(
      'SELECT id, created_at, request_payload, response_payload FROM agent_audit_logs WHERE event_type = ? ORDER BY created_at DESC LIMIT ?',
    ).bind(where.eventType, take).all();
    return results.map(r => ({
      id: r.id,
      createdAt: new Date(r.created_at),
      requestPayload: r.request_payload ? JSON.parse(r.request_payload) : null,
      responsePayload: r.response_payload ? JSON.parse(r.response_payload) : null,
    }));
  },
};

const prisma = {
  agentAuditLog,
  async $queryRaw() {
    return db().prepare('SELECT 1 AS ok').all();
  },
  async $disconnect() {},
};

export { prisma };
export default prisma;
