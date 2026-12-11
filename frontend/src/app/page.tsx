"use client";

import React, { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Compass,
  ShieldCheck,
  CalendarCheck,
  Sparkles,
  ArrowRight,
  CheckCircle2,
} from "lucide-react";
import { useAuth } from "@/components/layout/auth-context";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function HomePage() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && user) {
      router.replace("/dashboard");
    }
  }, [loading, user, router]);

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--ink-primary)]">
      <header className="border-b border-[var(--border-subtle)] bg-white">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--brand-primary)] text-white font-bold text-sm">
              O
            </div>
            <span className="text-base font-bold tracking-tight">
              OpportunityOS
            </span>
          </div>
          <div className="flex items-center gap-3">
            <Button variant="ghost" asChild>
              <Link href="/login">Sign in</Link>
            </Button>
            <Button asChild>
              <Link href="/register">Create account</Link>
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-12 sm:px-6 sm:py-16 space-y-12">
        <section className="max-w-3xl space-y-5">
          <p className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-[var(--brand-soft)] px-3 py-1 text-xs font-semibold text-[var(--brand-primary)]">
            Engineering Student Operating System
          </p>
          <h1 className="text-3xl font-bold tracking-tight sm:text-5xl text-[var(--ink-primary)] leading-tight">
            Never miss an opportunity. Never lose track of what matters.
          </h1>
          <p className="text-base sm:text-lg text-[var(--ink-secondary)] leading-relaxed">
            Discover verified hackathons, internships, research fellowships, and open-source
            programmes with transparent eligibility verification, explainable matching, and a
            complete personal execution workspace.
          </p>
          <div className="flex flex-wrap gap-3 pt-1">
            <Button size="lg" asChild>
              <Link href="/register">
                Get started
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button size="lg" variant="outline" asChild>
              <Link href="/login">Sign in to workspace</Link>
            </Button>
          </div>
        </section>

        <section className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
          <Card>
            <CardHeader>
              <Compass className="h-5 w-5 text-[var(--brand-primary)] mb-1" />
              <CardTitle>Opportunity Radar</CardTitle>
            </CardHeader>
            <CardContent className="text-sm text-[var(--ink-secondary)]">
              Hackathon-strong discovery across 10 categories with real provenance, deadlines, and
              explicit sample vs live source labels.
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <ShieldCheck className="h-5 w-5 text-[var(--positive)] mb-1" />
              <CardTitle>Honest Eligibility</CardTitle>
            </CardHeader>
            <CardContent className="text-sm text-[var(--ink-secondary)]">
              Hard eligibility is never guessed. Missing profile or source rules stay{" "}
              <span className="font-medium text-[var(--warning)]">uncertain</span>, separate from
              relevance score.
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CalendarCheck className="h-5 w-5 text-[var(--warning)] mb-1" />
              <CardTitle>Deadlines & Prep</CardTitle>
            </CardHeader>
            <CardContent className="text-sm text-[var(--ink-secondary)]">
              Track applications, tasks, subtasks, weekly schedules, `.ics` calendar exports, and
              3/7/30-day learning roadmaps.
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <Sparkles className="h-5 w-5 text-[var(--ai-accent)] mb-1" />
              <CardTitle>Controlled Assistant</CardTitle>
            </CardHeader>
            <CardContent className="text-sm text-[var(--ink-secondary)]">
              Works fully without AI keys; when OpenAI or Gemini is enabled, proposals require
              explicit student approval before changing tasks.
            </CardContent>
          </Card>
        </section>

        <section className="rounded-xl border border-[var(--border-subtle)] bg-white p-6">
          <h2 className="text-sm font-semibold text-[var(--ink-primary)] mb-3">
            Built with transparent defaults
          </h2>
          <div className="grid gap-3 sm:grid-cols-3 text-sm text-[var(--ink-secondary)]">
            <div className="flex items-start gap-2">
              <CheckCircle2 className="h-4 w-4 text-[var(--positive)] shrink-0 mt-0.5" />
              <span>Local sample catalogue clearly marked Sample listing</span>
            </div>
            <div className="flex items-start gap-2">
              <CheckCircle2 className="h-4 w-4 text-[var(--positive)] shrink-0 mt-0.5" />
              <span>Hackalendar & optional Brabble connectors with source attribution</span>
            </div>
            <div className="flex items-start gap-2">
              <CheckCircle2 className="h-4 w-4 text-[var(--positive)] shrink-0 mt-0.5" />
              <span>Honest integration states for email, calendar, and AI providers</span>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
