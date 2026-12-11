import React from "react";
import Link from "next/link";
import {
  CheckCircle2,
  XCircle,
  HelpCircle,
  Sparkles,
  Clock,
  ShieldCheck,
  Gauge,
} from "lucide-react";
import type { EligibilityReport } from "@/lib/types";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { EligibilityBadge } from "@/components/opportunities/opportunity-badges";

export function EligibilityPanel({ report }: { report: EligibilityReport }) {
  const breakdownItems = [
    { label: "Category fit", value: report.score_breakdown.category_fit, max: 20 },
    { label: "Topics & interests", value: report.score_breakdown.interests_and_topics, max: 20 },
    { label: "Skills overlap", value: report.score_breakdown.skills_overlap, max: 25 },
    { label: "Mode fit", value: report.score_breakdown.mode_fit, max: 15 },
    { label: "Location fit", value: report.score_breakdown.location_fit, max: 10 },
    { label: "Cost / stipend", value: report.score_breakdown.cost_and_stipend_fit, max: 5 },
    { label: "Beginner suitability", value: report.score_breakdown.beginner_fit, max: 5 },
  ];

  return (
    <div className="space-y-4">
      {/* Separate Indicators Row */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="p-4 space-y-1">
            <span className="text-xs font-medium text-[var(--ink-muted)] flex items-center gap-1">
              <ShieldCheck className="h-3.5 w-3.5" /> Eligibility
            </span>
            <div>
              <EligibilityBadge status={report.status} />
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 space-y-1">
            <span className="text-xs font-medium text-[var(--ink-muted)] flex items-center gap-1">
              <Sparkles className="h-3.5 w-3.5 text-[var(--ai-accent)]" /> Relevance
            </span>
            <p className="text-lg font-bold text-[var(--ink-primary)]">
              {report.relevance_score}
              <span className="text-xs font-normal text-[var(--ink-muted)]"> / 100</span>
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 space-y-1">
            <span className="text-xs font-medium text-[var(--ink-muted)] flex items-center gap-1">
              <Clock className="h-3.5 w-3.5 text-[var(--warning)]" /> Urgency
            </span>
            <p className="text-sm font-semibold text-[var(--ink-primary)]">
              {report.urgency_label}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 space-y-1">
            <span className="text-xs font-medium text-[var(--ink-muted)] flex items-center gap-1">
              <Gauge className="h-3.5 w-3.5 text-[var(--brand-primary)]" /> Prep Effort & Source
            </span>
            <p className="text-sm font-semibold text-[var(--ink-primary)]">
              {report.effort_hours ? `~${report.effort_hours}h prep` : "Effort unestimated"} ·{" "}
              <span className="font-normal text-[var(--ink-secondary)]">
                {report.reliability_label}
              </span>
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Hard Eligibility Rule Audit */}
      <Card>
        <CardHeader>
          <CardTitle>Deterministic Eligibility Audit</CardTitle>
          <CardDescription>
            Eligibility is evaluated strictly from explicit requirements and your profile.
            Missing rules or unset profile fields stay uncertain—never assumed eligible.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {report.passed_reasons.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-xs font-semibold uppercase tracking-wide text-[var(--positive)]">
                Passed rules
              </p>
              <ul className="space-y-1">
                {report.passed_reasons.map((r, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-[var(--ink-secondary)]">
                    <CheckCircle2 className="h-4 w-4 text-[var(--positive)] shrink-0 mt-0.5" />
                    <span>{r}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {report.failed_reasons.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-xs font-semibold uppercase tracking-wide text-[var(--danger)]">
                Failed / Excluded
              </p>
              <ul className="space-y-1">
                {report.failed_reasons.map((r, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-[var(--ink-secondary)]">
                    <XCircle className="h-4 w-4 text-[var(--danger)] shrink-0 mt-0.5" />
                    <span>{r}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {report.unknown_reasons.length > 0 && (
            <div className="space-y-2 rounded-lg border border-amber-200 bg-[var(--warning-soft)] p-3.5">
              <p className="text-xs font-semibold uppercase tracking-wide text-[var(--warning)]">
                Unknown / Unverified Requirements
              </p>
              <ul className="space-y-1">
                {report.unknown_reasons.map((r, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-amber-950">
                    <HelpCircle className="h-4 w-4 text-[var(--warning)] shrink-0 mt-0.5" />
                    <span>{r}</span>
                  </li>
                ))}
              </ul>
              {report.missing_profile_fields.length > 0 && (
                <div className="pt-1 flex flex-wrap items-center justify-between gap-2">
                  <p className="text-xs text-amber-900">
                    Missing profile fields: {report.missing_profile_fields.join(", ")}
                  </p>
                  <Button variant="outline" size="sm" asChild>
                    <Link href="/profile">Update profile to resolve</Link>
                  </Button>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Explainable Relevance Breakdown */}
      <Card>
        <CardHeader>
          <CardTitle>Why This Matches You</CardTitle>
          <CardDescription>{report.score_breakdown.weights_note}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <ul className="space-y-1 text-sm text-[var(--ink-secondary)]">
            {report.match_reasons.map((reason, idx) => (
              <li key={idx} className="flex items-center gap-2">
                <Sparkles className="h-3.5 w-3.5 text-[var(--ai-accent)] shrink-0" />
                <span>{reason}</span>
              </li>
            ))}
          </ul>

          <div className="grid gap-2.5 sm:grid-cols-2 pt-2">
            {breakdownItems.map((item) => {
              const pct = Math.min(100, Math.round((item.value / item.max) * 100));
              return (
                <div key={item.label} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-[var(--ink-secondary)]">{item.label}</span>
                    <span className="font-mono text-[var(--ink-primary)]">
                      {item.value}/{item.max}
                    </span>
                  </div>
                  <div className="h-1.5 w-full rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-[var(--brand-primary)]"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
