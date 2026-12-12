import type { Metadata } from "next";
import { AgentsSection } from "@/components/sections/agents-section";
import { CapabilitiesSection } from "@/components/sections/capabilities-section";
import { FaqSection } from "@/components/sections/faq-section";
import { FinalCtaSection } from "@/components/sections/final-cta-section";
import { HeroSection } from "@/components/sections/hero-section";
import { HowItWorksSection } from "@/components/sections/how-it-works-section";
import { ProblemSection } from "@/components/sections/problem-section";
import { ProductExperienceSection } from "@/components/sections/product-experience-section";
import { SolutionSection } from "@/components/sections/solution-section";
import { TrustSecuritySection } from "@/components/sections/trust-security-section";
import { JsonLd } from "@/components/seo/json-ld";
import { FAQ_ITEMS } from "@/data/platform";
import { SITE_CONFIG } from "@/lib/config";
import { buildPageMetadata, getAbsoluteUrl } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Dubai Business Setup & Company Formation Guidance",
  description:
    "Starting a business in Dubai made clearer. Compare Dubai Mainland versus Free Zone pathways, map licensing requirements, organize company registration docs, and prepare for UAE corporate banking.",
  path: "/",
  keywords: [
    "starting a business in Dubai",
    "company formation in Dubai",
    "Dubai business setup",
    "Dubai Mainland versus Free Zone",
    "Dubai business license requirements",
    "setting up a company in the UAE",
  ],
});

export default function HomePage() {
  const softwareJsonLd = {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    name: SITE_CONFIG.name,
    applicationCategory: "BusinessApplication",
    operatingSystem: "Web",
    url: getAbsoluteUrl("/"),
    description:
      "Intelligent business setup guidance platform for starting a company in Dubai across Mainland and Free Zone pathways.",
  };

  const faqJsonLd = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: FAQ_ITEMS.map((item) => ({
      "@type": "Question",
      name: item.question,
      acceptedAnswer: {
        "@type": "Answer",
        text: item.answer,
      },
    })),
  };

  return (
    <>
      <JsonLd data={softwareJsonLd} />
      <JsonLd data={faqJsonLd} />
      <HeroSection />
      <ProblemSection />
      <SolutionSection />
      <HowItWorksSection />
      <AgentsSection />
      <CapabilitiesSection />
      <ProductExperienceSection />
      <TrustSecuritySection />
      <FaqSection />
      <FinalCtaSection />
    </>
  );
}
