"use client";

import Link from "next/link";
import { SignedIn, SignedOut, UserButton } from "@clerk/nextjs";

export function SiteHeader() {
  return (
    <header className="site-header">
      <Link className="site-brand" href="/">
        <span className="brand-mark">S</span>
        <span>SmartChat</span>
      </Link>
      <nav className="site-nav" aria-label="Main navigation">
        <SignedOut>
          <Link href="/sign-in">Sign in</Link>
          <Link className="site-nav-primary" href="/sign-up">Sign up</Link>
        </SignedOut>
        <SignedIn>
          <Link href="/home">Home</Link>
          <Link href="/profile">Profile</Link>
          <UserButton afterSignOutUrl="/" />
        </SignedIn>
      </nav>
    </header>
  );
}
