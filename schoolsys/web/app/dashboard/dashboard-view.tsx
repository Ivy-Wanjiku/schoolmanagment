"use client";
import { useRouter } from "next/navigation";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, Assignment, Me, Work } from "../../lib/api";
import { BookOpenCheck, ClipboardList, GraduationCap, Users, WalletCards, School, UserRound, UserRoundCheck } from "lucide-react";

export default function Dashboard({ initialUser, initialAssignments }: { initialUser: Me; initialAssignments: Assignment[] | null }) {
  const router = useRouter();
  const me = initialUser;
  const [items, setItems] = useState<Assignment[] | undefined>(initialAssignments ?? undefined);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setItems(await api<Assignment[]>("assignments"));
    } catch (err) {
      setError((err as Error).message);
    }
  }, []);

  useEffect(() => {
    if (items === undefined) void load();
  }, [items, load]);

  async function logout() {
    try {
      await api("logout", {});
      router.replace("/login");
    } catch {
      setError("We could not end your session. Please try again.");
    }
  }

  if (!me) return <main className="dashboard-main">{error ? <p className="error" role="alert">We could not load your dashboard. Please try again.</p> : <div className="dashboard-skeleton" role="status" aria-label="Loading dashboard"><span/><span/><span/></div>}</main>;

  const roleLabels: Record<Me["role"], string> = {
    admin: "School administrator",
    teacher: "Teacher",
    parent: "Parent",
    learner: "Learner",
  };
  const summariesByRole = {
    admin: [
      { label: "Learners", value: me.learners.length, icon: GraduationCap },
      { label: "Classes", value: me.classrooms.length, icon: Users },
      { label: "Parents", value: me.parents?.length ?? 0, icon: UserRound },
      { label: "Teachers", value: me.teachers?.length ?? 0, icon: UserRoundCheck },
      { label: "Assignments", value: items?.length ?? 0, icon: ClipboardList },
    ],
    teacher: [
      { label: "My classes", value: me.classrooms.length, icon: Users },
      { label: "Assignments", value: items?.length ?? 0, icon: ClipboardList },
      { label: "Learners", value: me.learners.length, icon: GraduationCap },
    ],
    parent: [
      { label: "Linked learners", value: me.learners.length, icon: Users },
      { label: "Assignments", value: items?.length ?? 0, icon: ClipboardList },
      { label: "School portal", value: "Active", icon: BookOpenCheck },
    ],
    learner: [
      { label: "Assignments", value: items?.length ?? 0, icon: ClipboardList },
      { label: "Class", value: me.learners[0]?.classroom ?? "—", icon: GraduationCap },
      { label: "School portal", value: "Active", icon: BookOpenCheck },
    ],
  };
  const summaries = summariesByRole[me.role];

  if (!summaries) {
    return <main className="dashboard-main"><p className="error" role="alert">This account does not have a valid school role. Ask a school administrator to assign one.</p></main>;
  }

  const greeting = me.role === "admin" ? "School overview" : `Welcome, ${me.name}`;

  return (
    <>
      <header className="dashboard-header">
        <div><strong>{me.name}</strong><span className="role-badge">{roleLabels[me.role]}</span></div>
        <button className="quiet" onClick={logout}>Log out</button>
      </header>
      <main className="dashboard-main">
        <div className="dashboard-welcome"><div><p className="eyebrow">{roleLabels[me.role]}</p><h1>{greeting}</h1><p className="meta">Here is a summary of your school portal.</p></div>{me.role === "admin" && <span className="dashboard-admin-mark"><WalletCards size={18}/> School admin portal</span>}</div>
        <section className={`dashboard-stats${me.role === "admin" ? " dashboard-stats-admin" : ""}`} aria-label="Dashboard summary">
          {summaries.map(({label, value, icon: Icon}) => <article className="dashboard-stat" key={label}><span className="icon-box"><Icon size={21}/></span><div><span>{label}</span><strong>{value}</strong></div></article>)}
        </section>
        <div className="dashboard-section-title"><h2>{me.role === "admin" ? "School activity" : "Assignments"}</h2>{me.role === "admin" && <span className="dashboard-scope">Current school</span>}</div>
        {me.role === "admin" && <section className="admin-directory" aria-label="School directory">
          <article className="admin-directory-card">
            <div className="admin-directory-heading"><span className="icon-box"><School size={20}/></span><div><h3>Classes</h3><p>{me.classrooms.length} classes</p></div></div>
            {me.classrooms.length ? <ul>{me.classrooms.map((room) => <li key={room.id}>{room.name}<span>{me.learners.filter((learner) => learner.classroom === room.name).length} learners</span></li>)}</ul> : <p className="meta">No classes added yet.</p>}
          </article>
          <article className="admin-directory-card">
            <div className="admin-directory-heading"><span className="icon-box"><GraduationCap size={20}/></span><div><h3>Learners</h3><p>School learner list</p></div></div>
            {me.learners.length ? <ul>{me.learners.map((learner) => <li key={learner.id}>{learner.name}<span>{learner.classroom}</span></li>)}</ul> : <p className="meta">No learners added yet.</p>}
          </article>
          <article className="admin-directory-card">
            <div className="admin-directory-heading"><span className="icon-box"><UserRound size={20}/></span><div><h3>Parents</h3><p>Parent accounts and linked learners</p></div></div>
            {me.parents?.length ? <ul>{me.parents.map((parent) => <li key={parent.email || parent.name}>{parent.name}<span>{parent.learners.length ? parent.learners.join(", ") : "No learners linked"}</span></li>)}</ul> : <p className="meta">No parent accounts added yet.</p>}
          </article>
          <article className="admin-directory-card">
            <div className="admin-directory-heading"><span className="icon-box"><UserRoundCheck size={20}/></span><div><h3>Teachers</h3><p>Staff and assigned classes</p></div></div>
            {me.teachers?.length ? <ul>{me.teachers.map((teacher) => <li key={teacher.email || teacher.name}>{teacher.name}<span>{teacher.classrooms.join(", ") || "No class assigned"}</span></li>)}</ul> : <p className="meta">No teacher accounts added yet.</p>}
          </article>
        </section>}
        {error && <p className="error" role="alert">{error}</p>}
        {me.role === "teacher" && <NewAssignment rooms={me.classrooms} done={load} />}
        {items?.length === 0 && <div className="dashboard-empty"><ClipboardList size={24}/><strong>No assignments yet</strong><p>New assignments will appear here when they are available.</p></div>}
        {items?.map((a) => (
          <article className="card" key={a.id}>
            <h2>{a.title}</h2>
            <p className="meta">{a.classroom} · Due {new Date(a.due_date).toLocaleDateString("en-KE", { dateStyle: "medium" })}</p>
            <p>{a.instructions}</p>
            {me.role === "teacher" && <Marking id={a.id} count={a.submitted ?? 0} />}
            {me.role === "learner" && <Answer id={a.id} work={a.work?.[0]} done={load} />}
            {me.role === "parent" && a.work?.map((w) => (
              <div key={w.learner}>
                <p className={w.answer ? "good" : "error"}>{w.learner}: {w.answer ? "Submitted" : "Not submitted"}</p>
                {w.feedback && <p className="note">Teacher: {w.feedback}</p>}
              </div>
            ))}
          </article>
        ))}
      </main>
    </>
  );
}

