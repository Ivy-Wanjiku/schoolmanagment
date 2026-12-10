"use client";

import { FormEvent, useState } from "react";
import { ArrowRight, X } from "lucide-react";
import { school } from "../../config/school";

export function DemoContactForm() {
  const [open, setOpen] = useState(false);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const subject = encodeURIComponent("Shule Connect demo request");
    const body = encodeURIComponent(
      `School: ${values.get("school")}\nName: ${values.get("name")}\nEmail: ${values.get("email")}\nPhone: ${values.get("phone")}\n\n${values.get("message")}`,
    );
    window.location.href = `mailto:${school.email}?subject=${subject}&body=${body}`;
  }

  return <div className="demo-contact">
    {!open ? <button className="button home-cta-button" type="button" onClick={() => setOpen(true)}>
      Talk to our team <ArrowRight size={16} />
    </button> : <div className="demo-form-panel">
      <div className="demo-form-heading"><h3>Request a conversation</h3><button className="demo-form-close" type="button" onClick={() => setOpen(false)} aria-label="Close form"><X size={19}/></button></div>
      <p>Tell us how to reach you and we’ll prepare an email draft.</p>
      <form onSubmit={submit}>
        <label>School name<input name="school" autoComplete="organization" required /></label>
        <div className="demo-form-row"><label>Your name<input name="name" autoComplete="name" required /></label><label>Email<input name="email" type="email" autoComplete="email" required /></label></div>
        <label>Phone number<input name="phone" type="tel" autoComplete="tel" /></label>
        <label>What would you like to know?<textarea name="message" rows={3} /></label>
        <button className="button button-primary" type="submit">Continue by email <ArrowRight size={16}/></button>
      </form>
    </div>}
  </div>;
}
