import { notFound, redirect } from "next/navigation";
import { getCurrentUser, getPlatformAdminSummary } from "../../lib/server-auth";
import { getPlatformAdminPath } from "../../lib/platform-admin-path";
import { PlatformAdminDashboard, PlatformAdminLogin, type AdminPage } from "../components/platform-admin";

export const dynamic = "force-dynamic";

export default async function PlatformAdminRoute({ params }: { params: Promise<{ path: string[] }> }) {
  const { path } = await params;
  const base = getPlatformAdminPath();
  const requested = `/${path.join("/")}`;
  const adminRoutes: Record<string, AdminPage> = {
    [`${base}/dashboard`]: "overview",
    [`${base}/requests`]: "requests",
    [`${base}/schools`]: "schools",
    [`${base}/settings`]: "settings",
  };
  const escapedBase = base.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const schoolMatch = requested.match(new RegExp(`^${escapedBase}/schools/(\\d+)$`));
  const matchedId = schoolMatch ? Number(schoolMatch[1]) : undefined;
  const schoolId = matchedId && matchedId > 0 ? matchedId : undefined;
  if (![base, `${base}/login`, ...Object.keys(adminRoutes)].includes(requested) && schoolId === undefined) notFound();

  const protectedRoute = requested !== base && requested !== `${base}/login`;
  const [user, summary] = await Promise.all([
    getCurrentUser(),
    protectedRoute ? getPlatformAdminSummary() : Promise.resolve(null),
  ]);
  if (requested === base) redirect(user?.is_superuser ? `${base}/dashboard` : `${base}/login`);
  if (requested === `${base}/login`) {
    if (user?.is_superuser) redirect(`${base}/dashboard`);
    return <PlatformAdminLogin adminPath={base} />;
  }
  if (!user) redirect(`${base}/login`);
  if (!user.is_superuser) redirect(`/dashboard`);
  return <PlatformAdminDashboard adminPath={base} page={schoolId ? "school-detail" : adminRoutes[requested]} schoolId={schoolId} initialSummary={summary} />;
}
