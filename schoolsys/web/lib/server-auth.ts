import { headers } from "next/headers";
import type { Assignment, Me, PlatformAdminSummary } from "./api";

const API_TIMEOUT_MS = 5_000;

async function getSessionJson<T>(endpoint: string): Promise<T | null> {
  try {
    const cookieHeader = (await headers()).get("cookie");
    if (!cookieHeader) {
      console.info("[server auth] No browser cookie was present.", { endpoint });
      return null;
    }

    const configuredApiUrl = process.env.API_URL?.trim();
    if (!configuredApiUrl) {
      console.error("[server auth] Django API request failed.", { endpoint, reason: "missing_api_url" });
      throw new Error("The authentication service is not configured.");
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
      throw new Error("The authentication service URL is invalid.");
    }

    const response = await fetch(`${apiBase}${endpoint}`, {
      headers: { Cookie: cookieHeader },
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (!response.ok) {
      if (response.status === 401 || response.status === 403) {
        console.warn("[server auth] Django rejected the forwarded browser session.", {
          endpoint,
          status: response.status,
          sessionCookiePresent: /(?:^|;\s*)sessionid=/.test(cookieHeader),
        });
        return null;
      }
      if (response.status >= 500) {
        console.error("[server auth] Django API returned an error.", { endpoint, status: response.status });
      }
      throw new Error("The authentication service could not verify this session.");
    }

    const contentType = response.headers.get("content-type")?.toLowerCase() ?? "";
    if (!contentType.includes("application/json") && !contentType.includes("+json")) {
      console.error("[server auth] Django API returned a non-JSON response.", { endpoint, status: response.status });
      throw new Error("The authentication service returned an invalid response.");
    }
    try {
      return await response.json() as T;
    } catch {
      console.error("[server auth] Django API returned invalid JSON.", { endpoint, status: response.status });
      throw new Error("The authentication service returned an invalid response.");
    }
  } catch (error) {
    const reason = error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError")
      ? "timeout"
      : "unreachable";
    console.error("[server auth] Django API request failed.", { endpoint, reason });
    throw new Error("The authentication service could not be reached. Please try again.");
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
