const publicRoutes = new Set([
  "GET /api/health",
  "GET /api/dashboard",
  "GET /api/scanner/intraday",
  "GET /api/scanner/swing",
  "POST /api/risk/calculate",
]);

export default async function handler(req, res) {
  const method = req.method || "GET";
  const requestUrl = new URL(req.url || "/", "https://marketmind.invalid");
  const route = `${method} ${requestUrl.pathname}`;

  if (!publicRoutes.has(route)) {
    return res.status(404).json({ detail: "Not found" });
  }

  const apiOrigin = process.env.MARKETMIND_API_URL;
  const accessToken = process.env.MARKETMIND_ACCESS_TOKEN;
  if (!apiOrigin || !accessToken) {
    return res.status(503).setHeader("Cache-Control", "no-store").json({
      detail: "The MarketMind backend is not configured yet.",
    });
  }

  let upstreamOrigin;
  try {
    upstreamOrigin = new URL(apiOrigin);
  } catch {
    return res.status(503).setHeader("Cache-Control", "no-store").json({
      detail: "The MarketMind backend configuration is invalid.",
    });
  }
  if (upstreamOrigin.protocol !== "https:" || upstreamOrigin.username || upstreamOrigin.password) {
    return res.status(503).setHeader("Cache-Control", "no-store").json({
      detail: "The MarketMind backend configuration is invalid.",
    });
  }

  const upstreamUrl = new URL(`${requestUrl.pathname}${requestUrl.search}`, upstreamOrigin);
  const headers = {
    Authorization: `Bearer ${accessToken}`,
    Accept: req.headers?.accept || "application/json",
  };
  if (req.headers?.["content-type"]) {
    headers["Content-Type"] = req.headers["content-type"];
  }

  let body;
  if (req.body !== undefined && method !== "GET" && method !== "HEAD") {
    body = Buffer.isBuffer(req.body) || typeof req.body === "string"
      ? req.body
      : JSON.stringify(req.body);
  }

  try {
    const upstream = await fetch(upstreamUrl, { method, headers, body });
    const responseBody = await upstream.text();
    res.status(upstream.status);
    res.setHeader("Content-Type", upstream.headers.get("content-type") || "application/json");
    res.setHeader("Cache-Control", method === "GET" && upstream.ok
      ? "public, s-maxage=30, stale-while-revalidate=60"
      : "no-store");
    return res.send(responseBody);
  } catch (error) {
    console.error("MarketMind backend proxy request failed", error);
    return res.status(502).setHeader("Cache-Control", "no-store").json({
      detail: "The MarketMind backend is temporarily unavailable.",
    });
  }
}
