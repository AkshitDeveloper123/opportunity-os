"use client";

import React, { useEffect, useState } from "react";
import { ShieldCheck, CheckCircle2, XCircle, Clock, ShieldAlert, GitMerge } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import { useAuth } from "@/components/layout/auth-context";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";

interface ReviewListing {
  id: string;
  title: string;
  summary: string;
  organiser: string;
  category: string;
  mode: string;
  source_platform: string;
  is_demo_data: boolean;
  verification_status: string;
  official_source_url?: string | null;
}

interface ReviewReport {
  id: string;
  opportunity_id: string;
  opportunity_title: string;
  reason: string;
  details?: string | null;
  status: string;
}

export default function AdminReviewPage() {
  const { user } = useAuth();
  const { pushToast } = useToast();
  const [listings, setListings] = useState<ReviewListing[]>([]);
  const [reports, setReports] = useState<ReviewReport[]>([]);
  const [mergeTargetIds, setMergeTargetIds] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [forbidden, setForbidden] = useState(false);

  const loadQueue = () => {
    apiFetch<{ listings: ReviewListing[]; reports: ReviewReport[] }>("/api/v1/admin/review")
      .then((res) => {
        setListings(res.listings);
        setReports(res.reports);
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 403) setForbidden(true);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    let active = true;
    if (user?.role !== "admin") {
      Promise.resolve().then(() => {
        if (active) {
          setForbidden(true);
          setLoading(false);
        }
      });
      return () => {
        active = false;
      };
    }
    apiFetch<{ listings: ReviewListing[]; reports: ReviewReport[] }>("/api/v1/admin/review")
      .then((res) => {
        if (!active) return;
        setListings(res.listings);
        setReports(res.reports);
      })
      .catch((err) => {
        if (active && err instanceof ApiError && err.status === 403) setForbidden(true);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [user]);

  const handleAction = async (
    oppId: string,
    action: "approve" | "reject" | "expire" | "merge"
  ) => {
    try {
      await apiFetch(`/api/v1/admin/review/${oppId}`, {
        method: "POST",
        body: JSON.stringify({
          action,
          merge_target_id: action === "merge" ? mergeTargetIds[oppId] || null : null,
        }),
      });
      pushToast({ title: `Listing ${action} applied`, tone: "success" });
      loadQueue();
    } catch (err) {
      pushToast({
        title: "Moderation action failed",
        description: err instanceof ApiError ? err.detail : "Check inputs.",
        tone: "error",
      });
    }
  };

  if (loading) return <CardListSkeleton count={3} />;
  if (forbidden || user?.role !== "admin") {
    return (
      <Card className="border-red-200 bg-[var(--danger-soft)]">
        <CardContent className="p-6 flex items-center gap-3 text-sm text-[var(--danger)]">
          <ShieldAlert className="h-5 w-5 shrink-0" />
          <span>403 Admin Access Required — Review queue is restricted to administrators.</span>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-[var(--brand-primary)]" />
          Listing Moderation & Duplicate Review
        </h1>
        <p className="text-sm text-[var(--ink-muted)] mt-1">
          Approve student submissions, expire closed events, reject spam, or merge duplicates.
        </p>
      </div>

      {reports.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>User Reports ({reports.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {reports.map((rep) => (
              <div
                key={rep.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--border-subtle)] p-3 text-xs"
              >
                <div>
                  <span className="font-semibold text-sm">{rep.opportunity_title}</span>
                  <p className="text-[var(--ink-muted)]">
                    Reason: {rep.reason} {rep.details ? `— ${rep.details}` : ""}
                  </p>
                </div>
                <Badge variant={rep.status === "open" ? "warning" : "positive"}>
                  {rep.status}
                </Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      <div className="space-y-3">
        {listings.map((item) => (
          <Card key={item.id}>
            <CardContent className="p-4 space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1 min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge
                      variant={
                        item.verification_status === "verified"
                          ? "positive"
                          : item.verification_status === "pending_review"
                          ? "warning"
                          : "neutral"
                      }
                    >
                      {item.verification_status}
                    </Badge>
                    {item.is_demo_data && <Badge variant="sample">Sample listing</Badge>}
                    <span className="text-xs text-[var(--ink-muted)] font-mono">{item.id}</span>
                  </div>
                  <h3 className="text-base font-semibold">{item.title}</h3>
                  <p className="text-xs text-[var(--ink-muted)]">
                    {item.organiser} · {item.source_platform} · {item.category}
                  </p>
                  <p className="text-sm text-[var(--ink-secondary)]">{item.summary}</p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Button size="sm" onClick={() => handleAction(item.id, "approve")}>
                    <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => handleAction(item.id, "expire")}
                  >
                    <Clock className="h-3.5 w-3.5" /> Expire
                  </Button>
                  <Button
                    size="sm"
                    variant="destructive"
                    onClick={() => handleAction(item.id, "reject")}
                  >
                    <XCircle className="h-3.5 w-3.5" /> Reject
                  </Button>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[var(--border-subtle)]">
                <Input
                  className="max-w-xs h-8 text-xs font-mono"
                  placeholder="Target canonical UUID to merge into..."
                  value={mergeTargetIds[item.id] || ""}
                  onChange={(e) =>
                    setMergeTargetIds((prev) => ({ ...prev, [item.id]: e.target.value }))
                  }
                />
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => handleAction(item.id, "merge")}
                >
                  <GitMerge className="h-3.5 w-3.5" /> Merge duplicate
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
