export type Me = {
  name: string;
  role: "admin" | "teacher" | "parent" | "learner";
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

export async function api<T = void>(path: string, body?: object): Promise<T> {
  const token = sessionStorage.getItem("token");
  const endpoint = path.replace(/^\/+|\/+$/g, "");
  const res = await fetch(`/api/${endpoint}/`, {
    method: body ? "POST" : "GET",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Token ${token}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 401 && path.replace(/\/+$/, "") !== "login") {
    sessionStorage.removeItem("token");
    if (location.pathname !== "/login") location.href = "/login";
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    const first = data && Object.values(data).flat()[0];
    throw new Error(typeof first === "string" ? first : "Something went wrong. Try again.");
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}
