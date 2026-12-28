import assert from "node:assert/strict";
import { test } from "node:test";
import handler from "./[...path].js";

function createResponse() {
  return {
    headers: {},
    statusCode: 200,
    status(code) {
      this.statusCode = code;
      return this;
    },
    setHeader(name, value) {
      this.headers[name] = value;
      return this;
    },
    json(value) {
      this.body = value;
      return this;
    },
    send(value) {
      this.body = value;
      return this;
    },
  };
}

test("shows the app-ready backend setup error without exposing credentials", async () => {
  const originalUrl = process.env.MARKETMIND_API_URL;
  const originalToken = process.env.MARKETMIND_ACCESS_TOKEN;
  const originalFetch = globalThis.fetch;
  delete process.env.MARKETMIND_API_URL;
  delete process.env.MARKETMIND_ACCESS_TOKEN;
  globalThis.fetch = async () => { throw new Error("fetch should not be called"); };
  try {
    const res = createResponse();
    await handler({ method: "GET", url: "/api/dashboard", headers: {} }, res);
    assert.equal(res.statusCode, 503);
    assert.match(res.body.detail, /not configured/);
  } finally {
    if (originalUrl === undefined) delete process.env.MARKETMIND_API_URL;
    else process.env.MARKETMIND_API_URL = originalUrl;
    if (originalToken === undefined) delete process.env.MARKETMIND_ACCESS_TOKEN;
    else process.env.MARKETMIND_ACCESS_TOKEN = originalToken;
    globalThis.fetch = originalFetch;
  }
});

test("proxies only the allowed risk request with the server-side token", async () => {
  const originalUrl = process.env.MARKETMIND_API_URL;
  const originalToken = process.env.MARKETMIND_ACCESS_TOKEN;
  const originalFetch = globalThis.fetch;
  process.env.MARKETMIND_API_URL = "https://api.example.test";
  process.env.MARKETMIND_ACCESS_TOKEN = "server-only-test-token";
  let capturedUrl;
  let capturedOptions;
  globalThis.fetch = async (url, options) => {
    capturedUrl = url;
    capturedOptions = options;
    return new Response('{"risk":0.5}', {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  };
  try {
    const res = createResponse();
    await handler({
      method: "POST",
      url: "/api/risk/calculate?source=web",
      headers: { "content-type": "application/json" },
      body: { capital: 10000 },
    }, res);
    assert.equal(res.statusCode, 200);
    assert.equal(capturedUrl.href, "https://api.example.test/api/risk/calculate?source=web");
    assert.equal(capturedOptions.headers.Authorization, "Bearer server-only-test-token");
    assert.equal(capturedOptions.body, '{"capital":10000}');
    assert.equal(res.headers["Cache-Control"], "no-store");
  } finally {
    if (originalUrl === undefined) delete process.env.MARKETMIND_API_URL;
    else process.env.MARKETMIND_API_URL = originalUrl;
    if (originalToken === undefined) delete process.env.MARKETMIND_ACCESS_TOKEN;
    else process.env.MARKETMIND_ACCESS_TOKEN = originalToken;
    globalThis.fetch = originalFetch;
  }
});

test("proxies the backend health check", async () => {
  const originalUrl = process.env.MARKETMIND_API_URL;
  const originalToken = process.env.MARKETMIND_ACCESS_TOKEN;
  const originalFetch = globalThis.fetch;
  process.env.MARKETMIND_API_URL = "https://api.example.test";
  process.env.MARKETMIND_ACCESS_TOKEN = "server-only-test-token";
  globalThis.fetch = async (url) => {
    assert.equal(url.href, "https://api.example.test/api/health");
    return new Response('{"status":"ok","data_mode":"demo","market_data":"DEMO DATA"}', {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  };
  try {
    const res = createResponse();
    await handler({ method: "GET", url: "/api/health", headers: {} }, res);
    assert.equal(res.statusCode, 200);
    assert.match(res.body, /"status":"ok"/);
  } finally {
    if (originalUrl === undefined) delete process.env.MARKETMIND_API_URL;
    else process.env.MARKETMIND_API_URL = originalUrl;
    if (originalToken === undefined) delete process.env.MARKETMIND_ACCESS_TOKEN;
    else process.env.MARKETMIND_ACCESS_TOKEN = originalToken;
    globalThis.fetch = originalFetch;
  }
});

test("does not proxy private API routes", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => { throw new Error("private routes must not be proxied"); };
  try {
    const res = createResponse();
    await handler({ method: "GET", url: "/api/portfolio", headers: {} }, res);
    assert.equal(res.statusCode, 404);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
