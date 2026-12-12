import type { Metadata } from "next";
import { ContactEnquiryHub } from "@/components/marketing/contact-enquiry-hub";
import { PageHero } from "@/components/templates/page-hero";
import { SectionHeader } from "@/components/ui/section-header";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Contact | Business, Partnership & Support Enquiries",
  description:
    "Connect with Dubai BizNavigator for business setup onboarding, institutional partnerships, or platform support at hi@bnav.site.",
  path: "/contact",
});

export default function ContactPage() {
  return (
    <>
      <PageHero
        eyebrow="Contact & Support"
        title="Talk to Our Team"
        description="Choose the channel that matches your inquiry — whether you are planning a Dubai company launch, exploring an advisory partnership, or requesting workspace support."
      />

      <section className="py-14 sm:py-20">
        <div className="mx-auto max-w-6xl space-y-8 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Direct Channels"
            title="Choose the enquiry path that fits your request"
            description="Select General, Partnership, or Professional Service enquiries below."
          />
          <ContactEnquiryHub />
        </div>
      </section>
    </>
  );
}
