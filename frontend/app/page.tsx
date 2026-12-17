import Link from "next/link";
import { SignedIn, SignedOut } from "@clerk/nextjs";
import { SiteHeader } from "../components/site-header";

const features = [
  {
    eyebrow: "Rich streaming",
    title: "Formatted responses as they arrive",
    description:
      "Stream tokens in real time with clean Markdown headings, lists, tables, and copy-ready code blocks.",
  },
  {
    eyebrow: "Persistent history",
    title: "Conversations scoped to your account",
    description:
      "Sign in with Clerk to create, rename, switch, and revisit MongoDB-backed threads across sessions.",
  },
  {
    eyebrow: "Flexible serving",
    title: "Local Ollama or Kubernetes vLLM",
    description:
      "Run locally on a single machine or point the same FastAPI backend at KServe and llm-d replicas.",
  },
];

export default function WelcomePage() {
  return (
    <main className="welcome-page">
      <SiteHeader />
      <section className="welcome-content">
        <div className="welcome-pill">
          <span className="status-dot" aria-hidden="true" />
          Local Ollama &amp; Kubernetes vLLM
        </div>
        <h1>
          Chat with your models.
          <br />
          <span>Keep your thinking organised.</span>
        </h1>
        <p className="welcome-copy">
          SmartChat gives you a focused workspace to explore local and
          distributed LLM inference, save conversations, and inspect clean
          structured responses.
        </p>
        <div className="welcome-actions">
          <SignedOut>
            <Link className="welcome-primary" href="/sign-up">
              Get started
            </Link>
            <Link className="welcome-secondary" href="/sign-in">
              Sign in
            </Link>
          </SignedOut>
          <SignedIn>
            <Link className="welcome-primary" href="/home">
              Open workspace
            </Link>
            <Link className="welcome-secondary" href="/profile">
              Manage profile
            </Link>
          </SignedIn>
        </div>
      </section>

      <section className="welcome-features" aria-label="Platform highlights">
        {features.map((feature) => (
          <article className="feature-card" key={feature.title}>
            <p className="eyebrow">{feature.eyebrow}</p>
            <h2>{feature.title}</h2>
            <p>{feature.description}</p>
          </article>
        ))}
      </section>
    </main>
  );
}
