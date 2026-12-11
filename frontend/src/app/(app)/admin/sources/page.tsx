"use client";

import React, { useEffect, useState } from "react";
import { Database, RefreshCw, ShieldAlert } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { SourceStatusItem, SyncRunItem } from "@/lib/types";
import { formatDateDisplay } from "@/lib/utils";
import { useAuth } from "@/components/layout/auth-context";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";

interface AdminOverview {
  counts: {
    total_opportunities: number;
    sample_listings: number;
    verified_live_listings: number;
    pending_review: number;
    expired_listings: number;
    open_reports: number;
    sync_runs: number;
  };
  runtime: {
    database: { connected: boolean; dialect: string };
    worker: { mode: string; redis_configured: boolean };
  };
}

export default function AdminSourcesPage() {
  const { user } = useAuth();
  const { pushToast } = useToast();
  const [sources, setSources] = useState<SourceStatusItem[]>([]);
  const [runs, setRuns] = useState<SyncRunItem[]>([]);
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState<string | null>(null);
  const [forbidden, setForbidden] = useState(false);

  const loadData = () => {
    Promise.all([
      apiFetch<SourceStatusItem[]>("/api/v1/sources"),
      apiFetch<SyncRunItem[]>("/api/v1/sources/runs"),
      apiFetch<AdminOverview>("/api/v1/admin/overview"),
    ])
      .then(([s, r, o]) => {
        setSources(s);
        setRuns(r);
        setOverview(o);
        setForbidden(false);
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 403) {
          setForbidden(true);
        }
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
    Promise.all([
      apiFetch<SourceStatusItem[]>("/api/v1/sources"),
      apiFetch<SyncRunItem[]>("/api/v1/sources/runs"),
      apiFetch<AdminOverview>("/api/v1/admin/overview"),
    ])
      .then(([s, r, o]) => {
        if (!active) return;
        setSources(s);
        setRuns(r);
        setOverview(o);
      })
      .catch((err) => {
        if (active && err instanceof ApiError && err.status === 403) {
          setForbidden(true);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [user]);

  const handleSync = async (key: "hackalendar" | "brabble" | "all") => {
    setSyncing(key);
    try {
      await apiFetch(`/api/v1/sources/sync?source_key=${key}`, { method: "POST" });
      pushToast({ title: `Sync completed for ${key}`, tone: "success" });
      loadData();
    } catch (err) {
      pushToast({
        title: "Sync error",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    } finally {
      setSyncing(null);
    }
  };

  if (loading) return <CardListSkeleton count={3} />;
  if (forbidden || user?.role !== "admin") {
    return (
      <Card className="border-red-200 bg-[var(--danger-soft)]">
        <CardContent className="p-6 flex items-center gap-3 text-sm text-[var(--danger)]">
          <ShieldAlert className="h-5 w-5 shrink-0" />
          <span>
            403 Admin Access Required — Only seeded or designated administrators can manage source
            ingestion and moderation queues.
          </span>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Database className="h-5 w-5 text-[var(--brand-primary)]" />
            Admin Source Health & Observability
          </h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            Monitor external connectors, manual refresh jobs, and listing quality metrics.
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            disabled={syncing !== null}
            onClick={() => handleSync("hackalendar")}
          >
            <RefreshCw className={`h-4 w-4 ${syncing === "hackalendar" ? "animate-spin" : ""}`} />
            Sync Hackalendar
          </Button>
          <Button
            disabled={syncing !== null}
            onClick={() => handleSync("all")}
          >
            <RefreshCw className={`h-4 w-4 ${syncing === "all" ? "animate-spin" : ""}`} />
            Sync All Connectors
          </Button>
        </div>
      </div>

      {overview && (
        <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {[
            { label: "Total Listings", val: overview.counts.total_opportunities },
            { label: "Verified Live", val: overview.counts.verified_live_listings },
            { label: "Sample Listings", val: overview.counts.sample_listings },
            { label: "Pending Review", val: overview.counts.pending_review },
            { label: "Open Reports", val: overview.counts.open_reports },
            { label: "Worker Mode", val: overview.runtime.worker.mode },
          ].map((stat) => (
            <Card key={stat.label}>
              <CardContent className="p-3.5">
                <p className="text-[11px] font-medium text-[var(--ink-muted)]">{stat.label}</p>
                <p className="text-lg font-bold mt-0.5 truncate">{String(stat.val)}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Connectors List */}
      <div className="grid gap-4 md:grid-cols-2">
        {sources.map((src) => (
          <Card key={src.id}>
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <CardTitle>{src.name}</CardTitle>
                <Badge
                  variant={
                    src.last_error
                      ? "warning"
                      : src.requires_api_key && !src.auth_configured
                      ? "warning"
                      : "positive"
                  }
                >
                  {src.requires_api_key && !src.auth_configured
                    ? "API key unset"
                    : src.is_enabled
                    ? "Enabled"
                    : "Disabled"}
                </Badge>
              </div>
              <CardDescription>{src.attribution_text}</CardDescription>
            </CardHeader>
            <CardContent className="text-xs space-y-1.5 text-[var(--ink-secondary)]">
              <p>
                <strong>Listings in catalogue:</strong> {src.total_opportunities}
              </p>
              <p>
                <strong>Last sync:</strong> {formatDateDisplay(src.last_sync_at)}
              </p>
              <p>
                <strong>Rate limit / policy:</strong> {src.rate_limit_info || "Standard"}
              </p>
              {src.last_error && (
                <p className="rounded bg-amber-50 p-2 text-amber-900">
                  Last notice: {src.last_error}
                </p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Sync Run History */}
      <Card>
        <CardHeader>
          <CardTitle>Ingestion Run History</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          {runs.length === 0 ? (
            <p className="text-sm text-[var(--ink-muted)]">
              No remote connector syncs have run yet. Click &ldquo;Sync Hackalendar&rdquo; above
              to fetch live hackathon metadata.
            </p>
          ) : (
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[var(--border-subtle)] text-[var(--ink-muted)]">
                  <th className="py-2 pr-4">Source</th>
                  <th className="py-2 pr-4">Status</th>
                  <th className="py-2 pr-4">Mode</th>
                  <th className="py-2 pr-4">Fetched / Created / Updated</th>
                  <th className="py-2 pr-4">Started</th>
                  <th className="py-2">Notes</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => (
                  <tr key={run.id} className="border-b border-[var(--border-subtle)]">
                    <td className="py-2 pr-4 font-semibold">{run.source_key}</td>
                    <td className="py-2 pr-4">
                      <Badge
                        variant={
                          run.status === "success"
                            ? "positive"
                            : run.status === "failed"
                            ? "danger"
                            : "warning"
                        }
                      >
                        {run.status}
                      </Badge>
                    </td>
                    <td className="py-2 pr-4">{run.worker_mode}</td>
                    <td className="py-2 pr-4 font-mono">
                      {run.records_fetched} / +{run.records_created} / ~{run.records_updated}
                    </td>
                    <td className="py-2 pr-4">{formatDateDisplay(run.started_at)}</td>
                    <td className="py-2 text-[var(--ink-muted)]">{run.error_message || "OK"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
