CREATE TABLE IF NOT EXISTS agent_audit_logs (
  id TEXT PRIMARY KEY,
  event_type TEXT NOT NULL,
  platform TEXT,
  request_payload TEXT,
  response_payload TEXT,
  executed_by TEXT,
  duration_ms INTEGER,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_aal_event_created ON agent_audit_logs (event_type, created_at DESC);
