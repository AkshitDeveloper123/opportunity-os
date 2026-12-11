import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium transition-colors whitespace-nowrap",
  {
    variants: {
      variant: {
        default: "border-indigo-200 bg-[var(--brand-soft)] text-[var(--brand-primary)]",
        neutral: "border-slate-200 bg-slate-100 text-slate-700",
        positive: "border-emerald-200 bg-[var(--positive-soft)] text-[var(--positive)]",
        warning: "border-amber-200 bg-[var(--warning-soft)] text-[var(--warning)]",
        danger: "border-red-200 bg-[var(--danger-soft)] text-[var(--danger)]",
        ai: "border-violet-200 bg-[var(--ai-soft)] text-[var(--ai-accent)]",
        sample: "border-amber-300 bg-amber-50 text-amber-900",
      },
    },
    defaultVariants: {
      variant: "neutral",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <span className={cn(badgeVariants({ variant }), className)} {...props} />
  );
}
