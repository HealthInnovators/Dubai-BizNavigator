"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { trackConversionEvent } from "@/lib/analytics";
import { CONSENT_EVENT_NAME, isOptionalTelemetryAllowed } from "@/lib/consent";

export function RoutePageViewTracker() {
  const pathname = usePathname();

  useEffect(() => {
    const emitPageView = () => {
      if (!isOptionalTelemetryAllowed()) {
        return;
      }
      trackConversionEvent("page_view", {
        path: pathname || "/",
      });
    };

    emitPageView();
    window.addEventListener(CONSENT_EVENT_NAME, emitPageView);
    return () => window.removeEventListener(CONSENT_EVENT_NAME, emitPageView);
  }, [pathname]);

  return null;
}
