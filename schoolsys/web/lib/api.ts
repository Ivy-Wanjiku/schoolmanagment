export type Me = {
  name: string;
  role: "admin" | "teacher" | "parent" | "learner";
  is_superuser: boolean;
  classrooms: { id: number; name: string }[];
  learners: { id: number; name: string; classroom: string }[];
  parents?: { name: string; email: string; phone: string; learners: string[] }[];
  teachers?: { name: string; email: string; classrooms: string[] }[];
};

export type Assignment = {
  id: number;
  title: string;
  instructions: string;
  due_date: string;
  classroom: string;
  submitted?: number;
  work?: { learner: string; answer: string | null; feedback: string }[];
};

export type Work = { id: number; learner: string; answer: string; feedback: string };

export type PlatformAdminSummary = {
  admin_username: string;
  requests: { total: number; pending: number; approved: number; rejected: number };
  schools: { total: number; active: number; suspended: number };
  new_schools_per_month: { month: string; label: string; count: number }[];
  requests_per_month: { month: string; label: string; count: number }[];
  ownership: { ownership: string; count: number }[];
  school_types: { school_type: string; label: string; count: number }[];
  towns: { town: string; count: number }[];
};

export async function api<T = void>(path: string, body?: object): Promise<T> {
  const endpoint = path.replace(/^\/+|\/+$/g, "");
  const method = body !== undefined ? "POST" : "GET";
  const csrfToken = method === "POST" ? await getCsrfToken() : null;
  const res = await fetch(`/api/${endpoint}/`, {
    method,
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
      ...(csrfToken ? { "X-CSRFToken": csrfToken } : {}),
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (res.status === 401 && path.replace(/\/+$/, "") !== "login") {
    if (location.pathname !== "/login") location.href = "/login";
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    const first = data && Object.values(data).flat()[0];
    throw new Error(typeof first === "string" ? first : "Something went wrong. Try again.");
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

export async function getCsrfToken(): Promise<string> {
  const response = await fetch("/api/csrf/", { credentials: "same-origin", cache: "no-store" });
  if (!response.ok) throw new Error("Could not start a secure session. Please try again.");
  const data = await response.json() as { csrfToken?: string };
  if (!data.csrfToken) throw new Error("Could not start a secure session. Please try again.");
  return data.csrfToken;
}
