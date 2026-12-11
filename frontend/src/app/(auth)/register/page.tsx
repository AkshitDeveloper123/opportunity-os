"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { UserPlus } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import { useAuth } from "@/components/layout/auth-context";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function RegisterPage() {
  const router = useRouter();
  const { refreshSession } = useAuth();
  const { pushToast } = useToast();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    setSubmitting(true);
    try {
      await apiFetch("/api/v1/auth/register", {
        method: "POST",
        body: JSON.stringify({
          full_name: fullName,
          email,
          password,
        }),
      });
      await refreshSession();
      pushToast({ title: "Account created", description: "Let's configure your student profile.", tone: "success" });
      router.push("/onboarding");
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Registration failed. Please verify your details.";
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
            Create your engineering student workspace
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Create student account</CardTitle>
            <CardDescription>
              Start minimal—your branch, skills, and preferences stay editable anytime.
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
                <label htmlFor="reg-name" className="text-sm font-medium">
                  Full name
                </label>
                <Input
                  id="reg-name"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Ananya Kulkarni"
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="reg-email" className="text-sm font-medium">
                  Email
                </label>
                <Input
                  id="reg-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="ananya@college.edu"
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="reg-password" className="text-sm font-medium">
                  Password
                </label>
                <Input
                  id="reg-password"
                  type="password"
                  autoComplete="new-password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 8 characters"
                />
              </div>

              <Button type="submit" className="w-full" disabled={submitting}>
                <UserPlus className="h-4 w-4" />
                {submitting ? "Creating account..." : "Create account"}
              </Button>
            </form>

            <p className="mt-4 text-center text-sm text-[var(--ink-muted)]">
              Already have an account?{" "}
              <Link
                href="/login"
                className="font-medium text-[var(--brand-primary)] hover:underline"
              >
                Sign in
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
