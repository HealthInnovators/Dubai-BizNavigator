"use client";

import Link from "next/link";
import { RefreshCw } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";

export default function ErrorPage({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="mx-auto flex max-w-2xl flex-col items-center justify-center px-5 py-28 text-center">
      <p className="font-mono text-xs font-semibold uppercase tracking-widest text-gold-700">
        Unexpected Error
      </p>
      <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-foreground">
        Something went wrong loading this view
      </h1>
      <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
        Try refreshing this page, or return to the main site while we resolve the issue.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Button onClick={reset} variant="default">
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          Try Again
        </Button>
        <Link href="/" className={buttonVariants({ variant: "outline" })}>
          Return Home
        </Link>
      </div>
    </div>
  );
}
