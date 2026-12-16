import { redirect } from "next/navigation";
import type { Me } from "../../lib/api";
import { dashboardRoutes } from "../../lib/dashboard-routes";
import { getCurrentUser, getDashboardAssignments } from "../../lib/server-auth";
import { getPlatformAdminPath } from "../../lib/platform-admin-path";
import DashboardView from "./dashboard-view";

export async function RoleDashboard({ role }: { role: Me["role"] }) {
  const [user, assignments] = await Promise.all([getCurrentUser(), getDashboardAssignments()]);
  if (!user) redirect("/login");
  if (user.is_superuser) redirect(`${getPlatformAdminPath()}/dashboard`);
  if (user.role !== role) redirect(dashboardRoutes[user.role]);
  return <DashboardView initialUser={user} initialAssignments={assignments} />;
}
