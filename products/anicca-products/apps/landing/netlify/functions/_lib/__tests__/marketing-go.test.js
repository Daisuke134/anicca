const { test } = require("node:test");
const assert = require("node:assert/strict");

const { makeMarketingGoHandler, makePostHogCapture, makeSupabasePersist } = require("../marketing-go");
const productionHandler = require("../../marketing-go");

const products = {
  ai: { productId: "aniccaios", kind: "app", appId: "6755129214", slug: "anicca", providerToken: "93486075", mediaType: "8" },
  ho: { productId: "honne", kind: "app", appId: "6759667221" },
  ej: { productId: "ebook-ja", kind: "web", path: "/achan" },
  ee: { productId: "ebook-en", kind: "web", path: "/monk" },
  hl: { productId: "hook-lab", kind: "capafy", agentId: "8123079349", ct: "hooklab_ig" },
};

const BROWSER_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15";

function event(token, method = "GET", queryStringParameters) {
  const result = {
    httpMethod: method,
    path: `/go/${token}`,
    rawUrl: `https://aniccaai.com/go/${token}`,
    headers: { "user-agent": BROWSER_UA },
  };
  if (queryStringParameters) result.queryStringParameters = queryStringParameters;
  return result;
}

test("persists a minimal click receipt before redirecting an app campaign", async () => {
  const writes = [];
  const handler = makeMarketingGoHandler({
    products,
    providerToken: "123456",
    now: () => "2026-08-01T00:00:00.000Z",
    receiptId: () => "click-1",
    persist: async (key, value) => writes.push([key, value]),
  });
  const token = "ai_abcdefghijklmnopqrst";
  const response = await handler(event(token));
  assert.equal(response.statusCode, 302);
  assert.match(response.headers.location, /apps\.apple\.com\/app\/id6755129214/);
  assert.match(response.headers.location, new RegExp(`ct=${token}`));
  assert.equal(response.headers["x-click-receipt"], "click-1");
  assert.deepEqual(writes, [["clicks/click-1", {
    schema_version: 1,
    receipt_id: "click-1",
    campaign_token: token,
    product_id: "aniccaios",
    clicked_at: "2026-08-01T00:00:00.000Z",
  }]]);
});

test("Anicca app slug captures an anonymous PostHog event before preserving Apple campaign parameters", async () => {
  const captures = [];
  const handler = makeMarketingGoHandler({
    products,
    providerToken: "123456",
    persist: async () => {},
    capturePostHog: async (capture) => { captures.push(capture); },
    distinctId: () => "anon-test-id",
  });
  const response = await handler(event("anicca", "GET", { ct: "campaign-test_1" }));

  assert.equal(response.statusCode, 302);
  const destination = new URL(response.headers.location);
  assert.equal(destination.origin, "https://apps.apple.com");
  assert.equal(destination.pathname, "/app/id6755129214");
  assert.equal(destination.searchParams.get("ct"), "campaign-test_1");
  assert.equal(destination.searchParams.get("pt"), "93486075");
  assert.equal(destination.searchParams.get("mt"), "8");
  assert.deepEqual(captures, [{
    distinctId: "anon-test-id",
    event: "app_store_click",
    properties: {
      app: "anicca",
      ct: "campaign-test_1",
      pt: "93486075",
      source: "web_redirect",
      human: true,
      traffic_class: "human",
      bot_reason: "",
      visitor_ip: "",
      user_agent: BROWSER_UA,
      http_method: "GET",
      referrer: "",
      $raw_user_agent: BROWSER_UA,
      "$process_person_profile": false,
    },
  }]);
});

test("PostHog capture sends a minimal anonymous event to the fixed US endpoint", async () => {
  let request;
  const capture = makePostHogCapture({
    apiKey: "test-project-token",
    fetchImpl: async (url, options) => {
      request = { url, options };
      return { ok: true, status: 200 };
    },
  });
  await capture({
    distinctId: "anon-test-id",
    event: "app_store_click",
    properties: { app: "anicca", ct: "campaign-test", "$process_person_profile": false },
  });

  assert.equal(request.url, "https://us.i.posthog.com/i/v0/e/");
  assert.equal(request.options.method, "POST");
  assert.deepEqual(JSON.parse(request.options.body), {
    api_key: "test-project-token",
    distinct_id: "anon-test-id",
    event: "app_store_click",
    properties: { app: "anicca", ct: "campaign-test", "$process_person_profile": false },
  });
});

test("PostHog capture rejects non-success responses without exposing the project token", async () => {
  const capture = makePostHogCapture({
    apiKey: "test-project-token",
    fetchImpl: async () => ({ ok: false, status: 503 }),
  });
  await assert.rejects(
    capture({ distinctId: "anon-test-id", event: "app_store_click", properties: { ct: "test" } }),
    (error) => error.message.includes("503") && !error.message.includes("test-project-token"),
  );
});

