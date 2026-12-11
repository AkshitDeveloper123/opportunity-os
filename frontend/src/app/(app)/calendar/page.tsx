"use client";

import React, { useEffect, useMemo, useState } from "react";
import { CalendarDays, Download, Plus, Trash2, Sparkles } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { CalendarEventItem, TaskItem, WeeklyPlanResponse } from "@/lib/types";
import { formatDateDisplay } from "@/lib/utils";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";

export default function CalendarPage() {
  const { pushToast } = useToast();
  const [events, setEvents] = useState<CalendarEventItem[]>([]);
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [plan, setPlan] = useState<WeeklyPlanResponse | null>(null);
  const [view, setView] = useState<"weekly" | "monthly">("weekly");
  const [loading, setLoading] = useState(true);

  const [title, setTitle] = useState("");
  const [eventType, setEventType] = useState<"deadline" | "event" | "prep_block" | "reminder" | "custom">("prep_block");
  const [dateStr, setDateStr] = useState("");
  const [isDateOnly, setIsDateOnly] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiFetch<CalendarEventItem[]>("/api/v1/calendar/events"),
      apiFetch<TaskItem[]>("/api/v1/tasks"),
      apiFetch<WeeklyPlanResponse>("/api/v1/calendar/weekly-plan"),
    ])
      .then(([evRes, taskRes, planRes]) => {
        if (!active) return;
        setEvents(evRes);
        setTasks(taskRes.filter((t) => t.due_at && t.status !== "done"));
        setPlan(planRes);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !dateStr) return;
    try {
      const startAt = isDateOnly
        ? new Date(`${dateStr}T00:00:00Z`).toISOString()
        : new Date(`${dateStr}T10:00:00+05:30`).toISOString();
      const created = await apiFetch<CalendarEventItem>("/api/v1/calendar/events", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim(),
          event_type: eventType,
          start_at: startAt,
          timezone: isDateOnly ? "UTC" : "Asia/Kolkata",
          is_date_only: isDateOnly,
        }),
      });
      setEvents((prev) =>
        [...prev, created].sort((a, b) => a.start_at.localeCompare(b.start_at))
      );
      setTitle("");
      setDateStr("");
      pushToast({ title: "Calendar event added", tone: "success" });
    } catch (err) {
      pushToast({
        title: "Could not add event",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiFetch(`/api/v1/calendar/events/${id}`, { method: "DELETE" });
      setEvents((prev) => prev.filter((e) => e.id !== id));
      pushToast({ title: "Event removed", tone: "info" });
    } catch {
      pushToast({ title: "Delete failed", tone: "error" });
    }
  };

  const monthBuckets = useMemo(() => {
    const combined = [
      ...events.map((e) => ({
        id: e.id,
        title: e.title,
        kind: e.event_type,
        start_at: e.start_at,
        is_date_only: e.is_date_only,
        timezone: e.timezone,
        isEvent: true,
      })),
      ...tasks.map((t) => ({
        id: t.id,
        title: `[Task] ${t.title}`,
        kind: "task_due",
        start_at: t.due_at as string,
        is_date_only: t.is_date_only,
        timezone: "Asia/Kolkata",
        isEvent: false,
      })),
    ].sort((a, b) => a.start_at.localeCompare(b.start_at));
    return combined;
  }, [events, tasks]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Calendar & Deadlines</h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            Date-only deadlines stay date-only without fabricated hours. Export anytime to `.ics`.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="flex rounded-lg border border-[var(--border-subtle)] bg-white p-0.5 text-xs">
            <button
              type="button"
              onClick={() => setView("weekly")}
              className={`rounded-md px-3 py-1.5 font-medium cursor-pointer ${
                view === "weekly" ? "bg-[var(--brand-primary)] text-white" : "text-slate-600"
              }`}
            >
              Weekly
            </button>
            <button
              type="button"
              onClick={() => setView("monthly")}
              className={`rounded-md px-3 py-1.5 font-medium cursor-pointer ${
                view === "monthly" ? "bg-[var(--brand-primary)] text-white" : "text-slate-600"
              }`}
            >
              Monthly
            </button>
          </div>
          <Button variant="outline" asChild>
            <a href="/api/v1/calendar/export.ics" download="opportunityos.ics">
              <Download className="h-4 w-4" /> Export .ics
            </a>
          </Button>
        </div>
      </div>

      {/* Add Event Form */}
      <Card>
        <CardContent className="p-4">
          <form onSubmit={handleCreate} className="grid gap-3 sm:grid-cols-5 items-center">
            <Input
              className="sm:col-span-2"
              placeholder="Event or prep block title"
              aria-label="Calendar event title"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
            <Select
              aria-label="Event type"
              value={eventType}
              onChange={(e) =>
                setEventType(
                  e.target.value as "deadline" | "event" | "prep_block" | "reminder" | "custom"
                )
              }
            >
              <option value="prep_block">Prep block</option>
              <option value="deadline">Deadline</option>
              <option value="event">Event</option>
              <option value="reminder">Reminder</option>
              <option value="custom">Custom</option>
            </Select>
            <Input
              type="date"
              aria-label="Event date"
              required
              value={dateStr}
              onChange={(e) => setDateStr(e.target.value)}
            />
            <div className="flex items-center justify-between gap-2">
              <label className="flex items-center gap-1.5 text-xs cursor-pointer">
                <input
                  type="checkbox"
                  checked={isDateOnly}
                  onChange={(e) => setIsDateOnly(e.target.checked)}
                />
                Date-only
              </label>
              <Button type="submit" size="sm">
                <Plus className="h-4 w-4" /> Add
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {loading ? (
        <CardListSkeleton count={3} />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="lg:col-span-2 space-y-3">
            <h2 className="text-base font-semibold">
              {view === "weekly" ? "Upcoming Schedule (Weekly Focus)" : "Full Monthly Agenda"}
            </h2>
            {monthBuckets.length === 0 ? (
              <EmptyState
                icon={CalendarDays}
                title="No scheduled items yet"
                description="Create a prep block above or add due dates to your tasks."
              />
            ) : (
              (view === "weekly" ? monthBuckets.slice(0, 7) : monthBuckets).map((row) => (
                <Card key={`${row.kind}-${row.id}`}>
                  <CardContent className="p-4 flex items-center justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge variant={row.kind === "deadline" ? "warning" : "default"}>
                          {row.kind.replace("_", " ")}
                        </Badge>
                        <span className="text-xs text-[var(--ink-muted)]">
                          {formatDateDisplay(row.start_at, {
                            isDateOnly: row.is_date_only,
                            timezone: row.timezone,
                          })}
                        </span>
                      </div>
                      <p className="text-sm font-semibold mt-1">{row.title}</p>
                    </div>
                    {row.isEvent && (
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => handleDelete(row.id)}
                        aria-label="Delete calendar event"
                      >
                        <Trash2 className="h-4 w-4 text-slate-500" />
                      </Button>
                    )}
                  </CardContent>
                </Card>
              ))
            )}
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-[var(--ai-accent)]" />
                Suggested Weekly Plan
              </CardTitle>
              <CardDescription>{plan?.note}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {!plan || plan.suggestions.length === 0 ? (
                <p className="text-sm text-[var(--ink-muted)]">
                  Add pending tasks to see weekly time-block recommendations.
                </p>
              ) : (
                plan.suggestions.map((s, idx) => (
                  <div
                    key={idx}
                    className="rounded-lg border border-[var(--border-subtle)] p-2.5 text-xs space-y-1"
                  >
                    <div className="flex justify-between font-semibold">
                      <span>{s.day_label}</span>
                      <span>~{s.estimated_minutes}m</span>
                    </div>
                    <p className="text-sm font-medium text-[var(--ink-primary)]">{s.title}</p>
                    <p className="text-[var(--ink-muted)]">{s.reason}</p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
