"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  Bookmark,
  ExternalLink,
  Flag,
  FolderPlus,
  Rocket,
  Calendar,
  MapPin,
  Users,
  Database,
  IndianRupee,
} from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { OpportunityDetail } from "@/lib/types";
import { formatCategory, formatDateDisplay, formatMode } from "@/lib/utils";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  ExpiredBadge,
  ProvenanceBadge,
} from "@/components/opportunities/opportunity-badges";
import { EligibilityPanel } from "@/components/opportunities/eligibility-panel";

export default function OpportunityDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { pushToast } = useToast();
  const id = params?.id;

  const [opp, setOpp] = useState<OpportunityDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [prepDays, setPrepDays] = useState<"3" | "7" | "30">("7");
  const [preparing, setPreparing] = useState(false);

  const [reportOpen, setReportOpen] = useState(false);
  const [reportReason, setReportReason] = useState("inaccurate_eligibility");
  const [reportDetails, setReportDetails] = useState("");
  const [reporting, setReporting] = useState(false);

  useEffect(() => {
    if (!id) return;
    let active = true;
    apiFetch<OpportunityDetail>(`/api/v1/opportunities/${id}`)
      .then((data) => {
        if (active) setOpp(data);
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof ApiError ? err.detail : "Failed to load opportunity.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  const handleToggleSave = async () => {
    if (!opp) return;
    try {
      await apiFetch(`/api/v1/opportunities/${opp.id}/save`, {
        method: opp.is_saved ? "DELETE" : "POST",
      });
      setOpp({ ...opp, is_saved: !opp.is_saved });
      pushToast({
        title: opp.is_saved ? "Removed from Saved" : "Saved to your list",
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Save failed",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  const handlePrepare = async () => {
    if (!opp) return;
    setPreparing(true);
    try {
      await apiFetch(`/api/v1/opportunities/${opp.id}/prepare?template_days=${prepDays}`, {
        method: "POST",
      });
      pushToast({
        title: `${prepDays}-day preparation roadmap ready`,
        description: "Created prep roadmap, starter task, and application tracker entry.",
        tone: "success",
      });
      router.push("/learning");
    } catch (err) {
      pushToast({
        title: "Could not create prep bundle",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    } finally {
      setPreparing(false);
    }
  };

  const handleTrackApplication = async () => {
    if (!opp) return;
    try {
      await apiFetch("/api/v1/applications", {
        method: "POST",
        body: JSON.stringify({
          opportunity_id: opp.id,
          status: "interested",
          external_link: opp.registration_url || opp.official_source_url,
        }),
      });
      pushToast({
        title: "Added to Applications tracker",
        tone: "success",
      });
      router.push("/applications");
    } catch (err) {
      pushToast({
        title: "Could not track application",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  const handleReport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!opp) return;
    setReporting(true);
    try {
      await apiFetch(`/api/v1/opportunities/${opp.id}/report`, {
        method: "POST",
        body: JSON.stringify({ reason: reportReason, details: reportDetails || null }),
      });
      pushToast({
        title: "Report recorded",
        description: "Flagged for admin review in the moderation queue.",
        tone: "success",
      });
      setReportOpen(false);
      setReportDetails("");
    } catch (err) {
      pushToast({
        title: "Report failed",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    } finally {
      setReporting(false);
    }
  };

  if (loading) return <CardListSkeleton count={3} />;
  if (error || !opp) {
    return (
      <div className="space-y-4">
        <Button variant="ghost" asChild>
          <Link href="/discover">
            <ArrowLeft className="h-4 w-4" /> Back to Discover
          </Link>
        </Button>
        <div
          role="alert"
          className="rounded-xl border border-red-200 bg-[var(--danger-soft)] p-5 text-sm text-[var(--danger)]"
        >
          {error || "Opportunity not found."}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <Button variant="ghost" size="sm" asChild>
          <Link href="/discover">
            <ArrowLeft className="h-4 w-4" /> Back to Discover
          </Link>
        </Button>

        <Dialog open={reportOpen} onOpenChange={setReportOpen}>
          <DialogTrigger asChild>
            <Button variant="ghost" size="sm">
              <Flag className="h-4 w-4" /> Report listing
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Report listing issue</DialogTitle>
              <DialogDescription>
                Report broken links, expired dates, or incorrect eligibility rules for admin review.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleReport} className="space-y-3">
              <Select
                value={reportReason}
                onChange={(e) => setReportReason(e.target.value)}
                aria-label="Report reason"
              >
                <option value="inaccurate_eligibility">Inaccurate eligibility</option>
                <option value="expired">Already expired</option>
                <option value="broken_link">Broken source/registration URL</option>
                <option value="duplicate">Duplicate listing</option>
                <option value="spam">Spam / irrelevant</option>
                <option value="other">Other</option>
              </Select>
              <Textarea
                value={reportDetails}
                onChange={(e) => setReportDetails(e.target.value)}
                placeholder="Optional correction details..."
              />
              <div className="flex justify-end gap-2">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => setReportOpen(false)}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={reporting}>
                  {reporting ? "Sending..." : "Submit report"}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Header Card */}
      <Card>
        <CardContent className="p-6 space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <ProvenanceBadge
              isDemoData={opp.is_demo_data}
              sourcePlatform={opp.source_platform}
              verificationStatus={opp.verification_status}
            />
            <Badge variant="default">{formatCategory(opp.category)}</Badge>
            {opp.is_expired && <ExpiredBadge />}
            {opp.is_picked && <Badge variant="ai">Editorial Pick</Badge>}
            {opp.beginner_friendly && <Badge variant="positive">Beginner-friendly</Badge>}
          </div>

          <div>
            <h1 className="text-2xl font-bold text-[var(--ink-primary)]">{opp.title}</h1>
            <p className="text-sm text-[var(--ink-secondary)] mt-1">
              Organised by <span className="font-semibold">{opp.organiser}</span>
              {opp.organiser_type ? ` · ${opp.organiser_type.replace("_", " ")}` : ""}
            </p>
          </div>

          <p className="text-sm text-[var(--ink-secondary)] leading-relaxed whitespace-pre-line">
            {opp.description}
          </p>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 rounded-xl bg-[var(--bg-subtle)] p-4 text-xs">
            <div className="space-y-1">
              <span className="text-[var(--ink-muted)] flex items-center gap-1">
                <Calendar className="h-3.5 w-3.5" /> Application Deadline
              </span>
              <p className="font-semibold text-[var(--ink-primary)]">
                {formatDateDisplay(opp.application_deadline_at, {
                  isDateOnly: opp.is_date_only,
                  timezone: opp.timezone,
                })}
              </p>
            </div>
            <div className="space-y-1">
              <span className="text-[var(--ink-muted)] flex items-center gap-1">
                <Calendar className="h-3.5 w-3.5" /> Event Schedule
              </span>
              <p className="font-semibold text-[var(--ink-primary)]">
                {formatDateDisplay(opp.event_start_at, {
                  isDateOnly: opp.is_date_only,
                  timezone: opp.timezone,
                })}
              </p>
            </div>
            <div className="space-y-1">
              <span className="text-[var(--ink-muted)] flex items-center gap-1">
                <MapPin className="h-3.5 w-3.5" /> Mode & Location
              </span>
              <p className="font-semibold text-[var(--ink-primary)]">
                {formatMode(opp.mode)} ·{" "}
                {[opp.venue, opp.city, opp.state, opp.country].filter(Boolean).join(", ") ||
                  "Unspecified"}
              </p>
            </div>
            <div className="space-y-1">
              <span className="text-[var(--ink-muted)] flex items-center gap-1">
                <IndianRupee className="h-3.5 w-3.5" /> Fee, Stipend & Team
              </span>
              <p className="font-semibold text-[var(--ink-primary)]">
                {opp.is_free === true
                  ? "Free entry"
                  : opp.is_free === false
                  ? opp.fee_amount || "Paid (fee unspecified)"
                  : "Fee unknown"}
                {opp.stipend_text ? ` · ${opp.stipend_text}` : ""}
                {opp.prize_text ? ` · ${opp.prize_text}` : ""}
                {opp.team_size_min
                  ? ` · Team ${opp.team_size_min}–${opp.team_size_max || opp.team_size_min}`
                  : ""}
              </p>
            </div>
          </div>

          {/* Action Bar */}
          <div className="flex flex-wrap items-center gap-2.5 pt-2">
            <Button
              variant={opp.is_saved ? "default" : "outline"}
              onClick={handleToggleSave}
            >
              <Bookmark className="h-4 w-4" />
              {opp.is_saved ? "Saved" : "Save"}
            </Button>

            <Button variant="secondary" onClick={handleTrackApplication}>
              <FolderPlus className="h-4 w-4" />
              Track application
            </Button>

            <div className="flex items-center gap-1.5 rounded-lg border border-[var(--border-subtle)] bg-white p-1">
              <Select
                aria-label="Preparation template days"
                value={prepDays}
                onChange={(e) => setPrepDays(e.target.value as "3" | "7" | "30")}
                className="h-8 border-0 w-28"
              >
                <option value="3">3-day prep</option>
                <option value="7">7-day prep</option>
                <option value="30">30-day prep</option>
              </Select>
              <Button size="sm" disabled={preparing} onClick={handlePrepare}>
                <Rocket className="h-3.5 w-3.5" />
                {preparing ? "Preparing..." : "Prepare for this"}
              </Button>
            </div>

            <div className="flex flex-wrap gap-2 ml-auto">
              {opp.official_source_url && (
                <Button variant="outline" size="sm" asChild>
                  <a
                    href={opp.official_source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    Official source <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </Button>
              )}
              {opp.registration_url && (
                <Button size="sm" asChild>
                  <a
                    href={opp.registration_url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    Organiser registration <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </Button>
              )}
            </div>
          </div>

          {/* Provenance & Skills metadata */}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-[var(--border-subtle)] text-xs text-[var(--ink-muted)]">
            <span className="inline-flex items-center gap-1.5">
              <Database className="h-3.5 w-3.5" />
              Source: {opp.source_platform} · Last checked:{" "}
              {formatDateDisplay(opp.last_checked_at)}
            </span>
            {opp.skills.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                <Users className="h-3.5 w-3.5" />
                {opp.skills.map((s) => (
                  <Badge key={s.skill_id} variant="neutral">
                    {s.name} ({s.requirement_level})
                  </Badge>
                ))}
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Source Eligibility Text */}
      {opp.requirements?.source_eligibility_text && (
        <Card>
          <CardHeader>
            <CardTitle>Published Source Eligibility Text</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-[var(--ink-secondary)]">
            {opp.requirements.source_eligibility_text}
          </CardContent>
        </Card>
      )}

      {/* Eligibility & Relevance Panel */}
      <EligibilityPanel report={opp.eligibility_report} />
    </div>
  );
}
