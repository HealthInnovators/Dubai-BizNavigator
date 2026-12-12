import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@/app/globals.css";
import { AppProviders } from "@/components/providers/AppProviders";

export const metadata: Metadata = {
  title: "Dubai BizNavigator — Enterprise UAE Setup, Licensing & Compliance Copilot",
  description:
    "Multi-agent enterprise SaaS platform for Dubai Mainland vs Free Zone licensing analysis, official UAE regulatory research, corporate registration automation, banking readiness, and tax compliance.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased">
        <AppProviders>{children}</AppProviders>
      </body>
    </html>
  );
}