test("Anicca app slug without ct still redirects to the App Store with a default campaign", async () => {
  for (const query of [undefined, {}, { ct: " " }]) {
    const captures = [];
    const handler = makeMarketingGoHandler({ products, providerToken: "1", persist: async () => {}, capturePostHog: async (c) => { captures.push(c); } });
    const response = await handler(event("anicca", "GET", query));
    assert.notEqual(response.statusCode, 400);
    assert.equal(response.statusCode, 302);
    assert.equal(response.headers.location, "https://apps.apple.com/app/id6755129214?ct=anicca_go_direct&pt=93486075&mt=8");
    assert.equal(captures.length, 1);
    assert.equal(captures[0].properties.ct, "anicca_go_direct");
  }
});

test("Anicca app slug fails closed if PostHog does not accept the event", async () => {
  const handler = makeMarketingGoHandler({
    products,
    persist: async () => {},
    capturePostHog: async () => { throw new Error("capture unavailable"); },
  });
  const response = await handler(event("anicca", "GET", { ct: "campaign-test" }));
  assert.equal(response.statusCode, 503);
  assert.equal(response.headers.location, undefined);
  assert.doesNotMatch(response.body, /capture unavailable/);
});

test("routes ebook tokens only to their fixed product page", async () => {
  const handler = makeMarketingGoHandler({
    products,
    providerToken: "123456",
    receiptId: () => "click-2",
    persist: async () => {},
  });
  const token = "ej_cs6k5hu42kvx65x66imw"; // Life Manager creative.contract.1 golden vector
  const response = await handler(event(token));
  assert.equal(response.statusCode, 302);
  assert.equal(
    response.headers.location,
    `https://aniccaai.com/achan?utm_source=social&utm_medium=owned_redirect&utm_campaign=${token}`,
  );
});

test("rejects invalid tokens and non-GET methods without writing", async () => {
  let writes = 0;
  const handler = makeMarketingGoHandler({
    products,
    providerToken: "123456",
    persist: async () => { writes += 1; },
  });
  assert.equal((await handler(event("ai_bad"))).statusCode, 404);
  assert.equal((await handler(event("ai_abcdefghijklmnopqrst", "POST"))).statusCode, 405);
  assert.equal(writes, 0);
});

test("storage failure returns 503 and never emits a redirect", async () => {
  const handler = makeMarketingGoHandler({
    products,
    providerToken: "123456",
    persist: async () => { throw new Error("blob unavailable"); },
  });
  const response = await handler(event("ee_abcdefghijklmnopqrst"));
  assert.equal(response.statusCode, 503);
  assert.equal(response.headers.location, undefined);
  assert.doesNotMatch(response.body, /blob unavailable/);
});

test("receipt excludes IP, user agent, referrer, cookies, and raw query", async () => {
  let receipt;
  const handler = makeMarketingGoHandler({
    products,
    providerToken: "123456",
    receiptId: () => "click-3",
    persist: async (_key, value) => { receipt = value; },
  });
  const input = event("ho_abcdefghijklmnopqrst");
  input.headers = {
    "x-forwarded-for": "203.0.113.5",
    "user-agent": "private-agent",
    referer: "https://private.example/",
    cookie: "private-cookie",
  };
  input.rawQuery = "secret=private";
  await handler(input);
  const serialized = JSON.stringify(receipt);
  for (const privateValue of ["203.0.113.5", "private-agent", "private.example", "private-cookie", "secret"])
    assert.equal(serialized.includes(privateValue), false);
});

test("Supabase persistence writes only the receipt to the locked table", async () => {
  let request;
  const persist = makeSupabasePersist({
    url: "https://project.supabase.co",
    serviceKey: "service-secret",
    fetchImpl: async (url, options) => {
      request = { url, options };
      return { ok: true, status: 201 };
    },
  });
  const receipt = {
    schema_version: 1,
    receipt_id: "00000000-0000-4000-8000-000000000001",
    campaign_token: "ee_abcdefghijklmnopqrst",
    product_id: "ebook-en",
    clicked_at: "2026-08-01T00:00:00.000Z",
  };
  await persist("ignored", receipt);
  assert.equal(request.url, "https://project.supabase.co/rest/v1/marketing_click_receipts");
  assert.equal(request.options.method, "POST");
  assert.deepEqual(JSON.parse(request.options.body), receipt);
  assert.equal(request.options.headers.apikey, "service-secret");
  assert.equal(request.options.headers.Authorization, "Bearer service-secret");
  assert.equal(request.options.headers.Prefer, "return=minimal");
});

