import type { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

const API_TIMEOUT_MS = 5_000;
const UNAVAILABLE_MESSAGE = "The API service is temporarily unavailable.";

type RouteContext = { params: Promise<{ path: string[] }> };

function unavailable(reason: string, status = 502): Response {
  console.error("[api proxy] Django request failed.", { reason });
  return Response.json(
    { detail: UNAVAILABLE_MESSAGE },
    { status, headers: { "Cache-Control": "no-store" } },
  );
}

function getApiOrigin(): string | null {
  const configured = process.env.API_URL?.trim();
  if (!configured) return null;
  try {
    const parsed = new URL(configured);
    if (!["http:", "https:"].includes(parsed.protocol) || parsed.pathname !== "/" || parsed.search || parsed.hash) {
      return null;
    }
    return parsed.origin;
  } catch {
    return null;
  }
}

async function proxy(request: NextRequest, context: RouteContext): Promise<Response> {
  try {
    const origin = getApiOrigin();
    if (!origin) return unavailable(process.env.API_URL?.trim() ? "invalid_api_url" : "missing_api_url");

    const { path } = await context.params;
    const apiPath = path.map((segment) => encodeURIComponent(segment)).join("/");
    const target = new URL(`${origin}/api/${apiPath}/`);
    target.search = request.nextUrl.search;

    const headers = new Headers({ Accept: "application/json" });
    for (const name of ["cookie", "x-csrftoken", "content-type", "authorization"]) {
      const value = request.headers.get(name);
      if (value) headers.set(name, value);
    }

    const method = request.method.toUpperCase();
    const body = method === "GET" || method === "HEAD" ? undefined : await request.arrayBuffer();
    const upstream = await fetch(target, {
      method,
      headers,
      body,
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });

    const responseHeaders = new Headers({ "Cache-Control": "no-store" });
    for (const cookie of upstream.headers.getSetCookie()) responseHeaders.append("Set-Cookie", cookie);

    if (method === "HEAD" || upstream.status === 204 || upstream.status === 205 || upstream.status === 304) {
      return new Response(null, { status: upstream.status, headers: responseHeaders });
    }

    const contentType = upstream.headers.get("content-type")?.toLowerCase() ?? "";
    if (!contentType.includes("application/json") && !contentType.includes("+json")) {
      return unavailable("non_json_upstream_response");
    }

    let payload: unknown;
    try {
      payload = await upstream.json();
    } catch {
      return unavailable("invalid_json_upstream_response");
    }
    return Response.json(payload, { status: upstream.status, headers: responseHeaders });
  } catch (error) {
    const reason = error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError")
      ? "upstream_timeout"
      : "upstream_unreachable";
    return unavailable(reason);
  }
}

export const GET = proxy;
export const HEAD = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
export const OPTIONS = proxy;
