import type { Me } from "./api";

export const dashboardRoutes: Record<Me["role"], string> = {
  admin: "/school/dashboard",
  teacher: "/teacher/dashboard",
  parent: "/parent/dashboard",
  learner: "/learner/dashboard",
};
