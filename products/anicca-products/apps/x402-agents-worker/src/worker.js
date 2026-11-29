import { handleAsNodeRequest } from 'cloudflare:node';
import { createApp } from './server.js';

const PORT = 8080;
let ready;

function init() {
  ready ??= (async () => {
    const app = await createApp();
    await new Promise(resolve => app.listen(PORT, resolve));
  })().catch(err => { ready = undefined; throw err; });
  return ready;
}

export default {
  async fetch(request) {
    await init();
    return handleAsNodeRequest(PORT, request);
  },
};
