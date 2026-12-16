import { cookies } from "next/headers";
import type { Assignment, Me, PlatformAdminSummary } from "./api";

export async function getCurrentUser(): Promise<Me | null> {
  const cookieStore = await cookies();
  const sessionId = cookieStore.get("sessionid")?.value;
  if (!sessionId) return null;

  const apiBase = (process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  try {
    const response = await fetch(`${apiBase}/api/me/`, {
      headers: { Cookie: `sessionid=${sessionId}` },
      cache: "no-store",
    });
    if (!response.ok) return null;
    return await response.json() as Me;
  } catch {
    return null;
  }
}

export async function getDashboardAssignments(): Promise<Assignment[] | null> {
  const cookieStore = await cookies();
  const sessionId = cookieStore.get("sessionid")?.value;
  if (!sessionId) return null;

  const apiBase = (process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  try {
    const response = await fetch(`${apiBase}/api/assignments/`, {
      headers: { Cookie: `sessionid=${sessionId}` },
      cache: "no-store",
    });
    if (!response.ok) return null;
    return await response.json() as Assignment[];
  } catch {
    return null;
  }
}

export async function getPlatformAdminSummary(): Promise<PlatformAdminSummary | null> {
  const cookieStore = await cookies();
  const sessionId = cookieStore.get("sessionid")?.value;
  if (!sessionId) return null;

  const apiBase = (process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  try {
    const response = await fetch(`${apiBase}/api/platform-admin/summary/`, {
      headers: { Cookie: `sessionid=${sessionId}` },
      cache: "no-store",
    });
    if (!response.ok) return null;
    return await response.json() as PlatformAdminSummary;
  } catch {
    return null;
  }
}
