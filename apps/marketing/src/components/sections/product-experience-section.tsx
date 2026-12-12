import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { ProductMockupSuite } from "@/components/marketing/product-mockup-suite";
import { buttonVariants } from "@/components/ui/button";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";

export function ProductExperienceSection() {
  return (
    <section className="border-b border-border py-16 sm:py-24">
      <div className="mx-auto max-w-7xl space-y-10 px-5 sm:px-6 lg:px-8">
        <Reveal className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <SectionHeader
            eyebrow="Product Experience"
            title="Inside the Dubai BizNavigator workspace"
            description="Switch across the live workspace views — from business setup dashboard and licensing recommendations to agent activity, document prep, and compliance tracking."
          />
          <Link
            href="/business-setup"
            className={buttonVariants({ variant: "outline", size: "default" })}
          >
            Explore Business Setup
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </Reveal>

        <Reveal delayMs={80}>
          <ProductMockupSuite />
        </Reveal>
      </div>
    </section>
  );
}
