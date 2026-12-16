import { cookies } from "next/headers";
import type { Assignment, Me, PlatformAdminSummary } from "./api";

const API_TIMEOUT_MS = 5_000;

async function getSessionJson<T>(endpoint: string): Promise<T | null> {
  try {
    const sessionId = (await cookies()).get("sessionid")?.value;
    if (!sessionId) return null;

    const configuredApiUrl = process.env.API_URL?.trim();
    if (!configuredApiUrl) {
      console.error("[server auth] Django API request failed.", { endpoint, reason: "missing_api_url" });
      return null;
    }

    let apiBase: string;
    try {
      const parsed = new URL(configuredApiUrl);
      if (!["http:", "https:"].includes(parsed.protocol) || parsed.pathname !== "/" || parsed.search || parsed.hash) {
        throw new Error("invalid_api_url");
      }
      apiBase = parsed.origin;
    } catch {
      console.error("[server auth] Django API request failed.", { endpoint, reason: "invalid_api_url" });
      return null;
    }

    const response = await fetch(`${apiBase}${endpoint}`, {
      headers: { Cookie: `sessionid=${sessionId}` },
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (!response.ok) {
      if (response.status >= 500) {
        console.error("[server auth] Django API returned an error.", { endpoint, status: response.status });
      }
      return null;
    }

    const contentType = response.headers.get("content-type")?.toLowerCase() ?? "";
    if (!contentType.includes("application/json") && !contentType.includes("+json")) {
      console.error("[server auth] Django API returned a non-JSON response.", { endpoint, status: response.status });
      return null;
    }
    try {
      return await response.json() as T;
    } catch {
      console.error("[server auth] Django API returned invalid JSON.", { endpoint, status: response.status });
      return null;
    }
  } catch (error) {
    const reason = error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError")
      ? "timeout"
      : "unreachable";
    console.error("[server auth] Django API request failed.", { endpoint, reason });
    return null;
  }
}

export function getCurrentUser(): Promise<Me | null> {
  return getSessionJson<Me>("/api/me/");
}

export function getDashboardAssignments(): Promise<Assignment[] | null> {
  return getSessionJson<Assignment[]>("/api/assignments/");
}

export function getPlatformAdminSummary(): Promise<PlatformAdminSummary | null> {
  return getSessionJson<PlatformAdminSummary>("/api/platform-admin/summary/");
}
