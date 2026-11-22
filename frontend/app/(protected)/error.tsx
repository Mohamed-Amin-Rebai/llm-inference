"use client";

import { useEffect } from "react";
import Link from "next/link";

export default function ProtectedError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("Protected route error:", error);
  }, [error]);

  return (
    <div className="flex min-h-[calc(100vh-64px)] flex-col items-center justify-center px-6 text-center">
      <div className="flex flex-col items-center rounded-2xl border border-neutral-800 bg-neutral-900/60 p-10 shadow-2xl shadow-black/40">
        <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-red-500/10 text-2xl ring-1 ring-red-500/30">
          ⚠️
        </div>

        <h1 className="text-2xl font-bold tracking-tight text-white">
          Something went wrong
        </h1>

        <p className="mt-2 max-w-md text-sm leading-relaxed text-neutral-400">
          An unexpected error occurred while loading this page. You can try
          again, or head back home.
        </p>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
          <button
            onClick={reset}
            className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white shadow-sm transition-colors hover:bg-indigo-500"
          >
            Try again
          </button>

          <Link
            href="/home"
            className="rounded-lg border border-neutral-700 bg-neutral-800/60 px-5 py-2.5 text-sm font-medium text-neutral-300 transition-colors hover:border-neutral-600 hover:text-white"
          >
            Go home
          </Link>
        </div>
      </div>
    </div>
  );
}