import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export interface RelatedRouteItem {
  title: string;
  description: string;
  href: string;
  linkLabel: string;
}

interface RelatedRoutesSectionProps {
  heading?: string;
  items: RelatedRouteItem[];
}

export function RelatedRoutesSection({
  heading = "Continue exploring",
  items,
}: RelatedRoutesSectionProps) {
  return (
    <section className="border-t border-border bg-secondary/35 py-14 sm:py-16">
      <div className="mx-auto max-w-7xl space-y-6 px-5 sm:px-6 lg:px-8">
        <h2 className="text-xl font-bold tracking-tight text-foreground">{heading}</h2>
        <div className="grid gap-5 md:grid-cols-3">
          {items.map((item) => (
            <Card key={item.href} className="flex flex-col justify-between bg-card">
              <CardHeader>
                <CardTitle className="text-base">{item.title}</CardTitle>
                <CardDescription className="text-xs leading-relaxed">
                  {item.description}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Link
                  href={item.href}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-gold-700 hover:text-navy-900"
                >
                  {item.linkLabel}
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  );
}
