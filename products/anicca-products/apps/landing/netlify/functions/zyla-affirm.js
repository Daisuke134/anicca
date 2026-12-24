// Zyla API Hub gateway for the Anicca affirmation product.
// GET /.netlify/functions/zyla-affirm?topic=calm&lang=en
// Auth: X-Anicca-Key header must equal env ZYLA_ANICCA_KEY (fail closed if unset).
// Zyla holds the key server-side and calls this on behalf of its subscribers,
// so this path returns 200 without an x402 payment. The public pay-per-call
// version stays at x402-affirm (402 + x402 exact). Content is shared from
// x402-affirm so the two endpoints never diverge.

const { pick } = require('./x402-affirm')._test;

function json(statusCode, body, headers = {}) {
  return {
    statusCode,
    headers: {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*',
      'Cache-Control': 'no-store',
      ...headers,
    },
    body: JSON.stringify(body),
  };
}

exports.handler = async (event) => {
  if (event.httpMethod === 'OPTIONS') {
    return json(204, {}, { 'Access-Control-Allow-Headers': 'X-Anicca-Key, Content-Type' });
  }
  if (event.httpMethod !== 'GET' && event.httpMethod !== 'HEAD') {
    return json(405, { error: 'GET only' });
  }

  const expected = process.env.ZYLA_ANICCA_KEY;
  if (!expected) return json(503, { error: 'endpoint not configured' });

  const headers = {};
  for (const [k, v] of Object.entries(event.headers || {})) headers[k.toLowerCase()] = v;
  const got = headers['x-anicca-key'];
  if (!got || got !== expected) {
    return json(401, { error: 'invalid or missing X-Anicca-Key' });
  }

  const q = event.queryStringParameters || {};
  return json(200, pick(q));
};
