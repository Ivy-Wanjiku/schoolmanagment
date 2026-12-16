"use client";

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, BarChart3, Building2, Check, CircleCheck, CircleX, ClipboardList, Clock3, Eye, EyeOff, LockKeyhole, LogOut, Menu, Search, Shield, ShieldCheck, SlidersHorizontal, UserRound, X } from "lucide-react";
import { getCsrfToken } from "../../lib/api";
import type { PlatformAdminSummary } from "../../lib/api";

type RequestRecord = {
  id: number; school_name: string; town: string; school_type: string; ownership: string;
  contact_name: string; position: string; phone: string; email: string; learners_estimate: number | null;
  message: string; status: string; created_at: string;
};
export type Summary = PlatformAdminSummary;
type RequestPage = { count: number; results: RequestRecord[] };

export async function adminFetch<T>(path: string, body?: object, method?: "POST" | "PATCH"): Promise<T> {
  const csrf = body ? await getCsrfToken() : undefined;
  const response = await fetch(`/api/platform-admin/${path}`, {
    method: method || (body ? "POST" : "GET"), credentials: "same-origin", cache: "no-store",
    headers: { "Content-Type": "application/json", ...(csrf ? { "X-CSRFToken": csrf } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (response.status === 401 || response.status === 403) throw new Error("Your platform admin session has expired.");
  if (!response.ok) throw new Error("Could not complete this request. Please try again.");
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export function PlatformAdminLogin({ adminPath }: { adminPath: string }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [keep, setKeep] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const router = useRouter();

  async function submit(event: FormEvent) {
    event.preventDefault(); setError(""); setBusy(true);
    try {
      const csrf = await getCsrfToken();
      const response = await fetch("/api/platform-admin/login/", {
        method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
        body: JSON.stringify({ username, password, keep_signed_in: keep }),
      });
      if (!response.ok) throw new Error("Unable to log in with provided credentials.");
      router.replace(`${adminPath}/dashboard`); router.refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to log in with provided credentials."); }
    finally { setBusy(false); }
  }

  return <main className="platform-login-page">
    <div className="platform-login-layout">
      <section className="platform-login-intro" aria-label="Platform administration">
        <div className="platform-login-topline"><div className="platform-login-brand"><span><Shield size={21} /></span><b>Shule Konnect</b></div><a className="platform-login-cancel" href="/">Cancel <X size={15} /></a></div>
        <div className="platform-login-intro-copy">
          <span className="platform-login-eyebrow"><span /> PRIVATE ADMINISTRATION</span>
          <h1>Manage the platform with clarity.</h1>
          <p>Review school requests and monitor platform activity from one secure workspace.</p>
          <div className="platform-login-points">
            <div><span><ClipboardList size={19} /></span><p><strong>School requests</strong><small>Review and respond to incoming applications.</small></p></div>
            <div><span><BarChart3 size={19} /></span><p><strong>Platform insights</strong><small>See service wide trends at a glance.</small></p></div>
          </div>
        </div>
        <div className="platform-login-footnote"><ShieldCheck size={17} /> Restricted access for platform superusers</div>
      </section>
      <section className="platform-login-form-side">
        <form className="platform-login-card" onSubmit={submit}>
          <div className="platform-login-form-heading">
            <div className="platform-login-mark" aria-hidden="true"><LockKeyhole size={24} /></div>
            <span className="platform-login-access-tag"><ShieldCheck size={14} /> PLATFORM SUPERUSER ACCESS</span>
          </div>
          <div className="platform-login-title"><p className="platform-kicker">ADMINISTRATOR SIGN IN</p><h2>Sign in to your platform account</h2><p className="platform-muted">Use your platform superuser credentials.</p></div>
          <label htmlFor="platform-username">Username or email<input id="platform-username" autoComplete="username" autoCapitalize="none" required value={username} onChange={(e) => setUsername(e.target.value)} /></label>
          <label htmlFor="platform-password">Password<span className="platform-password-wrap"><input id="platform-password" type={showPassword ? "text" : "password"} autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /><button className="platform-password-toggle" type="button" aria-label={showPassword ? "Hide password" : "Show password"} aria-pressed={showPassword} onClick={() => setShowPassword((visible) => !visible)}>{showPassword ? <EyeOff size={18} /> : <Eye size={18} />}</button></span></label>
          <label className="platform-check"><input type="checkbox" checked={keep} onChange={(e) => setKeep(e.target.checked)} /> Keep me signed in</label>
          {error && <p className="platform-error" role="alert">{error}</p>}
          <button className="platform-primary platform-login-submit" disabled={busy}>{busy ? "Signing in…" : <>Sign in securely <ArrowRight size={17} /></>}</button>
          <p className="platform-login-security"><LockKeyhole size={14} /> Your session is protected with secure sign in.</p>
        </form>
        <p className="platform-login-copyright">Shule Konnect · Platform administration</p>
      </section>
    </div>
  </main>;
}

export type AdminPage = "overview" | "requests" | "schools" | "school-detail" | "settings";
export type SchoolRecord = {
  id: number; name: string; code: string; town: string; level: string; ownership: string;
  contact_name: string; position: string; phone: string; email: string; status: "active" | "suspended";
  created_at: string; request_id: number | null;
};

export function PlatformAdminDashboard({ adminPath, page = "overview", schoolId, initialSummary = null }: { adminPath: string; page?: AdminPage; schoolId?: number; initialSummary?: Summary | null }) {
  const router = useRouter();
  const [summary, setSummary] = useState<Summary | null>(initialSummary);
  const [adminUsername, setAdminUsername] = useState("");
  const [rows, setRows] = useState<RequestRecord[]>([]);
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [status, setStatus] = useState("");
  const [ownership, setOwnership] = useState("");
  const [schoolType, setSchoolType] = useState("");
  const [town, setTown] = useState("");
  const [selected, setSelected] = useState<RequestRecord | null>(null);
  const [confirm, setConfirm] = useState<"approved" | "rejected" | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLoadError = useCallback((err: unknown) => {
    const message = err instanceof Error ? err.message : "Could not load platform data.";
    setError(message);
    if (message.includes("session has expired")) router.replace(`${adminPath}/login`);
  }, [adminPath, router]);

  const loadSummary = useCallback(async () => {
    try {
      const totals = await adminFetch<Summary>("summary/");
      setSummary(totals);
      setAdminUsername(totals.admin_username);
      setError("");
    } catch (err) {
      handleLoadError(err);
    }
  }, [handleLoadError]);

  const loadRequests = useCallback(async () => {
    if (page !== "requests") return;
    try {
      const list = await adminFetch<RequestPage>(`requests/?q=${encodeURIComponent(debouncedQuery)}&status=${encodeURIComponent(status)}&ownership=${encodeURIComponent(ownership)}&school_type=${encodeURIComponent(schoolType)}&town=${encodeURIComponent(town)}&page_size=100`);
      setRows(list.results);
      setError("");
    } catch (err) {
      handleLoadError(err);
    }
  }, [debouncedQuery, handleLoadError, ownership, page, schoolType, status, town]);

  useEffect(() => { if (!summary) void loadSummary(); }, [loadSummary, summary]);
  useEffect(() => { void loadRequests(); }, [loadRequests]);
  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedQuery(query), 250);
    return () => window.clearTimeout(timer);
  }, [query]);
  useEffect(() => {
    if (page === "requests") {
      const linkedRequestQuery = new URLSearchParams(window.location.search).get("q");
      if (linkedRequestQuery) setQuery(linkedRequestQuery);
    }
  }, [page]);
  const townOptions = useMemo(() => summary?.towns ?? [], [summary]);

  async function logout() {
    try {
      await adminFetch("logout/", {});
      router.replace(`${adminPath}/login`);
      router.refresh();
    } catch (err) {
      const message = err instanceof Error ? err.message : "";
      if (message.includes("session has expired")) {
        router.replace(`${adminPath}/login`);
        router.refresh();
      } else {
        setError("Could not log out right now. Check your connection and try again.");
      }
    }
  }
  async function updateStatus() {
    if (!selected || !confirm) return;
    setBusy(true); setError("");
    try {
      const updated = await adminFetch<RequestRecord>(`requests/${selected.id}/status/`, { status: confirm });
      setSelected(updated); setConfirm(null); await Promise.all([loadSummary(), loadRequests()]);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not update request."); }
    finally { setBusy(false); }
  }
  async function openDetails(record: RequestRecord) {
    setError(""); setConfirm(null);
    try { setSelected(await adminFetch<RequestRecord>(`requests/${record.id}/`)); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not load request details."); }
  }

  const pageTitle: Record<AdminPage, string> = {
    overview: "Overview", requests: "School requests", schools: "Schools",
    "school-detail": "School details", settings: "Settings",
  };
  const newSchoolsCount = summary?.new_schools_per_month.reduce((total, item) => total + item.count, 0) ?? 0;

  return <main className="platform-shell">
    <aside className={`platform-sidebar ${mobileOpen ? "is-open" : ""}`}>
      <a className="platform-brand" href={`${adminPath}/dashboard`}><span><Shield size={20} /></span><b>Shule Konnect<small>Platform administration</small></b></a>
      <p className="platform-nav-label">WORKSPACE</p>
      <nav aria-label="Platform admin navigation"><a className={page === "overview" ? "active" : ""} href={`${adminPath}/dashboard`} onClick={() => setMobileOpen(false)}><BarChart3 size={18} />Overview</a><a className={page === "requests" ? "active" : ""} href={`${adminPath}/requests`} onClick={() => setMobileOpen(false)}><ClipboardList size={18} />School requests{summary?.requests.pending ? <span className="platform-nav-count">{summary.requests.pending}</span> : null}</a><a className={page === "schools" || page === "school-detail" ? "active" : ""} href={`${adminPath}/schools`} onClick={() => setMobileOpen(false)}><Building2 size={18} />Schools</a></nav>
      <p className="platform-nav-label platform-nav-label-settings">PREFERENCES</p><nav aria-label="Account settings"><a className={page === "settings" ? "active" : ""} href={`${adminPath}/settings`} onClick={() => setMobileOpen(false)}><SlidersHorizontal size={18} />Settings</a></nav>
      <div className="platform-sidebar-account"><div className="platform-account-identity"><span className="platform-account-avatar"><UserRound size={17} /></span><span><small>Signed in as</small><strong title={adminUsername}>{adminUsername || "Loading username…"}</strong></span></div><button type="button" className="platform-logout" onClick={logout}><LogOut size={17} />Log out</button></div>
    </aside>
    <section className="platform-main">
      <header className="platform-topbar"><button className="platform-menu" aria-label="Toggle navigation" onClick={() => setMobileOpen(!mobileOpen)}><Menu /></button><div><p className="platform-kicker">PLATFORM ADMINISTRATION</p><h1>{pageTitle[page]}</h1><p className="platform-topbar-subtitle">{page === "overview" ? "A clear view of school onboarding and platform activity." : page === "requests" ? "Review school applications and follow their progress." : page === "settings" ? "Manage your platform administrator profile and security." : "Manage schools registered on the platform."}</p></div><button className="platform-logout-mobile" onClick={logout}><LogOut size={17} />Log out</button></header>
      {error && <p className="platform-error platform-banner" role="alert">{error}</p>}
      {page === "overview" && <section id="overview" className="platform-section">
        <div className="platform-overview-heading"><div><p className="platform-kicker">SCHOOL ONBOARDING</p><h2>Request activity</h2></div><span className="platform-live-label"><span /> Live totals</span></div>
        <div className="platform-stat-grid">{([ ["Total requests", summary?.requests.total, Building2, "total"], ["Pending review", summary?.requests.pending, Clock3, "pending"], ["Approved", summary?.requests.approved, CircleCheck, "approved"], ["Rejected", summary?.requests.rejected, CircleX, "rejected"] ] as const).map(([label, count, Icon, style]) => <article className={`platform-stat platform-stat-${style}`} key={label}><span className="platform-stat-icon"><Icon size={19} /></span><span className="platform-stat-label">{label}</span><strong>{count ?? "—"}</strong><small>{style === "total" ? "All submitted requests" : style === "pending" ? "Awaiting a decision" : style === "approved" ? "Accepted applications" : "Declined applications"}</small></article>)}</div>
        <div className="platform-school-stats"><article><Building2 size={18} /><span>Active schools</span><strong>{summary?.schools.active ?? "—"}</strong></article><article><CircleX size={18} /><span>Suspended schools</span><strong>{summary?.schools.suspended ?? "—"}</strong></article><article><CircleCheck size={18} /><span>New schools, last 12 months</span><strong>{newSchoolsCount}</strong></article></div>
        <div className="platform-charts">
          <article className="platform-panel platform-chart-wide"><div className="platform-panel-heading"><div><h3>Requests per month</h3><p>School applications received over time</p></div><span>LAST 12 MONTHS</span></div><MonthlyChart rows={summary?.requests_per_month ?? []} /></article>
          <article className="platform-panel platform-chart-wide"><div className="platform-panel-heading"><div><h3>New schools per month</h3><p>Approved requests registered as schools</p></div><span>LAST 12 MONTHS</span></div><MonthlyChart rows={summary?.new_schools_per_month ?? []} /></article>
          <article className="platform-panel"><div className="platform-panel-heading"><div><h3>Ownership</h3><p>Public and private schools</p></div></div><OwnershipChart rows={summary?.ownership ?? []} /></article>
          <article className="platform-panel"><div className="platform-panel-heading"><div><h3>School type</h3><p>Applications by category</p></div></div><Bars rows={(summary?.school_types ?? []).map((item) => ({ label: item.label, count: item.count }))} /></article>
          <article className="platform-panel platform-town-panel"><div className="platform-panel-heading"><div><h3>Requests by town</h3><p>Where applications are coming from</p></div></div><Bars rows={(summary?.towns ?? []).map((item) => ({ label: item.town, count: item.count }))} /></article>
        </div>
      </section>}
      {page === "requests" && <section id="requests" className="platform-section platform-requests">
        <div className="platform-section-heading"><div><p className="platform-kicker">INTAKE</p><h2>School requests</h2><p>Review applications and update their status.</p></div><span className="platform-results-count">{rows.length} {rows.length === 1 ? "request" : "requests"} shown</span></div>
        <div className="platform-filter-card"><div className="platform-filter-heading"><SlidersHorizontal size={16} /><span>Search and filters</span></div><div className="platform-filters"><label className="platform-search"><Search size={17} /><input aria-label="Search school requests" placeholder="Search school, contact or email" value={query} onChange={(e) => setQuery(e.target.value)} /></label>
          <select aria-label="Filter by status" value={status} onChange={(e) => setStatus(e.target.value)}><option value="">All statuses</option><option value="pending">Pending</option><option value="approved">Approved</option><option value="rejected">Rejected</option></select>
          <select aria-label="Filter by ownership" value={ownership} onChange={(e) => setOwnership(e.target.value)}><option value="">All ownership</option><option value="public">Public</option><option value="private">Private</option></select>
          <select aria-label="Filter by school type" value={schoolType} onChange={(e) => setSchoolType(e.target.value)}><option value="">All school types</option>{summary?.school_types.map((type) => <option key={type.school_type} value={type.school_type}>{type.label}</option>)}</select>
          <select aria-label="Filter by town" value={town} onChange={(e) => setTown(e.target.value)}><option value="">All towns</option>{townOptions.map((item) => <option key={item.town} value={item.town}>{item.town}</option>)}</select>
        </div></div>
        <div className="platform-table-wrap"><table className="platform-table"><thead><tr><th>School</th><th>Town</th><th>Type</th><th>Ownership</th><th>Status</th><th>Received</th><th><span className="sr-only">Details</span></th></tr></thead><tbody>
          {rows.map((row) => <tr key={row.id}><td><strong>{row.school_name}</strong><small>{row.contact_name}</small></td><td>{row.town}</td><td>{labelCase(row.school_type)}</td><td>{labelCase(row.ownership)}</td><td><span className={`platform-status status-${row.status}`}>{labelCase(row.status)}</span></td><td>{new Date(row.created_at).toLocaleDateString()}</td><td><button className="platform-text-button" onClick={() => void openDetails(row)}>Details</button></td></tr>)}
          {!rows.length && <tr><td colSpan={7} className="platform-empty">{query || status || ownership || schoolType || town ? "No requests match these filters." : "No school requests have been received yet."}</td></tr>}
        </tbody></table></div>
      </section>}
      {page === "schools" && <PlatformAdminSchools adminPath={adminPath} />}
      {page === "school-detail" && schoolId && <PlatformAdminSchoolDetail adminPath={adminPath} schoolId={schoolId} />}
      {page === "settings" && <PlatformAdminSettings />}
    </section>
    {selected && <div className="platform-overlay" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setSelected(null); }}><section className="platform-detail" role="dialog" aria-modal="true" aria-labelledby="platform-detail-title"><div className="platform-detail-head"><div><p className="platform-kicker">SCHOOL REQUEST</p><h2 id="platform-detail-title">{selected.school_name}</h2></div><button className="platform-icon-button" aria-label="Close details" onClick={() => setSelected(null)}><X /></button></div>
      <dl className="platform-detail-grid">{[["Town or county", selected.town], ["School type", labelCase(selected.school_type)], ["Ownership", labelCase(selected.ownership)], ["Contact name", selected.contact_name], ["Position", selected.position], ["Phone", selected.phone], ["Email", selected.email], ["Learners estimate", selected.learners_estimate?.toLocaleString() || "Not provided"], ["Status", labelCase(selected.status)], ["Received", new Date(selected.created_at).toLocaleString()]].map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
      {selected.message && <div className="platform-message"><strong>Message</strong><p>{selected.message}</p></div>}
      {confirm ? <div className="platform-confirm" role="group" aria-label="Confirm request decision"><p>Confirm that you want to mark this request as {confirm}?</p><button className="platform-primary" disabled={busy} onClick={updateStatus}>Confirm {confirm}</button><button className="platform-secondary" onClick={() => setConfirm(null)}>Cancel</button></div> : <div className="platform-detail-actions"><button className="platform-primary" disabled={selected.status === "approved"} onClick={() => setConfirm("approved")}><Check size={17} />Approve</button><button className="platform-secondary" disabled={selected.status === "rejected"} onClick={() => setConfirm("rejected")}>Reject</button></div>}
    </section></div>}
  </main>;
}

function PlatformAdminSchools({ adminPath }: { adminPath: string }) {
  const [records, setRecords] = useState<SchoolRecord[]>([]);
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedQuery(query), 250);
    return () => window.clearTimeout(timer);
  }, [query]);
  useEffect(() => {
    let current = true;
    const params = new URLSearchParams({ q: debouncedQuery, status });
    adminFetch<{ results: SchoolRecord[] }>(`schools/?${params}`)
      .then((data) => { if (current) { setRecords(data.results); setError(""); } })
      .catch((err) => { if (current) setError(err instanceof Error ? err.message : "Could not load schools."); });
    return () => { current = false; };
  }, [debouncedQuery, status]);

  return <section className="platform-section platform-requests">
    <div className="platform-section-heading"><div><p className="platform-kicker">SCHOOL DIRECTORY</p><h2>Schools</h2><p>Registered schools and their current status.</p></div><span className="platform-results-count">{records.length} {records.length === 1 ? "school" : "schools"}</span></div>
    {error && <p className="platform-error" role="alert">{error}</p>}
    <div className="platform-filter-card"><div className="platform-filter-heading"><SlidersHorizontal size={16} /><span>Search and filters</span></div><div className="platform-filters"><label className="platform-search"><Search size={17} /><input aria-label="Search schools" placeholder="Search name, code, town or contact" value={query} onChange={(event) => setQuery(event.target.value)} /></label><select aria-label="Filter schools by status" value={status} onChange={(event) => setStatus(event.target.value)}><option value="">All statuses</option><option value="active">Active</option><option value="suspended">Suspended</option></select></div></div>
    <div className="platform-table-wrap"><table className="platform-table"><thead><tr><th>School</th><th>Code</th><th>Town</th><th>Level</th><th>Ownership</th><th>Status</th><th>Created</th><th></th></tr></thead><tbody>
      {records.map((school) => <tr key={school.id}><td><strong>{school.name}</strong><small>{school.contact_name}</small></td><td>{school.code}</td><td>{school.town}</td><td>{labelCase(school.level)}</td><td>{labelCase(school.ownership)}</td><td><span className={`platform-status status-${school.status}`}>{labelCase(school.status)}</span></td><td>{new Date(school.created_at).toLocaleDateString()}</td><td><a className="platform-text-button platform-details-link" href={`${adminPath}/schools/${school.id}`}>Details</a></td></tr>)}
      {!records.length && <tr><td colSpan={8} className="platform-empty">{query || status ? "No schools match these filters." : "No schools have been registered yet. Approve a school request to add one."}</td></tr>}
    </tbody></table></div>
  </section>;
}

function PlatformAdminSchoolDetail({ adminPath, schoolId }: { adminPath: string; schoolId: number }) {
  const router = useRouter();
  const [record, setRecord] = useState<SchoolRecord | null>(null);
  const [form, setForm] = useState<Partial<SchoolRecord>>({});
  const [confirmStatus, setConfirmStatus] = useState<"active" | "suspended" | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [accountUsername, setAccountUsername] = useState<string | null>(null);
  const [newUsername, setNewUsername] = useState("");
  const [newPassword, setNewPassword] = useState("");

  useEffect(() => {
    adminFetch<SchoolRecord>(`schools/${schoolId}/`).then((school) => { setRecord(school); setForm(school); })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load this school."));
    adminFetch<{ username: string | null }>(`schools/${schoolId}/admin-account/`).then((data) => setAccountUsername(data.username)).catch(() => {});
  }, [schoolId]);

  async function createAccount(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const data = await adminFetch<{ username: string; school_code: string }>(`schools/${schoolId}/admin-account/`, { username: newUsername, password: newPassword }, "POST");
      setAccountUsername(data.username); setNewPassword(""); setNotice(`Account created. Give ${data.username} the school code ${data.school_code} and password through a secure channel.`);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not create the school admin account."); }
    finally { setBusy(false); }
  }

  async function save(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const updated = await adminFetch<SchoolRecord>(`schools/${schoolId}/`, {
        name: form.name, town: form.town, level: form.level, ownership: form.ownership,
        contact_name: form.contact_name, position: form.position, phone: form.phone, email: form.email,
      }, "PATCH");
      setRecord(updated); setForm(updated); setNotice("School details saved.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save school details."); }
    finally { setBusy(false); }
  }
  async function changeStatus() {
    if (!confirmStatus) return;
    setBusy(true); setError("");
    try {
      const updated = await adminFetch<SchoolRecord>(`schools/${schoolId}/status/`, { status: confirmStatus });
      setRecord(updated); setForm(updated); setConfirmStatus(null); setNotice(`School ${confirmStatus === "active" ? "reactivated" : "suspended"}.`);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not update school status."); }
    finally { setBusy(false); }
  }
  function field<K extends keyof SchoolRecord>(key: K, value: SchoolRecord[K]) { setForm((old) => ({ ...old, [key]: value })); }

  if (!record) return <section className="platform-section platform-school-editor"><div className="platform-panel">{error || "Loading school details…"}</div></section>;
  return <section className="platform-section platform-school-editor">
    <a className="platform-back-link" href={`${adminPath}/schools`}>← Back to schools</a>
    <div className="platform-section-heading platform-school-detail-heading"><div><p className="platform-kicker">SCHOOL RECORD · {record.code}</p><h2>{record.name}</h2><p>{record.town} <span className={`platform-status status-${record.status}`}>{labelCase(record.status)}</span></p></div>{record.request_id && <a className="platform-secondary platform-request-link" href={`${adminPath}/requests?q=${encodeURIComponent(record.name)}`}>View original request</a>}</div>
    <form className="platform-panel platform-school-edit-form" onSubmit={save}>
      <div className="platform-panel-heading"><div><h3>School details</h3><p>Update the school contact and classification information.</p></div></div>
      <div className="platform-school-fields">
        <label>School name<input required maxLength={160} value={form.name ?? ""} onChange={(e) => field("name", e.target.value)} /></label>
        <label>Town or county<input required maxLength={120} value={form.town ?? ""} onChange={(e) => field("town", e.target.value)} /></label>
        <label>School level<select value={form.level ?? "primary"} onChange={(e) => field("level", e.target.value)}><option value="primary">Primary</option><option value="junior">Junior</option><option value="secondary">Secondary</option><option value="other">Other</option></select></label>
        <label>Ownership<select value={form.ownership ?? "public"} onChange={(e) => field("ownership", e.target.value)}><option value="public">Public</option><option value="private">Private</option></select></label>
        <label>Contact name<input required maxLength={120} value={form.contact_name ?? ""} onChange={(e) => field("contact_name", e.target.value)} /></label>
        <label>Position<input required maxLength={120} value={form.position ?? ""} onChange={(e) => field("position", e.target.value)} /></label>
        <label>Phone<input required maxLength={15} value={form.phone ?? ""} onChange={(e) => field("phone", e.target.value)} /></label>
        <label>Email<input type="email" required maxLength={254} value={form.email ?? ""} onChange={(e) => field("email", e.target.value)} /></label>
      </div>
      {error && <p className="platform-error" role="alert">{error}</p>}{notice && <p className="platform-success" role="status">{notice}</p>}
      <div className="platform-detail-actions"><button className="platform-primary" disabled={busy}>{busy ? "Saving…" : "Save changes"}</button>{record.status === "active" ? <button type="button" className="platform-secondary platform-danger-action" onClick={() => setConfirmStatus("suspended")}>Suspend school</button> : <button type="button" className="platform-secondary" onClick={() => setConfirmStatus("active")}>Reactivate school</button>}</div>
    </form>
    <section className="platform-panel platform-school-edit-form"><div className="platform-panel-heading"><div><h3>School admin account</h3><p>Create the first account for this school. Share its credentials securely.</p></div></div>
      {accountUsername ? <p>Account username: <strong>{accountUsername}</strong></p> : record.status !== "active" ? <p>Reactivate this school before creating its first account.</p> : <form onSubmit={createAccount} className="platform-school-fields"><label>Username<input required maxLength={150} autoComplete="off" value={newUsername} onChange={(e) => setNewUsername(e.target.value)} /></label><label>Initial password<input required minLength={12} type="password" autoComplete="new-password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} /></label><button className="platform-primary" disabled={busy}>{busy ? "Creating…" : "Create school account"}</button></form>}
    </section>
    {confirmStatus && <div className="platform-inline-confirm" role="group" aria-label="Confirm school status change"><p>Confirm {confirmStatus === "active" ? "reactivating" : "suspending"} <strong>{record.name}</strong>?</p><button className="platform-primary" disabled={busy} onClick={changeStatus}>Confirm</button><button className="platform-secondary" onClick={() => setConfirmStatus(null)}>Cancel</button></div>}
    <p className="platform-school-created">Registered {new Date(record.created_at).toLocaleDateString()}</p>
  </section>;
}

type AdminProfile = { username: string; first_name: string; last_name: string; email: string };
function PlatformAdminSettings() {
  const [profile, setProfile] = useState<AdminProfile | null>(null);
  const [profileForm, setProfileForm] = useState({ first_name: "", last_name: "", email: "" });
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    adminFetch<AdminProfile>("settings/profile/").then((data) => {
      setProfile(data); setProfileForm({ first_name: data.first_name, last_name: data.last_name, email: data.email });
    }).catch((err) => setError(err instanceof Error ? err.message : "Could not load profile settings."));
  }, []);
  async function saveProfile(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try { const data = await adminFetch<AdminProfile>("settings/profile/", profileForm, "PATCH"); setProfile(data); setNotice("Profile updated."); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not update profile."); }
    finally { setBusy(false); }
  }
  async function savePassword(event: FormEvent) {
    event.preventDefault(); setError(""); setNotice("");
    if (newPassword !== confirmPassword) { setError("The new passwords do not match."); return; }
    setBusy(true);
    try {
      await adminFetch("settings/password/", { current_password: currentPassword, new_password: newPassword });
      setCurrentPassword(""); setNewPassword(""); setConfirmPassword(""); setNotice("Password updated.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not update password."); }
    finally { setBusy(false); }
  }
  return <section className="platform-section platform-settings">
    <div className="platform-section-heading"><div><p className="platform-kicker">ACCOUNT</p><h2>Settings</h2><p>Update your profile information and sign-in password.</p></div></div>
    {error && <p className="platform-error platform-banner" role="alert">{error}</p>}{notice && <p className="platform-success" role="status">{notice}</p>}
    <form className="platform-panel platform-settings-card" onSubmit={saveProfile}><div className="platform-panel-heading"><div><h3>Profile</h3><p>Administrator account details.</p></div></div>
      <label>Username<input readOnly value={profile?.username ?? ""} /></label>
      <div className="platform-school-fields"><label>First name<input maxLength={150} value={profileForm.first_name} onChange={(e) => setProfileForm({ ...profileForm, first_name: e.target.value })} /></label><label>Last name<input maxLength={150} value={profileForm.last_name} onChange={(e) => setProfileForm({ ...profileForm, last_name: e.target.value })} /></label><label className="platform-field-wide">Email<input type="email" value={profileForm.email} onChange={(e) => setProfileForm({ ...profileForm, email: e.target.value })} /></label></div>
      <button className="platform-primary" disabled={busy || !profile}>{busy ? "Saving…" : "Save profile"}</button>
    </form>
    <form className="platform-panel platform-settings-card" onSubmit={savePassword}><div className="platform-panel-heading"><div><h3>Change password</h3><p>Choose a strong password you do not use elsewhere.</p></div></div>
      <label>Current password<input type="password" autoComplete="current-password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} /></label>
      <div className="platform-school-fields"><label>New password<input type="password" autoComplete="new-password" minLength={8} required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} /></label><label>Confirm new password<input type="password" autoComplete="new-password" minLength={8} required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} /></label></div>
      <button className="platform-primary" disabled={busy}>{busy ? "Updating…" : "Update password"}</button>
    </form>
  </section>;
}

