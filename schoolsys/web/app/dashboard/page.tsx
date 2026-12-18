import { redirect } from "next/navigation";
import { getCurrentUser } from "../../lib/server-auth";
import { dashboardRoutes } from "../../lib/dashboard-routes";
import { getPlatformAdminPath } from "../../lib/platform-admin-path";

export const dynamic = "force-dynamic";

export default async function DashboardRedirect() {
  const user = await getCurrentUser();
  if (!user) redirect("/login");
  if (user.is_superuser) redirect(`${getPlatformAdminPath()}/dashboard`);
  redirect(dashboardRoutes[user.role]);
}
