"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Bookmark,
  CheckCircle2,
  Clock,
  FolderKanban,
  Inbox,
  Bell,
  ArrowRight,
  AlertCircle,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { apiFetch, ApiError } from "@/lib/api";
import type { NotificationItem, OpportunityListItem } from "@/lib/types";
import { formatDateDisplay } from "@/lib/utils";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";
import {
  EligibilityBadge,
  ProvenanceBadge,
} from "@/components/opportunities/opportunity-badges";

interface DashboardData {
  welcome: {
    full_name: string;
    branch?: string | null;
    academic_year?: number | null;
    city?: string | null;
  };
  counts: {
    saved: number;
    applications: number;
    pending_tasks: number;
    unread_inbox: number;
  };
  top_matches: OpportunityListItem[];
  closing_soon: OpportunityListItem[];
  recently_added: OpportunityListItem[];
  upcoming_tasks: Array<{
    id: string;
    title: string;
    priority: string;
    status: string;
    due_at?: string | null;
  }>;
  recent_inbox: Array<{
    id: string;
    title: string;
    status: string;
    source_type: string;
  }>;
  suggested_next_actions: string[];
  charts: {
    opportunities_by_category: Array<{ category: string; count: number }>;
    application_pipeline: Array<{ status: string; count: number }>;
    is_sample_included: boolean;
  };
  email_notifications_configured: boolean;
}