function labelCase(value: string) { return value.charAt(0).toUpperCase() + value.slice(1); }
function Bars({ rows }: { rows: { label: string; count: number }[] }) {
  const max = Math.max(0, ...rows.map((row) => row.count));
  if (!max) return <p className="platform-chart-empty">No request data yet.</p>;
  return <div className="platform-bars">{rows.filter((r) => r.count > 0).slice(0, 12).map((row) => <div key={row.label} className="platform-bar-row"><span title={row.label}>{row.label}</span><div><i style={{ width: `${Math.max(3, row.count / max * 100)}%` }} /></div><b>{row.count}</b></div>)}</div>;
}
function MonthlyChart({ rows }: { rows: Summary["requests_per_month"] }) {
  const max = Math.max(0, ...rows.map((r) => r.count));
  if (!max) return <p className="platform-chart-empty">No requests recorded in the last 12 months.</p>;
  const points = rows.map((r, i) => `${16 + i * 368 / Math.max(1, rows.length - 1)},${118 - r.count / max * 94}`).join(" ");
  return <div className="platform-line-chart"><svg viewBox="0 0 400 145" role="img" aria-label="School requests per month"><line x1="12" y1="120" x2="388" y2="120" /><polyline points={points} />{rows.map((r, i) => <circle key={r.month} cx={16 + i * 368 / Math.max(1, rows.length - 1)} cy={118 - r.count / max * 94} r="3" />)}</svg><div>{rows.filter((_, i) => i % 2 === 0).map((r) => <span key={r.month}>{r.label.slice(0, 3)}</span>)}</div></div>;
}
function OwnershipChart({ rows }: { rows: Summary["ownership"] }) {
  const total = rows.reduce((sum, row) => sum + row.count, 0);
  if (!total) return <p className="platform-chart-empty">No request data yet.</p>;
  const pub = rows.find((r) => r.ownership === "public")?.count ?? 0;
  const percent = pub / total * 100;
  return <div className="platform-donut-layout"><div className="platform-donut" style={{ background: `conic-gradient(#0f766e ${percent}%, #c9a227 0)` }}><span>{total}</span></div><ul><li><i className="donut-public" />Public <b>{pub}</b></li><li><i className="donut-private" />Private <b>{total - pub}</b></li></ul></div>;
}
