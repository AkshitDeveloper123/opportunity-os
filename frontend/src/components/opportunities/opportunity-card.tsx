"use client";

import React from "react";
import Link from "next/link";
import {
  Bookmark,
  EyeOff,
  MapPin,
  Calendar,
  ExternalLink,
  Sparkles,
  Users,
  IndianRupee,
} from "lucide-react";
import type { OpportunityListItem } from "@/lib/types";
import { formatCategory, formatDateDisplay, formatMode, cn } from "@/lib/utils";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  EligibilityBadge,
  ExpiredBadge,
  ProvenanceBadge,
} from "@/components/opportunities/opportunity-badges";

interface OpportunityCardProps {
  item: OpportunityListItem;
  viewMode?: "grid" | "list";
  onToggleSave?: (id: string, currentlySaved: boolean) => void;
  onDismiss?: (id: string) => void;
}

export function OpportunityCard({
  item,
  viewMode = "grid",
  onToggleSave,
  onDismiss,
}: OpportunityCardProps) {
  const locationParts = [item.city, item.state, item.country].filter(Boolean);
  const locationText =
    item.mode === "online"
      ? item.country
        ? `${item.country}`
        : "Remote / region unspecified"
      : locationParts.join(", ") || "Location unspecified";

  const feeLabel =
    item.is_free === true
      ? "Free"
      : item.is_free === false
      ? item.fee_amount || "Paid (fee unspecified)"
      : "Fee unknown";

  return (
    <Card
      className={cn(
        "transition-shadow hover:shadow-md",
        item.is_expired && "opacity-80 bg-slate-50/70"
      )}
    >
      <CardContent
        className={cn(
          "p-5",
          viewMode === "list" && "sm:flex sm:items-start sm:justify-between sm:gap-6"
        )}
      >
        <div className="min-w-0 flex-1 space-y-3">
          {/* Top badges row */}
          <div className="flex flex-wrap items-center gap-1.5">
            <ProvenanceBadge
              isDemoData={item.is_demo_data}
              sourcePlatform={item.source_platform}
              verificationStatus={item.verification_status}
            />
            <Badge variant="default">{formatCategory(item.category)}</Badge>
            <EligibilityBadge status={item.eligibility_status} />
            {item.is_expired && <ExpiredBadge />}
            <Badge variant="neutral" title="Relevance score (separate from eligibility)">
              <Sparkles className="h-3 w-3 text-[var(--ai-accent)]" />
              Relevance {item.relevance_score}/100
            </Badge>
            {item.beginner_friendly && (
              <Badge variant="positive">Beginner-friendly</Badge>
            )}
          </div>

          {/* Title & Organiser */}
          <div>
            <Link
              href={`/opportunities/${item.id}`}
              className="text-base font-semibold text-[var(--ink-primary)] hover:text-[var(--brand-primary)] hover:underline"
            >
              {item.title}
            </Link>
            <p className="text-xs text-[var(--ink-muted)] mt-0.5">
              Organised by <span className="font-medium text-[var(--ink-secondary)]">{item.organiser}</span>
            </p>
          </div>

          <p className="text-sm text-[var(--ink-secondary)] line-clamp-2">
            {item.summary}
          </p>

          {/* Metadata row */}
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-[var(--ink-muted)]">
            <span className="inline-flex items-center gap-1">
              <MapPin className="h-3.5 w-3.5" />
              {formatMode(item.mode)} · {locationText}
            </span>
            <span className="inline-flex items-center gap-1">
              <Calendar className="h-3.5 w-3.5" />
              Deadline:{" "}
              {formatDateDisplay(item.application_deadline_at, {
                isDateOnly: item.is_date_only,
                timezone: item.timezone,
              })}
            </span>
            <span className="inline-flex items-center gap-1 font-medium text-[var(--ink-secondary)]">
              {item.urgency_label}
            </span>
            {item.team_size_min && (
              <span className="inline-flex items-center gap-1">
                <Users className="h-3.5 w-3.5" />
                Team {item.team_size_min}–{item.team_size_max || item.team_size_min}
              </span>
            )}
            <span className="inline-flex items-center gap-1">
              <IndianRupee className="h-3.5 w-3.5" />
              {feeLabel}
              {item.stipend_text ? ` · ${item.stipend_text}` : ""}
              {item.prize_text ? ` · ${item.prize_text}` : ""}
            </span>
          </div>

          {/* Match reason snippet */}
          {item.match_reasons.length > 0 && (
            <p className="rounded-lg bg-[var(--bg-subtle)] px-3 py-1.5 text-xs text-[var(--ink-secondary)]">
              <span className="font-semibold text-[var(--ink-primary)]">Why matched: </span>
              {item.match_reasons[0]}
            </p>
          )}
        </div>

        {/* Actions */}
        <div
          className={cn(
            "flex items-center gap-2 pt-3 border-t border-[var(--border-subtle)] mt-3",
            viewMode === "list" &&
              "sm:flex-col sm:items-end sm:border-t-0 sm:pt-0 sm:mt-0 sm:shrink-0"
          )}
        >
          <div className="flex items-center gap-1.5">
            {onToggleSave && (
              <Button
                variant={item.is_saved ? "default" : "outline"}
                size="sm"
                onClick={() => onToggleSave(item.id, item.is_saved)}
                aria-label={item.is_saved ? "Unsave opportunity" : "Save opportunity"}
              >
                <Bookmark
                  className={cn("h-3.5 w-3.5", item.is_saved && "fill-current")}
                />
                {item.is_saved ? "Saved" : "Save"}
              </Button>
            )}
            {onDismiss && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onDismiss(item.id)}
                title="Hide from feed"
                aria-label="Hide opportunity"
              >
                <EyeOff className="h-3.5 w-3.5" />
              </Button>
            )}
          </div>
          <div className="flex items-center gap-1.5 ml-auto sm:ml-0">
            <Button variant="secondary" size="sm" asChild>
              <Link href={`/opportunities/${item.id}`}>View details</Link>
            </Button>
            {item.registration_url && (
              <Button variant="ghost" size="sm" asChild>
                <a
                  href={item.registration_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  title="Open organiser registration page"
                >
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </Button>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
