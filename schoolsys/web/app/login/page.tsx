"use client";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { ArrowLeft, BookOpenCheck, ClipboardCheck, Eye, EyeOff, GraduationCap, WalletCards } from "lucide-react";
import { api } from "../../lib/api";
import { school } from "../../config/school";

export default function Login() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setError("");
    try {
      sessionStorage.removeItem("token");
      const { token } = await api<{ token: string }>("login", Object.fromEntries(form));
      sessionStorage.setItem("token", token);
      router.replace("/dashboard");
    } catch (loginError) {
      setError(loginError instanceof Error
        ? loginError.message
        : "We could not log you in. Check your username and password, then try again.");
      setBusy(false);
    }
  }

  return <main className="login-page">
    <aside className="login-brand-panel">
      <a className="login-brand-logo" href="/" aria-label={`${school.name} home`}><span className="login-logo-mark"><BookOpenCheck size={26}/></span><span>{school.name}</span></a>
      <div className="login-brand-message"><p className="login-eyebrow">YOUR SCHOOL COMMUNITY</p><h2>{school.tagline}</h2><ul><li><ClipboardCheck/>Assignments</li><li><GraduationCap/>Results</li><li><WalletCards/>Fees and pocket money</li></ul></div>
      <a className="back-link login-back" href="/"><ArrowLeft size={17}/> Back to home</a>
    </aside>
    <section className="login-form-area">
      <a className="mobile-login-logo" href="/"><span className="login-logo-mark"><BookOpenCheck size={22}/></span><strong>{school.name}</strong></a>
      <form className="login-card" onSubmit={submit}>
        <p className="eyebrow">SCHOOL PORTAL</p><h1>Welcome back</h1><p className="muted">For learners, parents, teachers and school staff.</p>
        <label>Email or username<input name="username" type="text" autoComplete="username" value={identifier} onChange={(event) => setIdentifier(event.target.value)} required /></label>
        <label>Password<div className="password-field"><input name="password" type={showPassword ? "text" : "password"} autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /><button className="password-toggle" type="button" aria-label={showPassword ? "Hide password" : "Show password"} onClick={() => setShowPassword((visible) => !visible)}>{showPassword ? <EyeOff size={18}/> : <Eye size={18}/>}</button></div></label>
        <div className="login-error-slot" aria-live="polite">{error && <p className="error" role="alert">{error}</p>}</div>
        <button className="button button-primary login-submit" type="submit" disabled={busy} aria-busy={busy}>{busy ? "Logging in…" : "Log in"}</button>
      </form>
      <p className="login-form-tagline">{school.tagline}</p>
    </section>
  </main>;
}