export default function DashboardPage() {
  const { pushToast } = useToast();
  const [data, setData] = useState<DashboardData | null>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiFetch<DashboardData>("/api/v1/dashboard"),
      apiFetch<NotificationItem[]>("/api/v1/notifications"),
    ])
      .then(([dash, notifs]) => {
        if (!active) return;
        setData(dash);
        setNotifications(notifs);
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof ApiError ? err.detail : "Failed to load dashboard.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleMarkRead = async (id: string) => {
    try {
      await apiFetch(`/api/v1/notifications/${id}/read`, { method: "POST" });
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n))
      );
    } catch {
      pushToast({ title: "Could not mark read", tone: "error" });
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await apiFetch("/api/v1/notifications/read-all", { method: "POST" });
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      pushToast({ title: "All notifications marked read", tone: "success" });
    } catch {
      pushToast({ title: "Could not mark all read", tone: "error" });
    }
  };

  if (loading) return <CardListSkeleton count={4} />;
  if (error || !data) {
    return (
      <div
        role="alert"
        className="rounded-xl border border-red-200 bg-[var(--danger-soft)] p-5 text-sm text-[var(--danger)]"
      >
        {error || "Dashboard unavailable."}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[var(--ink-primary)]">
            Welcome back, {data.welcome.full_name}
          </h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            {[
              data.welcome.branch,
              data.welcome.academic_year ? `Year ${data.welcome.academic_year}` : null,
              data.welcome.city,
            ]
              .filter(Boolean)
              .join(" · ") || "Complete your engineering profile for tailored eligibility checks."}
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" asChild>
            <Link href="/discover">Browse Radar</Link>
          </Button>
          <Button asChild>
            <Link href="/assistant">Ask Assistant</Link>
          </Button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-[var(--ink-muted)]">Saved Listings</p>
              <p className="text-2xl font-bold mt-1">{data.counts.saved}</p>
            </div>
            <Bookmark className="h-5 w-5 text-[var(--brand-primary)]" />
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-[var(--ink-muted)]">Applications</p>
              <p className="text-2xl font-bold mt-1">{data.counts.applications}</p>
            </div>
            <FolderKanban className="h-5 w-5 text-[var(--positive)]" />
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-[var(--ink-muted)]">Pending Tasks</p>
              <p className="text-2xl font-bold mt-1">{data.counts.pending_tasks}</p>
            </div>
            <Clock className="h-5 w-5 text-[var(--warning)]" />
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-[var(--ink-muted)]">Unread Captures</p>
              <p className="text-2xl font-bold mt-1">{data.counts.unread_inbox}</p>
            </div>
            <Inbox className="h-5 w-5 text-[var(--ai-accent)]" />
          </CardContent>
        </Card>
      </div>

      {/* Suggested Next Actions */}
      <Card>
        <CardHeader>
          <CardTitle>Suggested Next Actions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {data.suggested_next_actions.map((action, idx) => (
            <div key={idx} className="flex items-start gap-2.5 text-sm text-[var(--ink-secondary)]">
              <CheckCircle2 className="h-4 w-4 text-[var(--brand-primary)] shrink-0 mt-0.5" />
              <span>{action}</span>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Top Matches & Closing Soon */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Top Matching Opportunities</CardTitle>
              <CardDescription>Ranked by profile relevance</CardDescription>
            </div>
            <Link
              href="/discover"
              className="text-xs font-medium text-[var(--brand-primary)] hover:underline inline-flex items-center gap-1"
            >
              See all <ArrowRight className="h-3 w-3" />
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.top_matches.map((item) => (
              <div
                key={item.id}
                className="rounded-lg border border-[var(--border-subtle)] p-3 space-y-1.5"
              >
                <div className="flex flex-wrap items-center gap-1.5">
                  <ProvenanceBadge
                    isDemoData={item.is_demo_data}
                    sourcePlatform={item.source_platform}
                    verificationStatus={item.verification_status}
                  />
                  <EligibilityBadge status={item.eligibility_status} />
                  <Badge variant="neutral">Relevance {item.relevance_score}/100</Badge>
                </div>
                <Link
                  href={`/opportunities/${item.id}`}
                  className="block text-sm font-semibold text-[var(--ink-primary)] hover:text-[var(--brand-primary)]"
                >
                  {item.title}
                </Link>
                <p className="text-xs text-[var(--ink-muted)]">
                  {item.organiser} · {item.urgency_label}
                </p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Closing Soon</CardTitle>
              <CardDescription>Deadlines within 7 days</CardDescription>
            </div>
            <Link
              href="/discover?deadline_window=closing_soon"
              className="text-xs font-medium text-[var(--brand-primary)] hover:underline inline-flex items-center gap-1"
            >
              Filter <ArrowRight className="h-3 w-3" />
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.closing_soon.length === 0 ? (
              <p className="text-sm text-[var(--ink-muted)]">
                No tracked opportunities closing in the next 7 days.
              </p>
            ) : (
              data.closing_soon.map((item) => (
                <div
                  key={item.id}
                  className="rounded-lg border border-[var(--border-subtle)] p-3 space-y-1"
                >
                  <div className="flex items-center justify-between gap-2">
                    <Link
                      href={`/opportunities/${item.id}`}
                      className="text-sm font-semibold text-[var(--ink-primary)] hover:text-[var(--brand-primary)]"
                    >
                      {item.title}
                    </Link>
                    <Badge variant="warning">{item.urgency_label}</Badge>
                  </div>
                  <p className="text-xs text-[var(--ink-muted)]">
                    Deadline:{" "}
                    {formatDateDisplay(item.application_deadline_at, {
                      isDateOnly: item.is_date_only,
                      timezone: item.timezone,
                    })}
                  </p>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      {/* Real Data Analytics (Recharts) */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Catalogue by Category</CardTitle>
            <CardDescription>
              Computed from active persisted listings
              {data.charts.is_sample_included ? " (includes Sample listings)" : ""}
            </CardDescription>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data.charts.opportunities_by_category}
                margin={{ top: 8, right: 8, left: -12, bottom: 18 }}
              >
                <XAxis
                  dataKey="category"
                  interval={0}
                  angle={-20}
                  textAnchor="end"
                  height={48}
                  tick={{ fontSize: 10 }}
                />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar
                  dataKey="count"
                  fill="#4338ca"
                  radius={[4, 4, 0, 0]}
                  isAnimationActive={false}
                />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Your Application Pipeline</CardTitle>
            <CardDescription>Live breakdown of your tracked applications</CardDescription>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data.charts.application_pipeline}
                margin={{ top: 8, right: 8, left: -12, bottom: 10 }}
              >
                <XAxis dataKey="status" interval={0} tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar
                  dataKey="count"
                  fill="#059669"
                  radius={[4, 4, 0, 0]}
                  isAnimationActive={false}
                />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Upcoming Tasks, Recent Inbox & Notifications */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Upcoming Tasks</CardTitle>
            <Link href="/tasks" className="text-xs text-[var(--brand-primary)] hover:underline">
              Manage
            </Link>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {data.upcoming_tasks.length === 0 ? (
              <p className="text-sm text-[var(--ink-muted)]">No open tasks.</p>
            ) : (
              data.upcoming_tasks.map((t) => (
                <div
                  key={t.id}
                  className="rounded-lg border border-[var(--border-subtle)] p-2.5 text-sm"
                >
                  <p className="font-medium text-[var(--ink-primary)]">{t.title}</p>
                  <p className="text-xs text-[var(--ink-muted)] mt-0.5">
                    {t.priority} · {t.due_at ? formatDateDisplay(t.due_at) : "No due date"}
                  </p>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Recent Captures</CardTitle>
            <Link href="/inbox" className="text-xs text-[var(--brand-primary)] hover:underline">
              Open Inbox
            </Link>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {data.recent_inbox.length === 0 ? (
              <p className="text-sm text-[var(--ink-muted)]">Inbox is empty.</p>
            ) : (
              data.recent_inbox.map((item) => (
                <div
                  key={item.id}
                  className="rounded-lg border border-[var(--border-subtle)] p-2.5 text-sm"
                >
                  <p className="font-medium text-[var(--ink-primary)]">{item.title}</p>
                  <p className="text-xs text-[var(--ink-muted)] mt-0.5 capitalize">
                    {item.source_type.replace("_", " ")} · {item.status}
                  </p>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card id="notifications">
          <CardHeader className="flex flex-row items-center justify-between">
            <div className="flex items-center gap-2">
              <Bell className="h-4 w-4 text-[var(--brand-primary)]" />
              <CardTitle>Notifications</CardTitle>
            </div>
            <Button variant="ghost" size="sm" onClick={handleMarkAllRead}>
              Mark all read
            </Button>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {!data.email_notifications_configured && (
              <div className="flex items-start gap-2 rounded-lg bg-[var(--bg-subtle)] p-2.5 text-xs text-[var(--ink-secondary)]">
                <AlertCircle className="h-3.5 w-3.5 text-[var(--warning)] shrink-0 mt-0.5" />
                <span>
                  Email delivery is not configured (SMTP unset). In-app reminders stay active.
                </span>
              </div>
            )}
            {notifications.length === 0 ? (
              <p className="text-sm text-[var(--ink-muted)]">No notifications yet.</p>
            ) : (
              notifications.slice(0, 6).map((n) => (
                <div
                  key={n.id}
                  className={`rounded-lg border p-2.5 text-xs space-y-1 ${
                    n.is_read
                      ? "border-[var(--border-subtle)] bg-white"
                      : "border-indigo-200 bg-[var(--brand-soft)]/50"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-semibold text-[var(--ink-primary)]">{n.title}</p>
                    {!n.is_read && (
                      <button
                        type="button"
                        onClick={() => handleMarkRead(n.id)}
                        className="text-[var(--brand-primary)] hover:underline shrink-0 cursor-pointer"
                      >
                        Mark read
                      </button>
                    )}
                  </div>
                  <p className="text-[var(--ink-secondary)]">{n.body}</p>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