/** Posts a form, then resets it. Shows the server's message if it fails. */
function ActionForm({ path, button, done, children }: {
  path: string; button: string; done: () => void; children: React.ReactNode;
}) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    setBusy(true);
    setError("");
    try {
      await api(path, Object.fromEntries(new FormData(form)));
      form.reset();
      done();
    } catch (err) {
      setError((err as Error).message);
    }
    setBusy(false);
  }

  return (
    <form onSubmit={submit}>
      {children}
      {error && <p className="error" role="alert">{error}</p>}
      <button disabled={busy}>{button}</button>
    </form>
  );
}

function NewAssignment({ rooms, done }: { rooms: Me["classrooms"]; done: () => void }) {
  return (
    <details className="card">
      <summary><strong>New assignment</strong></summary>
      <ActionForm path="assignments" button="Post assignment" done={done}>
        <label>Class
          <select name="classroom">{rooms.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</select>
        </label>
        <label>Title<input name="title" maxLength={120} required /></label>
        <label>Instructions<textarea name="instructions" rows={3} required /></label>
        <label>Due date<input name="due_date" type="date" required /></label>
      </ActionForm>
    </details>
  );
}

function Answer({ id, work, done }: { id: number; work?: NonNullable<Assignment["work"]>[number]; done: () => void }) {
  if (work?.feedback)
    return (<><p className="note">Your answer: {work.answer}</p><p className="good">Teacher: {work.feedback}</p></>);
  return (
    <ActionForm path={`assignments/${id}/submit`} button={work?.answer ? "Update answer" : "Submit answer"} done={done}>
      {work?.answer && <><p className="good">Submitted</p><p className="note">{work.answer}</p></>}
      <label>Your answer<textarea name="answer" rows={3} required /></label>
    </ActionForm>
  );
}

function Marking({ id, count }: { id: number; count: number }) {
  const [work, setWork] = useState<Work[]>();
  const load = () => api<Work[]>(`assignments/${id}/submissions`).then(setWork).catch(() => {});

  if (!work) return <button className="quiet" onClick={load}>View submissions ({count})</button>;
  if (!work.length) return <p className="meta">No submissions yet.</p>;
  return (
    <>
      {work.map((w) => (
        <section key={w.id}>
          <strong>{w.learner}</strong>
          <p className="note">{w.answer}</p>
          {w.feedback && <p className="good">Your feedback: {w.feedback}</p>}
          <ActionForm path={`submissions/${w.id}/feedback`} button="Save feedback" done={load}>
            <label>Feedback<input name="feedback" required /></label>
          </ActionForm>
        </section>
      ))}
    </>
  );
}
