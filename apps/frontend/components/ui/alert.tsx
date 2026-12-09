import * as React from "react";
import { cn } from "@/lib/utils";

interface AlertProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "default" | "destructive" | "success";
}

export function Alert({ className, variant = "default", ...props }: AlertProps) {
  const styles =
    variant === "destructive"
      ? "border-red-500/40 bg-red-500/10 text-red-200"
      : variant === "success"
        ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-200"
        : "border-border bg-muted/40 text-foreground";

  return (
    <div
      role="alert"
      className={cn("rounded-md border px-3 py-2 text-xs leading-relaxed", styles, className)}
      {...props}
    />
  );
}
