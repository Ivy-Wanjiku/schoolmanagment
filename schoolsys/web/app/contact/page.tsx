import Link from "next/link";
import { ArrowRight, BookOpenCheck, Mail, MessageSquareText, Phone } from "lucide-react";
import { school } from "../../config/school";

export default function ContactPage() {
  const demoSubject = encodeURIComponent(`Shule Connect demo request`);
  const demoBody = encodeURIComponent("Hello Shule Connect team,\n\nI would like to request a demonstration for our school.\n\nSchool name:\nYour name:\nPhone number:\n\nThank you.");

  return <>
    <header className="site-header">
      <div className="container header-layout">
        <Link className="brand" href="/" aria-label={`${school.name} home`}>
          <span className="brand-mark"><BookOpenCheck size={23} /></span>
          <span className="brand-name">{school.name}<small>{school.tagline}</small></span>
        </Link>
        <nav className="main-nav" aria-label="Main navigation">
          <Link href="/about">About</Link>
          <Link className="active-link" href="/contact" aria-current="page">Contact</Link>
          <Link className="button button-primary nav-login" href="/login">Log in <ArrowRight size={16} /></Link>
        </nav>
      </div>
    </header>

    <main>
      <section className="section section--white">
        <div className="container grid-2 contact-intro">
          <div>
            <p className="eyebrow">CONTACT THE PLATFORM TEAM</p>
            <h1>Let’s talk about your school.</h1>
          </div>
          <div className="contact-lead">
            <p>Ask a question about Shule Connect or request a walkthrough for your school. Contact us by email or phone.</p>
            <a className="button button-primary" href={`mailto:${school.email}?subject=${demoSubject}&body=${demoBody}`}>
              <MessageSquareText size={18} /> Request a demo
            </a>
          </div>
        </div>
      </section>

      <section className="section section--grey">
        <div className="container">
          <p className="eyebrow">GET IN TOUCH</p>
          <h2>We’re ready to hear from you.</h2>
          <div className="grid-2 contact-methods">
            <a className="card contact-method" href={`mailto:${school.email}`}>
              <span className="icon-box"><Mail /></span>
              <span className="contact-method-label">EMAIL THE TEAM</span>
              <strong>{school.email}</strong>
              <span className="contact-method-action">Send an email <ArrowRight size={16} /></span>
            </a>
            <a className="card contact-method" href={`tel:${school.phone.replaceAll(" ", "")}`}>
              <span className="icon-box"><Phone /></span>
              <span className="contact-method-label">CALL THE TEAM</span>
              <strong>{school.phone}</strong>
              <span className="contact-method-action">Call us <ArrowRight size={16} /></span>
            </a>
          </div>
        </div>
      </section>

      <section className="section section--tint">
        <div className="container grid-2 contact-next-step">
          <div>
            <p className="eyebrow">NEXT STEP</p>
            <h2>See how the platform could fit your school.</h2>
          </div>
          <div>
            <p>Send us your school’s name and a way to reach you. We’ll use your message to understand what you’d like to see in a demo.</p>
            <a className="button button-primary" href={`mailto:${school.email}?subject=${demoSubject}&body=${demoBody}`}>
              Request a demo <ArrowRight size={16} />
            </a>
          </div>
        </div>
      </section>
    </main>

    <footer className="site-footer">
      <div className="container footer-layout">
        <Link className="footer-brand" href="/">
          <span className="brand-mark"><BookOpenCheck size={21} /></span>
          <span>{school.name}<small>{school.tagline}</small></span>
        </Link>
        <nav aria-label="Footer navigation"><Link href="/about">About</Link><Link href="/contact">Contact</Link></nav>
        <span className="footer-copy">© {new Date().getFullYear()} {school.name}</span>
      </div>
    </footer>
  </>;
}
