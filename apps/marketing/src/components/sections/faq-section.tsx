import Link from "next/link";
import { FaqAccordion } from "@/components/marketing/faq-accordion";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";

export function FaqSection() {
  return (
    <section className="border-b border-border py-16 sm:py-24">
      <div className="mx-auto max-w-4xl space-y-10 px-5 sm:px-6 lg:px-8">
        <Reveal className="flex flex-col items-center space-y-4 text-center">
          <SectionHeader
            eyebrow="FAQs"
            title="Clear answers before you begin"
            description="Understand what Dubai BizNavigator does, who it serves, how specialists collaborate, and how user data and official boundaries are protected."
            align="center"
          />
          <Link
            href="/resources"
            className="text-xs font-semibold text-gold-700 underline underline-offset-4 hover:text-navy-900"
          >
            Explore Setup Guides &amp; Resources
          </Link>
        </Reveal>
        <Reveal delayMs={80}>
          <FaqAccordion />
        </Reveal>
      </div>
    </section>
  );
}
