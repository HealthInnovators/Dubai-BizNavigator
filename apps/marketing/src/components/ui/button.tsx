import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

export const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-normal sm:whitespace-nowrap text-center rounded-lg text-sm font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "bg-navy-900 text-white shadow-xs hover:bg-navy-800",
        accent: "bg-gold-500 text-navy-950 shadow-xs hover:bg-gold-500/90",
        outline:
          "border border-border bg-card text-foreground shadow-xs hover:bg-secondary hover:border-navy-900/25",
        ghost: "text-foreground hover:bg-secondary",
        darkOutline:
          "border border-surface-dark-border bg-transparent text-surface-dark-foreground hover:bg-white/10",
        darkPrimary: "bg-gold-500 text-navy-950 font-semibold hover:bg-gold-500/90 shadow-xs",
      },
      size: {
        default: "h-10 px-5 py-2",
        sm: "h-9 px-3.5 text-xs",
        lg: "h-12 px-6 text-sm",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => {
    return (
      <button ref={ref} className={cn(buttonVariants({ variant, size, className }))} {...props} />
    );
  }
);
Button.displayName = "Button";
