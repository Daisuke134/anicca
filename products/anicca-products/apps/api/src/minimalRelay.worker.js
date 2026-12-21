import { createServer } from 'node:http';
import { httpServerHandler } from 'cloudflare:node';
import { createMinimalRelay } from './minimalRelay.js';

// The port is a routing key inside workerd, not a network listener.
const port = 8788;
const relay = createMinimalRelay({ retryWrites: false });
relay.set('env', 'production'); // Keep parser error responses generic.
const server = createServer(relay);
server.listen(port);
export default httpServerHandler({ port });
