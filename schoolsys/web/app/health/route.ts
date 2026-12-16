const API_TIMEOUT_MS = 5_000;

function failed(reason: string): Response {
  console.error("[health] Django readiness check failed.", { reason });
  return Response.json(
    { status: "unavailable", detail: "The API service is temporarily unavailable." },
    { status: 502, headers: { "Cache-Control": "no-store" } },
  );
}

export async function GET() {
  try {
    const configuredApiUrl = process.env.API_URL?.trim();
    if (!configuredApiUrl) return failed("missing_api_url");

    let apiOrigin: string;
    try {
      const parsed = new URL(configuredApiUrl);
      if (!["http:", "https:"].includes(parsed.protocol) || parsed.pathname !== "/" || parsed.search || parsed.hash) {
        return failed("invalid_api_url");
      }
      apiOrigin = parsed.origin;
    } catch {
      return failed("invalid_api_url");
    }

    const upstream = await fetch(`${apiOrigin}/api/csrf/`, {
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (!upstream.ok) return failed("upstream_http_error");

    const contentType = upstream.headers.get("content-type")?.toLowerCase() ?? "";
    if (!contentType.includes("application/json") && !contentType.includes("+json")) {
      return failed("non_json_upstream_response");
    }
    try {
      await upstream.json();
    } catch {
      return failed("invalid_json_upstream_response");
    }

    return Response.json(
      { status: "ok", api: "ok", commit: process.env.VERCEL_GIT_COMMIT_SHA ?? "local" },
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch (error) {
    const reason = error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError")
      ? "upstream_timeout"
      : "upstream_unreachable";
    return failed(reason);
  }
}
