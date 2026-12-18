import { ArrowLeft, BookOpenCheck, ClipboardCheck, GraduationCap, WalletCards } from "lucide-react";
import { redirect } from "next/navigation";
import { school } from "../../config/school";
import { LoginForm } from "../components/auth-forms";
import { getCurrentUser } from "../../lib/server-auth";
import { dashboardRoutes } from "../../lib/dashboard-routes";

export const dynamic = "force-dynamic";
import { getPlatformAdminPath } from "../../lib/platform-admin-path";

export default async function Login() {
  const user = await getCurrentUser();
  if (user) redirect(user.is_superuser ? `${getPlatformAdminPath()}/dashboard` : dashboardRoutes[user.role]);
  return <main className="login-page">
    <aside className="login-brand-panel">
      <a className="login-brand-logo" href="/" aria-label={`${school.name} home`}><span className="login-logo-mark"><BookOpenCheck size={26} /></span><span>{school.name}</span></a>
      <div className="login-brand-message"><p className="login-eyebrow">YOUR SCHOOL COMMUNITY</p><h2>{school.tagline}</h2><ul><li><ClipboardCheck />Assignments</li><li><GraduationCap />Results</li><li><WalletCards />Fees and pocket money</li></ul></div>
      <a className="back-link login-back" href="/"><ArrowLeft size={17} /> Back to home</a>
    </aside>
    <section className="login-form-area">
      <a className="mobile-login-logo" href="/"><span className="login-logo-mark"><BookOpenCheck size={22} /></span><strong>{school.name}</strong></a>
      <LoginForm />
      <p className="login-form-tagline">{school.tagline}</p>
    </section>
  </main>;
}
