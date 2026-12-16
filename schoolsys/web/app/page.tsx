import { ArrowRight, BookOpenCheck, ClipboardList, GraduationCap, Mail, Phone, Users } from "lucide-react";
import { redirect } from "next/navigation";
import { school } from "../config/school";
import { DemoContactForm } from "./components/demo-contact-form";
import { AuthModalController, AuthTrigger } from "./components/auth-forms";
import { getCurrentUser } from "../lib/server-auth";
import { dashboardRoutes } from "../lib/dashboard-routes";
import { getPlatformAdminPath } from "../lib/platform-admin-path";

const benefits = [
  { title: "Stay connected", text: "School updates and communication in one place.", icon: Users },
  { title: "Support learning", text: "Keep assignments and learner progress together.", icon: GraduationCap },
  { title: "Simplify routines", text: "Bring everyday school information into one platform.", icon: ClipboardList },
];

export default async function Home() {
  const user = await getCurrentUser();
  if (user) redirect(user.is_superuser ? `${getPlatformAdminPath()}/dashboard` : dashboardRoutes[user.role]);
  return <>
    <header className="site-header">
      <div className="container header-layout">
        <a className="brand" href="/" aria-label={`${school.name} home`}>
          <span className="brand-mark"><BookOpenCheck size={23} /></span>
          <span className="brand-name">{school.name}<small>{school.tagline}</small></span>
        </a>
        <nav className="main-nav" aria-label="Main navigation">
          <a href="#features">Features</a>
          <a href="#for-schools">For schools</a>
          <a href="#how-it-works">How it works</a>
          <AuthTrigger mode="login" className="button button-primary nav-login">Log in <ArrowRight size={16} /></AuthTrigger>
          <AuthTrigger mode="create" className="button button-outline nav-create">Create account</AuthTrigger>
        </nav>
      </div>
    </header>

    <main>
      <section className="section section--white home-hero">
        <div className="container grid-2">
          <div className="hero-copy">
            <p className="eyebrow">A PLATFORM FOR SCHOOLS</p>
            <h1>One platform that connects every school community.</h1>
            <p className="hero-lead">Parents, teachers and learners can stay connected to the everyday life of their school.</p>
            <div className="hero-actions">
              <AuthTrigger mode="login" className="button button-primary">Find your school and log in <ArrowRight size={16} /></AuthTrigger>
              <AuthTrigger mode="create" className="button button-outline">Register your school</AuthTrigger>
            </div>
          </div>
          <div className="platform-preview" aria-label="Example school portal summary">
            <div className="preview-heading"><span className="preview-mark"><BookOpenCheck size={18} /></span><span><strong>School overview</strong><small>One connected platform</small></span></div>
            <div className="preview-item"><span className="preview-icon"><ClipboardList size={18} /></span><span><strong>Class assignment</strong><small>Learning activity</small></span><span className="preview-status">Active</span></div>
            <div className="preview-item"><span className="preview-icon preview-icon-teal"><GraduationCap size={18} /></span><span><strong>Term results</strong><small>Learner progress</small></span><ArrowRight size={16} /></div>
            <div className="preview-balance"><span>School payments</span><strong>Fees &amp; pocket money</strong><small>Payment information together</small></div>
          </div>
        </div>
      </section>

      <section className="section section--grey" id="features">
        <div className="container">
          <p className="eyebrow">MADE FOR EVERYDAY SCHOOL LIFE</p>
          <div className="section-heading">
            <h2>Less scattered. More connected.</h2>
            <p className="section-intro">One clear place for the information schools and their communities use every day.</p>
          </div>
          <div className="grid-3">
            {benefits.map(({ title, text, icon: Icon }) => <article className="card role-card" key={title}>
              <span className="icon-box"><Icon size={24} /></span>
              <h3>{title}</h3>
              <p>{text}</p>
            </article>)}
          </div>
        </div>
      </section>

      <section className="section section--tint" id="for-schools">
        <div className="container grid-2">
          <div>
            <p className="eyebrow">FOR SCHOOLS</p>
            <h2>A shared space for your school community.</h2>
          </div>
          <div className="about-detail">
            <p>{school.name} brings learning activity, school communication and payment information together in a platform for multiple schools.</p>
            <a href="#features" className="text-link">Explore the features <ArrowRight size={16} /></a>
          </div>
        </div>
      </section>

      <section className="section section--grey" id="how-it-works">
        <div className="container">
          <p className="eyebrow">HOW IT WORKS</p>
          <h2>A simple start for your school.</h2>
          <div className="grid-3 how-steps">
            <article className="card"><span className="how-step-number">01</span><h3>Register</h3><p>Share your school’s details with our team.</p></article>
            <article className="card"><span className="how-step-number">02</span><h3>Set up</h3><p>Prepare your school community on the platform.</p></article>
            <article className="card"><span className="how-step-number">03</span><h3>Connect</h3><p>Invite your school community to sign in.</p></article>
          </div>
        </div>
      </section>

      <section className="section section--navy home-cta" id="contact">
        <div className="container home-cta-content">
          <div>
            <p className="eyebrow">CONTACT</p>
            <h2>Want to learn more about Shule Konnect?</h2>
          </div>
          <DemoContactForm />
        </div>
      </section>
    </main>

    <footer className="site-footer">
      <div className="container footer-layout">
        <div className="footer-main">
          <a className="footer-brand" href="/">
            <span className="brand-mark"><BookOpenCheck size={21} /></span>
            <span>{school.name}<small>{school.tagline}</small></span>
          </a>
          <p>A school platform for keeping everyday learning and communication connected.</p>
          <a className="footer-about-link" href="#for-schools">Discover the platform <ArrowRight size={15} /></a>
        </div>
        <nav className="footer-nav" aria-label="Footer navigation">
          <h2>Explore</h2>
          <a href="#features">Features</a>
          <a href="#for-schools">For schools</a>
          <a href="#how-it-works">How it works</a>
        </nav>
        <div className="footer-contact" aria-label="Platform contact details">
          <h2>Get in touch</h2>
          <p>Questions about Shule Konnect? Contact the team.</p>
          <a href={`mailto:${school.email}`}><Mail size={17} />{school.email}</a>
          <a href={`tel:${school.phone.replaceAll(" ", "")}`}><Phone size={17} />{school.phone}</a>
        </div>
        <div className="footer-bottom"><span>© {new Date().getFullYear()} {school.name}</span><span>Parents, teachers and learners, connected.</span></div>
      </div>
    </footer>
    <AuthModalController />
  </>;
}
