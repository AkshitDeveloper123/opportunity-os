"use client";

import React, { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/layout/auth-context";
import { AppShell } from "@/components/layout/app-shell";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";

export default function AuthenticatedAppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  if (loading || !user) {
    return (
      <div className="min-h-screen bg-[var(--bg-canvas)] p-6 max-w-6xl mx-auto">
        <CardListSkeleton count={4} />
      </div>
    );
  }

  return <AppShell>{children}</AppShell>;
}
