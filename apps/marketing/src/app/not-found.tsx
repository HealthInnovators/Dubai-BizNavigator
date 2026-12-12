import Link from "next/link";
import { ArrowLeft, Compass } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="mx-auto flex max-w-2xl flex-col items-center justify-center px-5 py-28 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-gold-500/30 bg-gold-100 text-gold-700">
        <Compass className="h-6 w-6" aria-hidden="true" />
      </div>
      <p className="mt-5 font-mono text-xs font-semibold uppercase tracking-widest text-gold-700">
        404 &bull; Page Not Found
      </p>
      <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-foreground">
        We could not find that page
      </h1>
      <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
        The link may have moved or the URL may contain a typo. Return to the homepage or start your
        Dubai business setup journey below.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Link href="/" className={buttonVariants({ variant: "outline", size: "default" })}>
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to Home
        </Link>
        <Link href="/start" className={buttonVariants({ variant: "default", size: "default" })}>
          Start Your Business Journey
        </Link>
      </div>
    </div>
  );
}
