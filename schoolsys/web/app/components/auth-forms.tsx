"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft, ArrowRight, BookOpenCheck, ClipboardCheck, Eye, EyeOff, GraduationCap, LockKeyhole, Users, WalletCards, X } from "lucide-react";
import { getCsrfToken } from "../../lib/api";
import { dashboardRoutes } from "../../lib/dashboard-routes";

type AuthMode = "login" | "create";
const OPEN_EVENT = "shule-connect:open-auth";

export function AuthTrigger({ mode, className, children }: {
  mode: AuthMode; className: string; children: ReactNode;
}) {
  return <button type="button" className={className} onClick={() => window.dispatchEvent(
    new CustomEvent(OPEN_EVENT, { detail: mode }),
  )}>{children}</button>;
}

export function AuthModalController() {
  const [mode, setMode] = useState<AuthMode | null>(null);
  const [step, setStep] = useState(1);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const lastTrigger = useRef<HTMLElement | null>(null);

  const close = useCallback(() => {
    if (dialogRef.current?.open) dialogRef.current.close();
    setMode(null);
    requestAnimationFrame(() => lastTrigger.current?.focus());
  }, []);

  useEffect(() => {
    function onOpen(event: Event) {
      const custom = event as CustomEvent<AuthMode>;
      lastTrigger.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
      setStep(1);
      setMode(custom.detail);
    }
    window.addEventListener(OPEN_EVENT, onOpen);
    return () => window.removeEventListener(OPEN_EVENT, onOpen);
  }, []);

  useEffect(() => {
    if (!mode) return;
    const dialog = dialogRef.current;
    if (dialog && !dialog.open) dialog.showModal();
    requestAnimationFrame(() => dialog?.querySelector<HTMLElement>("[data-autofocus]")?.focus());
    document.body.dataset.modalOpen = "true";
    return () => { delete document.body.dataset.modalOpen; };
  }, [mode, step]);

  return <dialog
    ref={dialogRef}
    className={`auth-dialog${mode === "login" ? " auth-dialog-login" : ""}`}
    aria-labelledby="auth-dialog-title"
    onCancel={(event) => { event.preventDefault(); close(); }}
    onClick={(event) => { if (event.target === event.currentTarget) close(); }}
  >
    <div className="auth-dialog-panel">
      <button className="auth-dialog-close" type="button" aria-label="Close dialog" onClick={close}><X size={21} /></button>
      {mode === "login" && <LoginForm inModal />}
      {mode === "create" && <>
        {step === 1 && <AudienceStep onChoose={() => setStep(2)} onLogin={() => setMode("login")} />}
        {step === 2 && <SchoolRequestForm onBack={() => setStep(1)} onSuccess={() => setStep(3)} />}
        {step === 3 && <section className="auth-confirmation" aria-live="polite">
          <p className="eyebrow">SCHOOL REQUEST</p>
          <h2 id="auth-dialog-title">Request sent</h2>
          <p>Request sent. We will contact you after reviewing it.</p>
          <button type="button" className="button button-primary" onClick={close}>Close</button>
        </section>}
      </>}
    </div>
  </dialog>;
}

function AudienceStep({ onChoose, onLogin }: { onChoose: () => void; onLogin: () => void }) {
  return <section className="auth-audience-step">
    <p className="eyebrow">GET STARTED</p>
    <h2 id="auth-dialog-title">Create account</h2>
    <p className="auth-intro">Choose how you are connected to a school.</p>
    <div className="audience-grid">
      <button className="audience-card audience-card-active" type="button" onClick={onChoose} data-autofocus>
        <strong>I'm a school</strong><span>Request a Shule Konnect school account</span>
      </button>
      <div className="audience-card audience-card-disabled" aria-disabled="true">
        <strong>I'm a teacher</strong><span className="coming-soon">Coming soon</span>
      </div>
      <div className="audience-card audience-card-disabled" aria-disabled="true">
        <strong>I'm a parent</strong><span className="coming-soon">Coming soon</span>
      </div>
      <div className="audience-card audience-card-learner">
        <strong>I'm a learner</strong><span>Ask your parent or school to create your account</span>
        <button type="button" className="text-link" onClick={onLogin}>Log in</button>
      </div>
    </div>
  </section>;
}

