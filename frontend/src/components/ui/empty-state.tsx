import React from "react";
import { LucideIcon } from "lucide-react";
import { Card } from "@/components/ui/card";

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: React.ReactNode;
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
}: EmptyStateProps) {
  return (
    <Card className="flex flex-col items-center justify-center p-10 text-center border-dashed">
      <div className="flex h-11 w-11 items-center justify-center rounded-full bg-[var(--bg-subtle)] text-[var(--ink-muted)] mb-3">
        <Icon className="h-5 w-5" />
      </div>
      <h3 className="text-base font-semibold text-[var(--ink-primary)]">
        {title}
      </h3>
      <p className="mt-1 max-w-md text-sm text-[var(--ink-muted)]">
        {description}
      </p>
      {action && <div className="mt-4">{action}</div>}
    </Card>
  );
}
