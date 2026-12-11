"use client";

import React, { useEffect, useState } from "react";
import {
  BookOpen,
  Plus,
  ExternalLink,
  Copy,
  CheckCircle2,
  AlertTriangle,
  Info,
} from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { LearningRoadmap } from "@/lib/types";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

export default function LearningPage() {
  const { pushToast } = useToast();
  const [roadmaps, setRoadmaps] = useState<LearningRoadmap[]>([]);
  const [loading, setLoading] = useState(true);

  const [newTitle, setNewTitle] = useState("");
  const [newDays, setNewDays] = useState<3 | 7 | 30>(7);
  const [creating, setCreating] = useState(false);

  const [resTitle, setResTitle] = useState<Record<string, string>>({});
  const [resUrl, setResUrl] = useState<Record<string, string>>({});

  const [exportMd, setExportMd] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    apiFetch<LearningRoadmap[]>("/api/v1/learning/roadmaps")
      .then((res) => {
        if (active) setRoadmaps(res);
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
    setCreating(true);
    try {
      const created = await apiFetch<LearningRoadmap>("/api/v1/learning/roadmaps", {
        method: "POST",
        body: JSON.stringify({
          title: newTitle.trim() || undefined,
          template_days: newDays,
        }),
      });
      setRoadmaps((prev) => [created, ...prev]);
      setNewTitle("");
      pushToast({ title: `${newDays}-day prep roadmap created`, tone: "success" });
    } catch (err) {
      pushToast({
        title: "Could not create roadmap",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    } finally {
      setCreating(false);
    }
  };

  const handleToggleMilestone = async (rm: LearningRoadmap, milestoneId: string) => {
    const nextMilestones = rm.milestones.map((m) =>
      m.id === milestoneId ? { ...m, completed: !m.completed } : m
    );
    try {
      const updated = await apiFetch<LearningRoadmap>(`/api/v1/learning/roadmaps/${rm.id}`, {
        method: "PATCH",
        body: JSON.stringify({ milestones: nextMilestones }),
      });
      setRoadmaps((prev) => prev.map((r) => (r.id === rm.id ? updated : r)));
    } catch {
      pushToast({ title: "Could not update milestone", tone: "error" });
    }
  };

  const handleAddResource = async (rmId: string) => {
    const title = (resTitle[rmId] || "").trim();
    if (!title) return;
    try {
      const updated = await apiFetch<LearningRoadmap>(
        `/api/v1/learning/roadmaps/${rmId}/resources`,
        {
          method: "POST",
          body: JSON.stringify({
            title,
            url: (resUrl[rmId] || "").trim() || null,
            resource_type: "docs",
          }),
        }
      );
      setRoadmaps((prev) => prev.map((r) => (r.id === rmId ? updated : r)));
      setResTitle((prev) => ({ ...prev, [rmId]: "" }));
      setResUrl((prev) => ({ ...prev, [rmId]: "" }));
      pushToast({ title: "Resource added", tone: "success" });
    } catch (err) {
      pushToast({
        title: "Could not add resource",
        description: err instanceof ApiError ? err.detail : "Check URL.",
        tone: "error",
      });
    }
  };

  const handleToggleResource = async (rmId: string, resId: string, current: boolean) => {
    try {
      const updated = await apiFetch<LearningRoadmap>(
        `/api/v1/learning/roadmaps/${rmId}/resources/${resId}`,
        {
          method: "PATCH",
          body: JSON.stringify({ is_completed: !current }),
        }
      );
      setRoadmaps((prev) => prev.map((r) => (r.id === rmId ? updated : r)));
    } catch {
      pushToast({ title: "Could not update resource", tone: "error" });
    }
  };

  const handleExportMd = async (rmId: string) => {
    try {
      const res = await apiFetch<{ markdown: string }>(
        `/api/v1/learning/roadmaps/${rmId}/export-markdown`
      );
      setExportMd(res.markdown);
    } catch {
      pushToast({ title: "Export failed", tone: "error" });
    }
  };

  const handleCopyMd = async () => {
    if (!exportMd) return;
    await navigator.clipboard.writeText(exportMd);
    pushToast({ title: "Markdown prompt copied", tone: "success" });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Learning & Preparation Centre</h1>
        <p className="text-sm text-[var(--ink-muted)] mt-1">
          Skill-gap analysis, 3/7/30-day templates, verified official documentation links, and
          portable Markdown context exports.
        </p>
      </div>

      {/* Create Roadmap */}
      <Card>
        <CardContent className="p-4">
          <form onSubmit={handleCreate} className="flex flex-wrap gap-3 items-center">
            <Input
              className="flex-1 min-w-[220px]"
              placeholder="Roadmap title (or use 'Prepare for this' from any opportunity)"
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
            />
            <Select
              aria-label="Template duration"
              value={String(newDays)}
              onChange={(e) => setNewDays(Number(e.target.value) as 3 | 7 | 30)}
              className="w-36"
            >
              <option value="3">3-day sprint</option>
              <option value="7">7-day plan</option>
              <option value="30">30-day track</option>
            </Select>
            <Button type="submit" disabled={creating}>
              <Plus className="h-4 w-4" />
              {creating ? "Creating..." : "New roadmap"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {loading ? (
        <CardListSkeleton count={2} />
      ) : roadmaps.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="No preparation roadmaps yet"
          description="Create a 3/7/30-day plan above or click 'Prepare for this' on any hackathon or internship."
        />
      ) : (
        <div className="space-y-6">
          {roadmaps.map((rm) => (
            <Card key={rm.id}>
              <CardHeader className="flex flex-wrap flex-row items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2 mb-1">
                    <Badge variant="default">{rm.template_days}-day template</Badge>
                    <Badge variant="neutral">{rm.ai_notice}</Badge>
                  </div>
                  <CardTitle>{rm.title}</CardTitle>
                  {rm.goal_summary && <CardDescription>{rm.goal_summary}</CardDescription>}
                </div>
                <Button variant="outline" size="sm" onClick={() => handleExportMd(rm.id)}>
                  <Copy className="h-3.5 w-3.5" /> Export AI Context (.md)
                </Button>
              </CardHeader>
              <CardContent className="space-y-5">
                {/* Skill Gaps vs Unknowns */}
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-lg border border-amber-200 bg-[var(--warning-soft)] p-3 text-xs space-y-1">
                    <p className="font-semibold text-amber-900 flex items-center gap-1.5">
                      <AlertTriangle className="h-3.5 w-3.5" /> Known Skill Gaps
                    </p>
                    {rm.known_skill_gaps.length === 0 ? (
                      <p className="text-amber-900">No missing required skills detected.</p>
                    ) : (
                      <ul className="list-disc pl-4 space-y-0.5 text-amber-950">
                        {rm.known_skill_gaps.map((g, i) => (
                          <li key={i}>{g}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-[var(--bg-subtle)] p-3 text-xs space-y-1">
                    <p className="font-semibold text-[var(--ink-primary)] flex items-center gap-1.5">
                      <Info className="h-3.5 w-3.5 text-[var(--brand-primary)]" /> Unknown / To
                      Verify
                    </p>
                    {rm.unknown_skill_checks.length === 0 ? (
                      <p className="text-[var(--ink-muted)]">All skill expectations clear.</p>
                    ) : (
                      <ul className="list-disc pl-4 space-y-0.5 text-[var(--ink-secondary)]">
                        {rm.unknown_skill_checks.map((u, i) => (
                          <li key={i}>{u}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>

                {/* Milestones */}
                <div className="space-y-2">
                  <h4 className="text-sm font-semibold">Milestones</h4>
                  {rm.milestones.map((m) => (
                    <label
                      key={m.id}
                      className="flex items-start gap-3 rounded-lg border border-[var(--border-subtle)] p-3 text-sm cursor-pointer hover:bg-slate-50"
                    >
                      <input
                        type="checkbox"
                        checked={m.completed}
                        onChange={() => handleToggleMilestone(rm, m.id)}
                        className="mt-1"
                      />
                      <div className="flex-1">
                        <span className="font-semibold text-xs uppercase text-[var(--brand-primary)] mr-2">
                          {m.day_label}
                        </span>
                        <span className={m.completed ? "line-through text-slate-400" : ""}>
                          {m.title}
                        </span>
                        <span className="ml-2 text-xs text-[var(--ink-muted)]">
                          (~{m.estimated_hours}h)
                        </span>
                      </div>
                    </label>
                  ))}
                </div>

                {/* Grounded Resources */}
                <div className="space-y-2">
                  <h4 className="text-sm font-semibold">
                    Grounded Resources (Official docs & user links only)
                  </h4>
                  <div className="space-y-1.5">
                    {rm.resources.map((res) => (
                      <div
                        key={res.id}
                        className="flex items-center justify-between gap-3 rounded-lg border border-[var(--border-subtle)] px-3 py-2 text-sm"
                      >
                        <label className="flex items-center gap-2.5 cursor-pointer min-w-0">
                          <input
                            type="checkbox"
                            checked={res.is_completed}
                            onChange={() =>
                              handleToggleResource(rm.id, res.id, res.is_completed)
                            }
                          />
                          <span
                            className={`truncate ${
                              res.is_completed ? "line-through text-slate-400" : ""
                            }`}
                          >
                            {res.title}
                          </span>
                          {res.is_completed && (
                            <CheckCircle2 className="h-3.5 w-3.5 text-[var(--positive)] shrink-0" />
                          )}
                        </label>
                        {res.url && (
                          <a
                            href={res.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-xs font-medium text-[var(--brand-primary)] hover:underline shrink-0"
                          >
                            Open <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                  <div className="grid gap-2 sm:grid-cols-3 pt-1">
                    <Input
                      placeholder="Resource title"
                      value={resTitle[rm.id] || ""}
                      onChange={(e) =>
                        setResTitle((prev) => ({ ...prev, [rm.id]: e.target.value }))
                      }
                    />
                    <Input
                      type="url"
                      placeholder="https://official-docs..."
                      value={resUrl[rm.id] || ""}
                      onChange={(e) =>
                        setResUrl((prev) => ({ ...prev, [rm.id]: e.target.value }))
                      }
                    />
                    <Button
                      variant="secondary"
                      onClick={() => handleAddResource(rm.id)}
                    >
                      Add resource
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Markdown Export Dialog */}
      <Dialog open={Boolean(exportMd)} onOpenChange={(o) => !o && setExportMd(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Portable Study Context (Markdown)</DialogTitle>
            <DialogDescription>
              Copy this grounded summary into your notes or preferred external AI assistant.
            </DialogDescription>
          </DialogHeader>
          <pre className="max-h-72 overflow-auto rounded-lg bg-slate-900 p-3 text-xs text-slate-100 whitespace-pre-wrap">
            {exportMd}
          </pre>
          <div className="flex justify-end gap-2 mt-3">
            <Button variant="ghost" onClick={() => setExportMd(null)}>
              Close
            </Button>
            <Button onClick={handleCopyMd}>
              <Copy className="h-4 w-4" /> Copy Markdown
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
