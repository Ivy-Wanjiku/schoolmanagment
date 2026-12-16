export function getPlatformAdminPath() {
  const configured = process.env.ADMIN_WEB_PATH;
  if (!configured && process.env.NODE_ENV === "production") {
    throw new Error("ADMIN_WEB_PATH must be set in production.");
  }
  const path = (configured || "platform").trim().replace(/^\/+|\/+$/g, "");
  if (!path || path.split("/").some((part) => !part || part === "." || part === "..")) {
    throw new Error("ADMIN_WEB_PATH must be a valid URL path.");
  }
  if (["about", "api", "contact", "dashboard", "learner", "login", "parent", "school", "teacher"].includes(path.split("/")[0])) {
    throw new Error("ADMIN_WEB_PATH conflicts with a public website route.");
  }
  return `/${path}`;
}
