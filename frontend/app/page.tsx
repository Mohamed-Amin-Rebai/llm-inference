import Link from "next/link";
import { SiteHeader } from "../components/site-header";

export default function WelcomePage() {
  return (
    <main className="welcome-page">
      <SiteHeader />
      <section className="welcome-content">
        <p className="eyebrow">Private AI workspace</p>
        <h1>Chat with your models.<br /><span>Keep your thinking organised.</span></h1>
        <p className="welcome-copy">
          SmartChat gives you a focused place to explore local inference,
          save conversations, and return to ideas whenever you need them.
        </p>
        <div className="welcome-actions">
          <Link className="welcome-primary" href="/sign-up">Get started</Link>
          <Link className="welcome-secondary" href="/sign-in">Sign in</Link>
        </div>
      </section>
    </main>
  );
}