export function LoginForm({ inModal = false }: { inModal?: boolean }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(event.currentTarget);
    try {
      const csrfToken = await getCsrfToken();
      const response = await fetch("/api/login/", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
        body: JSON.stringify({
          school: form.get("school"),
          username: form.get("username"),
          password: form.get("password"),
          keep_signed_in: form.get("keep_signed_in") === "on",
        }),
      });
      if (!response.ok) throw new Error("login failed");
      const result = await response.json() as { role?: keyof typeof dashboardRoutes };
      if (!result.role || !dashboardRoutes[result.role]) throw new Error("login failed");
      sessionStorage.removeItem("token");
      router.replace(dashboardRoutes[result.role]);
    } catch {
      setError("We could not log you in. Check your school code, username and password, then try again.");
      setBusy(false);
    }
  }

  return <form className={`login-card auth-login-form${inModal ? " auth-login-form-modal" : ""}`} onSubmit={submit}>
    {inModal && <div className="auth-login-info">
      <div className="auth-login-brand"><span><BookOpenCheck size={20} /></span><strong>Shule Konnect</strong></div>
      <div className="auth-login-info-copy"><p className="auth-login-info-kicker">YOUR SCHOOL COMMUNITY</p><h2>Stay connected to school life.</h2><p>Sign in with the details your school gave you to see the information shared with your community.</p>
        <ul><li><ClipboardCheck size={18} />Assignments and learning</li><li><GraduationCap size={18} />School updates and progress</li><li><WalletCards size={18} />Payment information</li></ul>
      </div>
      <div className="auth-login-info-footer"><Users size={16} />For parents, teachers and learners</div>
    </div>}
    <div className="auth-login-content">
      <div className="auth-login-heading"><span className="auth-login-mark"><LockKeyhole size={20} /></span><span><strong>SCHOOL PORTAL</strong><small>Secure sign in</small></span></div>
      <h1 id={inModal ? "auth-dialog-title" : undefined}>Log in</h1>
      <p className="muted">Use the sign-in details provided by your school.</p>
      <label>School code<input name="school" type="text" autoComplete="organization" required data-autofocus /></label>
      <label>Username<input name="username" type="text" autoComplete="username" required /></label>
      <PasswordField />
      <label className="keep-signed-in"><input name="keep_signed_in" type="checkbox" /><span>Keep me signed in</span></label>
      <div className="auth-login-error-slot" aria-live="polite">{error && <p className="field-error" role="alert">{error}</p>}</div>
      <button className="button button-primary login-submit" type="submit" disabled={busy} aria-busy={busy}>{busy ? "Logging in…" : <>Log in <ArrowRight size={18} /></>}</button>
    </div>
  </form>;
}

function PasswordField() {
  const [visible, setVisible] = useState(false);
  return <label>Password<div className="password-field">
    <input name="password" type={visible ? "text" : "password"} autoComplete="current-password" required />
    <button className="password-toggle" type="button" aria-label={visible ? "Hide password" : "Show password"} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={19} /> : <Eye size={19} />}</button>
  </div></label>;
}

type RequestFields = {
  school_name: string; town: string; school_type: string; ownership: string; contact_name: string;
  position: string; phone: string; email: string; learners_estimate: string; message: string;
};
type RequestErrors = Partial<Record<keyof RequestFields | "general", string>>;

const requestFieldNames: (keyof RequestFields)[] = [
  "school_name", "town", "school_type", "ownership", "contact_name", "position", "phone", "email", "learners_estimate", "message",
];

