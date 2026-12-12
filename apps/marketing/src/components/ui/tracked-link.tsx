"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { trackConversionEvent, type ConversionEventName } from "@/lib/analytics";

interface TrackedLinkProps {
  href: string;
  event: ConversionEventName;
  eventProps?: Record<string, string | number | boolean | undefined>;
  className?: string;
  children: ReactNode;
}

export function TrackedLink({ href, event, eventProps, className, children }: TrackedLinkProps) {
  return (
    <Link
      href={href}
      className={className}
      onClick={() => trackConversionEvent(event, { destination: href, ...eventProps })}
    >
      {children}
    </Link>
  );
}