test("Supabase persistence fails closed without leaking its key", async () => {
  const persist = makeSupabasePersist({
    url: "https://project.supabase.co",
    serviceKey: "service-secret",
    fetchImpl: async () => ({ ok: false, status: 503 }),
  });
  await assert.rejects(
    persist("ignored", { receipt_id: "x" }),
    (error) => error.message.includes("503") && !error.message.includes("service-secret"),
  );
});

// AFFILIATE_CTA_V1
test("affiliate tokens persist exact placement before fixed-host redirect", async () => {
  const writes = [];
  const handler = makeMarketingGoHandler({
    products, providerToken: "123456", receiptId: () => "click-affiliate",
    persist: async (_key, value) => writes.push(value),
  });
  const placement = "elevenlabs-discovered-voice-changer-en-1";
  const response = await handler(event(`af_${placement}`));
  assert.equal(response.statusCode, 302);
  assert.equal(response.headers.location, `https://try.elevenlabs.io/${placement}`);
  assert.equal(writes[0].product_id, placement);
  assert.equal(JSON.stringify(writes[0]).includes("try.elevenlabs.io"), false);
});

test("compact affiliate experiment tokens preserve exact placement redirect", async () => {
  const writes = [];
  const handler = makeMarketingGoHandler({
    products, providerToken: "", receiptId: () => "click-experiment",
    persist: async (_key, value) => writes.push(value),
  });
  const placement = "elevenlabs-discovered-subtitle-translator-en-experiment-c682536aed63-1";
  const response = await handler(event(`af_${placement}`));
  assert.equal(response.statusCode, 302);
  assert.equal(response.headers.location, `https://try.elevenlabs.io/${placement}`);
  assert.equal(writes[0].product_id, placement);
  assert.equal((await handler(event(
    "af_elevenlabs-discovered-subtitle-translator-en-experiment-nothex123456-1",
  ))).statusCode, 404);
  assert.equal((await handler(event(
    `af_elevenlabs-discovered-${"a".repeat(61)}-en-experiment-c682536aed63-1`,
  ))).statusCode, 404);
});

// AFFILIATE_CTA_V2
test("affiliate redirect does not require App Store provider token", async () => {
  const writes = [];
  const handler = makeMarketingGoHandler({
    products, providerToken: "", persist: async (_key, value) => writes.push(value),
  });
  const placement = "elevenlabs-discovered-voice-changer-en-1";
  assert.equal((await handler(event(`af_${placement}`))).statusCode, 302);
  assert.equal(writes.length, 1);
  assert.equal((await handler(event("af_bad"))).statusCode, 404);
  assert.equal(writes.length, 1);
  assert.equal((await handler(event("ai_abcdefghijklmnopqrst"))).statusCode, 503);
  assert.equal(writes.length, 1);
});

test("production Hook Lab route records the exact publication token and fixed registered CT", async () => {
  const originalUrl = process.env.SUPABASE_URL;
  const originalKey = process.env.SUPABASE_SERVICE_ROLE_KEY;
  const originalFetch = globalThis.fetch;
  let request;
  process.env.SUPABASE_URL = "https://project.supabase.co";
  process.env.SUPABASE_SERVICE_ROLE_KEY = "test-service-key";
  globalThis.fetch = async (url, options) => {
    request = { url, options };
    return { ok: true, status: 201 };
  };
  try {
    const token = "hl_abcdefghijklmnopqrst";
    const response = await productionHandler.handler(event(token));
    assert.equal(response.statusCode, 302);
    assert.equal(response.headers.location, "https://capafy.ai/agent/8123079349?ct=hooklab_ig");
    assert.equal(response.headers["x-click-receipt"] !== undefined, true);
    assert.equal(request.url, "https://project.supabase.co/rest/v1/marketing_click_receipts");
    assert.equal(request.options.method, "POST");
    const receipt = JSON.parse(request.options.body);
    assert.equal(receipt.campaign_token, token);
    assert.equal(receipt.product_id, "hook-lab");
    assert.equal(receipt.receipt_id, response.headers["x-click-receipt"]);
  } finally {
    if (originalUrl === undefined) delete process.env.SUPABASE_URL;
    else process.env.SUPABASE_URL = originalUrl;
    if (originalKey === undefined) delete process.env.SUPABASE_SERVICE_ROLE_KEY;
    else process.env.SUPABASE_SERVICE_ROLE_KEY = originalKey;
    globalThis.fetch = originalFetch;
  }
});