function SchoolRequestForm({ onBack, onSuccess }: { onBack: () => void; onSuccess: () => void }) {
  const [errors, setErrors] = useState<RequestErrors>({});
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const raw = Object.fromEntries(new FormData(form).entries()) as Record<string, string>;
    const next: RequestErrors = {};
    for (const name of ["school_name", "town", "school_type", "ownership", "contact_name", "position", "phone", "email"] as const) {
      if (!raw[name]?.trim()) next[name] = "This field is required.";
    }
    if (raw.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(raw.email)) next.email = "Enter a valid email address.";
    if (raw.phone && !/^\d{9,15}$/.test(raw.phone)) next.phone = "Enter 9 to 15 digits, without spaces or symbols.";
    if (raw.learners_estimate && (!/^\d+$/.test(raw.learners_estimate) || Number(raw.learners_estimate) < 1)) {
      next.learners_estimate = "Enter a whole number greater than zero.";
    }
    if (Object.keys(next).length) { setErrors(next); return; }

    setBusy(true);
    setErrors({});
    const payload = { ...raw, learners_estimate: raw.learners_estimate ? Number(raw.learners_estimate) : null };
    try {
      const response = await fetch("/api/school-requests/", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      const data = await response.json().catch(() => ({})) as Record<string, unknown>;
      if (!response.ok) {
        const serverErrors: RequestErrors = {};
        for (const name of requestFieldNames) {
          const value = data[name];
          if (Array.isArray(value) && typeof value[0] === "string") serverErrors[name] = value[0];
        }
        const detail = data.detail;
        serverErrors.general = typeof detail === "string" ? detail : "We could not send your request. Please check the form and try again.";
        setErrors(serverErrors);
        setBusy(false);
        return;
      }
      onSuccess();
    } catch {
      setErrors({ general: "We could not send your request. Check your connection and try again." });
      setBusy(false);
    }
  }

  return <section className="school-request-step">
    <button type="button" className="auth-back-button" onClick={onBack}><ArrowLeft size={17} /> Back</button>
    <p className="eyebrow">SCHOOL REQUEST · STEP 2 OF 3</p>
    <h2 id="auth-dialog-title">Tell us about your school</h2>
    <p className="auth-intro">Our team will review your request and contact you.</p>
    <form className="school-request-form" onSubmit={submit} noValidate>
      <div className="auth-form-grid">
        <RequestField name="school_name" label="School name" errors={errors} autoFocus />
        <RequestField name="town" label="Town or county" errors={errors} />
        <label>School type<select name="school_type" defaultValue=""><option value="" disabled>Select school type</option><option value="primary">Primary</option><option value="junior">Junior</option><option value="secondary">Secondary</option><option value="other">Other</option></select><FieldError message={errors.school_type} /></label>
        <label>Ownership<select name="ownership" defaultValue=""><option value="" disabled>Select ownership</option><option value="public">Public</option><option value="private">Private</option></select><FieldError message={errors.ownership} /></label>
        <RequestField name="contact_name" label="Your full name" errors={errors} />
        <RequestField name="position" label="Your position at the school" errors={errors} />
        <RequestField name="phone" label="Phone" type="tel" errors={errors} />
        <RequestField name="email" label="Email" type="email" errors={errors} />
        <RequestField name="learners_estimate" label="Roughly how many learners?" type="number" errors={errors} />
      </div>
      <label>Optional message<textarea name="message" rows={3} maxLength={2000} /></label>
      {errors.general && <p className="field-error" role="alert">{errors.general}</p>}
      <button className="button button-primary request-submit" type="submit" disabled={busy}>{busy ? "Sending request…" : "Send school request"}</button>
    </form>
  </section>;
}

function RequestField({ name, label, errors, type = "text", autoFocus = false }: {
  name: keyof RequestFields; label: string; errors: RequestErrors; type?: string; autoFocus?: boolean;
}) {
  return <label>{label}<input name={name} type={type} data-autofocus={autoFocus ? true : undefined} />
    <FieldError message={errors[name]} />
  </label>;
}

function FieldError({ message }: { message?: string }) {
  return message ? <span className="field-error">{message}</span> : null;
}
