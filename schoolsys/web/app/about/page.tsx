import Link from "next/link";
import {
  ArrowRight,
  Bell,
  BookOpenCheck,
  ClipboardList,
  GraduationCap,
  Landmark,
  ShieldCheck,
  Users,
  WalletCards,
} from "lucide-react";
import { school } from "../../config/school";

const capabilities = [
  {
    title: "Learning and progress",
    description: "Assignments, submissions, feedback, exams and results in one school portal.",
    icon: BookOpenCheck,
  },
  {
    title: "School payments",
    description: "A place to follow fees, payment history, pocket money and savings.",
    icon: WalletCards,
  },
  {
    title: "School updates",
    description: "Announcements help school staff share relevant information with families.",
    icon: Bell,
  },
  {
    title: "Role-based access",
    description: "Learners, parents, teachers and school administrators each use their own account.",
    icon: ShieldCheck,
  },
];

const steps = [
  { title: "Register your school", description: "Share your school’s details with the Shule Connect team." },
  { title: "Set up your community", description: "Prepare classes and accounts for school staff, families and learners." },
  { title: "Sign in and get started", description: "Each person uses their account to access the parts of the portal they need." },
];

export default function AboutPage() {
  return <>
    <header className="site-header">
      <div className="container header-layout">
        <Link className="brand" href="/" aria-label={`${school.name} home`}>
          <span className="brand-mark"><BookOpenCheck size={23} /></span>
          <span className="brand-name">{school.name}<small>{school.tagline}</small></span>
        </Link>
        <nav className="main-nav" aria-label="Main navigation">
          <Link className="active-link" href="/about" aria-current="page">About</Link>
          <Link href="/contact">Contact</Link>
          <Link className="button button-primary nav-login" href="/login">Log in <ArrowRight size={16} /></Link>
        </nav>
      </div>
    </header>

    <main>
      <section className="section section--white">
        <div className="container grid-2 about-intro">
          <div>
            <p className="eyebrow">ABOUT THE PLATFORM</p>
            <h1>One portal for every school community.</h1>
          </div>
          <div className="about-lead">
            <p>{school.tagline} {school.name} brings school communication and everyday learning administration together in a digital platform for multiple schools.</p>
            <p>Each school has its own community, with access for administrators, teachers, parents and learners.</p>
            <Link className="button button-primary" href="/contact">Register your school <ArrowRight size={16} /></Link>
          </div>
        </div>
      </section>

      <section className="section section--grey">
        <div className="container">
          <p className="eyebrow">WHAT THE PLATFORM BRINGS TOGETHER</p>
          <h2>Everyday school tools, in one place.</h2>
          <div className="grid-2 about-audiences">
            <article className="card"><span className="icon-box"><Landmark /></span><h3>For schools</h3><p>Manage classes, accounts, communication, learning activity and school payment records.</p></article>
            <article className="card"><span className="icon-box"><ClipboardList /></span><h3>For teachers</h3><p>Share assignments, review learner submissions, provide feedback and record results.</p></article>
            <article className="card"><span className="icon-box"><Users /></span><h3>For parents</h3><p>Follow linked children’s school activity, results, fees and pocket money information.</p></article>
            <article className="card"><span className="icon-box"><GraduationCap /></span><h3>For learners</h3><p>View classwork, submit assignments and check feedback and results.</p></article>
          </div>
        </div>
      </section>

      <section className="section section--tint">
        <div className="container">
          <p className="eyebrow">PLATFORM FEATURES</p>
          <h2>Connected school workflows.</h2>
          <div className="grid-3 about-capabilities">
            {capabilities.map(({ title, description, icon: Icon }) => <article className="card" key={title}>
              <span className="icon-box"><Icon /></span>
              <h3>{title}</h3>
              <p>{description}</p>
            </article>)}
          </div>
        </div>
      </section>

      <section className="section section--white">
        <div className="container">
          <p className="eyebrow">GETTING STARTED</p>
          <h2>How it works for a school.</h2>
          <ol className="about-steps">
            {steps.map((step, index) => <li className="about-step" key={step.title}>
              <span className="about-step-number">0{index + 1}</span>
              <div><h3>{step.title}</h3><p>{step.description}</p></div>
            </li>)}
          </ol>
          <Link className="button button-primary" href="/contact">Talk to the team <ArrowRight size={16} /></Link>
        </div>
      </section>
    </main>

    <footer className="site-footer">
      <div className="container footer-layout">
        <Link className="footer-brand" href="/"><span className="brand-mark"><BookOpenCheck size={21} /></span><span>{school.name}<small>{school.tagline}</small></span></Link>
        <nav aria-label="Footer navigation"><Link href="/about">About</Link><Link href="/contact">Contact</Link></nav>
        <span className="footer-copy">© {new Date().getFullYear()} {school.name}</span>
      </div>
    </footer>
  </>;
}