test("production Anicca route captures PostHog before returning the App Store redirect", async () => {
  const originalUrl = process.env.SUPABASE_URL;
  const originalServiceKey = process.env.SUPABASE_SERVICE_ROLE_KEY;
  const originalProviderToken = process.env.ASC_VENDOR_NUMBER;
  const originalFetch = globalThis.fetch;
  let posthogRequest;
  process.env.SUPABASE_URL = "https://project.supabase.co";
  process.env.SUPABASE_SERVICE_ROLE_KEY = "test-service-key";
  process.env.ASC_VENDOR_NUMBER = "123456";
  globalThis.fetch = async (url, options) => {
    posthogRequest = { url, options };
    return { ok: true, status: 200 };
  };
  try {
    const response = await productionHandler.handler(event("anicca", "GET", { ct: "codex-test" }));
    assert.equal(response.statusCode, 302);
    const destination = new URL(response.headers.location);
    assert.equal(destination.searchParams.get("ct"), "codex-test");
    assert.equal(destination.searchParams.get("pt"), "93486075");
    assert.equal(posthogRequest.url, "https://us.i.posthog.com/i/v0/e/");
    const capture = JSON.parse(posthogRequest.options.body);
    assert.equal(capture.api_key.length > 0, true);
    assert.equal(capture.event, "app_store_click");
    assert.equal(capture.properties.ct, "codex-test");
    assert.equal(capture.properties.pt, "93486075");
  } finally {
    if (originalUrl === undefined) delete process.env.SUPABASE_URL;
    else process.env.SUPABASE_URL = originalUrl;
    if (originalServiceKey === undefined) delete process.env.SUPABASE_SERVICE_ROLE_KEY;
    else process.env.SUPABASE_SERVICE_ROLE_KEY = originalServiceKey;
    if (originalProviderToken === undefined) delete process.env.ASC_VENDOR_NUMBER;
    else process.env.ASC_VENDOR_NUMBER = originalProviderToken;
    globalThis.fetch = originalFetch;
  }
});

test("Hook Lab diagnostics do not persist a click receipt or redirect", async () => {
  let writes = 0;
  const handler = makeMarketingGoHandler({
    products,
    providerToken: "",
    persist: async () => { writes += 1; },
  });
  const response = await handler(event(
    "hl_abcdefghijklmnopqrst", "GET", { diagnostic: "1" },
  ));
  assert.equal(response.statusCode, 204);
  assert.equal(response.headers.location, undefined);
  assert.equal(writes, 0);
});

test("affiliate storage failure still redirects to the fixed affiliate host and logs", async () => {
  const placement = "elevenlabs-discovered-voice-changer-en-1";
  const logged = [];
  const originalError = console.error;
  console.error = (...args) => logged.push(args.join(" "));
  try {
    const handler = makeMarketingGoHandler({
      products,
      receiptId: () => "click-af",
      persist: async () => { throw new Error("click receipt storage failed: HTTP 400"); },
    });
    const response = await handler(event(`af_${placement}`));
    assert.equal(response.statusCode, 302);
    assert.equal(response.headers.location, `https://try.elevenlabs.io/${placement}`);
    assert.equal(response.headers["x-click-receipt"], undefined);
    assert.equal(logged.length, 1);
    assert.match(logged[0], /HTTP 400/);
  } finally {
    console.error = originalError;
  }
  const web = makeMarketingGoHandler({
    products,
    persist: async () => { throw new Error("down"); },
  });
  assert.equal((await web(event("ej_abcdefghijklmnopqrst"))).statusCode, 503);
});

function goEvent(ua, extra = {}) {
  return {
    httpMethod: extra.method || "GET",
    path: "/go/anicca",
    queryStringParameters: { ct: extra.ct || "bluesky_x_bio" },
    headers: { "user-agent": ua, "x-nf-client-connection-ip": extra.ip || "203.0.113.9", "x-forwarded-for": "203.0.113.9, 10.0.0.1" },
  };
}

test("classifies human, bot, internal and test clicks and records the real visitor IP", async () => {
  const captures = [];
  const handler = makeMarketingGoHandler({ products, providerToken: "1", persist: async () => {}, capturePostHog: async (c) => { captures.push(c); }, distinctId: () => "d" });
  const iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1";
  for (const [ev, cls] of [
    [goEvent(iphone), "human"],
    [goEvent("Mozilla/5.0 (compatible; Bluesky Cardyb/1.1; +mailto:support@bsky.app)"), "bot"],
    [goEvent("facebookexternalhit/1.1"), "bot"],
    [goEvent(""), "bot"],
    [goEvent(iphone, { method: "HEAD" }), "bot"],
    [goEvent("curl/8.5.0"), "bot"],
    [goEvent(iphone + " AniccaCheck"), "internal"],
    [goEvent(iphone, { ct: "test_tracking_check" }), "test"],
  ]) {
    const response = await handler(ev);
    assert.equal(response.statusCode, 302);
    assert.match(response.headers.location, /ct=/);
    const c = captures.at(-1);
    assert.equal(c.properties.traffic_class, cls, ev.headers["user-agent"]);
    assert.equal(c.event, cls === "human" ? "app_store_click" : "app_store_click_nonhuman");
    assert.equal(c.properties.visitor_ip, "203.0.113.9");
    assert.equal(c.properties.$ip, "203.0.113.9");
  }
});
