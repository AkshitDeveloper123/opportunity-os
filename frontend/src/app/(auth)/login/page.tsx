"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { LogIn, ShieldCheck } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import { useAuth } from "@/components/layout/auth-context";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function LoginPage() {
  const router = useRouter();
  const { refreshSession } = useAuth();
  const { pushToast } = useToast();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const user = await apiFetch<{ onboarding_completed: boolean }>(
        "/api/v1/auth/login",
        {
          method: "POST",
          body: JSON.stringify({ email, password }),
        }
      );
      await refreshSession();
      pushToast({ title: "Welcome back to OpportunityOS", tone: "success" });
      router.push(user.onboarding_completed ? "/dashboard" : "/onboarding");
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Unable to sign in. Check credentials.";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--bg-canvas)] px-4 py-12">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-1.5">
          <Link href="/" className="inline-flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[var(--brand-primary)] text-white font-bold">
              O
            </div>
            <span className="text-lg font-bold text-[var(--ink-primary)]">
              OpportunityOS
            </span>
          </Link>
          <p className="text-sm text-[var(--ink-muted)]">
            Never miss an opportunity. Never lose track of what matters.
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Sign in to your workspace</CardTitle>
            <CardDescription>
              Access your saved opportunities, eligibility checks, tasks, and prep roadmaps.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              {error && (
                <div
                  role="alert"
                  className="rounded-lg border border-red-200 bg-[var(--danger-soft)] px-3 py-2 text-sm text-[var(--danger)]"
                >
                  {error}
                </div>
              )}

              <div className="space-y-1.5">
                <label
                  htmlFor="login-email"
                  className="text-sm font-medium text-[var(--ink-primary)]"
                >
                  Email
                </label>
                <Input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@opportunityos.local"
                />
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="login-password"
                  className="text-sm font-medium text-[var(--ink-primary)]"
                >
                  Password
                </label>
                <Input
                  id="login-password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                />
              </div>

              <Button type="submit" className="w-full" disabled={submitting}>
                <LogIn className="h-4 w-4" />
                {submitting ? "Signing in..." : "Sign in"}
              </Button>
            </form>

            <div className="mt-5 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-3 text-xs text-[var(--ink-secondary)] space-y-1">
              <p className="flex items-center gap-1.5 font-semibold text-[var(--ink-primary)]">
                <ShieldCheck className="h-3.5 w-3.5 text-[var(--brand-primary)]" />
                Local Development Accounts
              </p>
              <p>
                Seeded demo accounts (<code className="font-mono">student@opportunityos.local</code>{" "}
                and <code className="font-mono">admin@opportunityos.local</code>) are documented in{" "}
                <code className="font-mono">README.md</code>.
              </p>
            </div>

            <p className="mt-4 text-center text-sm text-[var(--ink-muted)]">
              New to OpportunityOS?{" "}
              <Link
                href="/register"
                className="font-medium text-[var(--brand-primary)] hover:underline"
              >
                Create an account
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
