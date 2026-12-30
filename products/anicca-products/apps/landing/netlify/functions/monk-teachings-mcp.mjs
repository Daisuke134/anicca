// Remote MCP (stateless Streamable HTTP, JSON responses) for the Anicca Monk teachings DB.
// Source of truth: Daisuke134/anicca apps/monk-mcp. Data: Dhammapada, F. Max Müller (1881, public domain, Project Gutenberg #2017).
import { handle } from './_lib/monk-teachings/server.mjs';
export default (request) => handle(request);
