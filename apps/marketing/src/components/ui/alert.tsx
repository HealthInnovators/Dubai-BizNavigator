import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const alertVariants = cva("rounded-xl border px-4 py-3 text-sm leading-relaxed", {
  variants: {
    variant: {
      default: "border-border bg-secondary text-foreground",
      success: "border-teal-700/25 bg-teal-100 text-navy-900",
      warning: "border-gold-500/35 bg-gold-100 text-navy-900",
      error: "border-red-300 bg-red-50 text-red-950",
    },
  },
  defaultVariants: {
    variant: "default",
  },
});

export interface AlertProps
  extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof alertVariants> {}

export function Alert({ className, variant, ...props }: AlertProps) {
  return <div role="alert" className={cn(alertVariants({ variant, className }))} {...props} />;
}
