"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { FolderKanban, Plus, Trash2, ExternalLink } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { ApplicationItem } from "@/lib/types";
import { APPLICATION_STATUS_LABELS, formatDateDisplay } from "@/lib/utils";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

export default function ApplicationsPage() {
  const { pushToast } = useToast();
  const [items, setItems] = useState<ApplicationItem[]>([]);
  const [statusFilter, setStatusFilter] = useState("all");
  const [loading, setLoading] = useState(true);

  const [open, setOpen] = useState(false);
  const [titleOverride, setTitleOverride] = useState("");
  const [notes, setNotes] = useState("");
  const [nextAction, setNextAction] = useState("");
  const [link, setLink] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    const url =
      statusFilter === "all"
        ? "/api/v1/applications"
        : `/api/v1/applications?status=${statusFilter}`;
    apiFetch<ApplicationItem[]>(url)
      .then((res) => {
        if (active) setItems(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [statusFilter]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const created = await apiFetch<ApplicationItem>("/api/v1/applications", {
        method: "POST",
        body: JSON.stringify({
          title_override: titleOverride,
          status: "interested",
          notes: notes || null,
          next_action: nextAction || null,
          external_link: link || null,
        }),
      });
      setItems((prev) => [created, ...prev]);
      setOpen(false);
      setTitleOverride("");
      setNotes("");
      setNextAction("");
      setLink("");
      pushToast({ title: "Application tracked", tone: "success" });
    } catch (err) {
      pushToast({
        title: "Could not add application",
        description: err instanceof ApiError ? err.detail : "Check inputs.",
        tone: "error",
      });
    } finally {
      setSaving(false);
    }
  };

  const handleStatusChange = async (id: string, status: string) => {
    try {
      const updated = await apiFetch<ApplicationItem>(`/api/v1/applications/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      setItems((prev) => prev.map((a) => (a.id === id ? updated : a)));
      pushToast({
        title: `Status updated to ${APPLICATION_STATUS_LABELS[status] || status}`,
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Update failed",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  const handleNotesSave = async (id: string, nextNotes: string, nextAct: string) => {
    try {
      const updated = await apiFetch<ApplicationItem>(`/api/v1/applications/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ notes: nextNotes, next_action: nextAct }),
      });
      setItems((prev) => prev.map((a) => (a.id === id ? updated : a)));
      pushToast({ title: "Application notes saved", tone: "success" });
    } catch {
      pushToast({ title: "Could not save notes", tone: "error" });
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiFetch(`/api/v1/applications/${id}`, { method: "DELETE" });
      setItems((prev) => prev.filter((a) => a.id !== id));
      pushToast({ title: "Application removed", tone: "info" });
    } catch {
      pushToast({ title: "Delete failed", tone: "error" });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Applications Tracker</h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            Track stages manually from discovery to completion. OpportunityOS never submits
            applications automatically.
          </p>
        </div>

        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button>
              <Plus className="h-4 w-4" /> Add application
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Track a custom application</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleCreate} className="space-y-3">
              <div className="space-y-1">
                <label htmlFor="app-title" className="text-xs font-medium">
                  Opportunity / Role Title
                </label>
                <Input
                  id="app-title"
                  required
                  value={titleOverride}
                  onChange={(e) => setTitleOverride(e.target.value)}
                  placeholder="Summer Systems Internship"
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="app-next" className="text-xs font-medium">
                  Next action
                </label>
                <Input
                  id="app-next"
                  value={nextAction}
                  onChange={(e) => setNextAction(e.target.value)}
                  placeholder="Update resume & project links"
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="app-link" className="text-xs font-medium">
                  Application portal URL (optional)
                </label>
                <Input
                  id="app-link"
                  type="url"
                  value={link}
                  onChange={(e) => setLink(e.target.value)}
                  placeholder="https://example.org/apply"
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="app-notes" className="text-xs font-medium">
                  Notes
                </label>
                <Textarea
                  id="app-notes"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                />
              </div>
              <div className="flex justify-end gap-2">
                <Button type="button" variant="ghost" onClick={() => setOpen(false)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={saving}>
                  {saving ? "Saving..." : "Create"}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setStatusFilter("all")}
          className={`rounded-full border px-3 py-1 text-xs font-medium cursor-pointer ${
            statusFilter === "all"
              ? "border-[var(--brand-primary)] bg-[var(--brand-primary)] text-white"
              : "border-[var(--border-subtle)] bg-white text-[var(--ink-secondary)]"
          }`}
        >
          All stages
        </button>
        {Object.entries(APPLICATION_STATUS_LABELS).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setStatusFilter(key)}
            className={`rounded-full border px-3 py-1 text-xs font-medium cursor-pointer ${
              statusFilter === key
                ? "border-[var(--brand-primary)] bg-[var(--brand-primary)] text-white"
                : "border-[var(--border-subtle)] bg-white text-[var(--ink-secondary)]"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <CardListSkeleton count={3} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={FolderKanban}
          title="No applications in this stage"
          description="Track an opportunity from Discover or add a custom application above."
          action={
            <Button variant="outline" asChild>
              <Link href="/discover">Explore Opportunity Radar</Link>
            </Button>
          }
        />
      ) : (
        <div className="space-y-4">
          {items.map((item) => (
            <ApplicationRow
              key={item.id}
              item={item}
              onStatusChange={handleStatusChange}
              onSaveNotes={handleNotesSave}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function ApplicationRow({
  item,
  onStatusChange,
  onSaveNotes,
  onDelete,
}: {
  item: ApplicationItem;
  onStatusChange: (id: string, status: string) => void;
  onSaveNotes: (id: string, notes: string, nextAction: string) => void;
  onDelete: (id: string) => void;
}) {
  const [notes, setNotes] = useState(item.notes || "");
  const [nextAction, setNextAction] = useState(item.next_action || "");

  return (
    <Card>
      <CardContent className="p-5 space-y-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              {item.opportunity_is_demo && <Badge variant="sample">Sample listing</Badge>}
              <Badge variant="neutral">{item.linked_task_count} linked tasks</Badge>
              {item.opportunity_deadline && (
                <Badge variant="warning">
                  Deadline: {formatDateDisplay(item.opportunity_deadline)}
                </Badge>
              )}
            </div>
            {item.opportunity_id ? (
              <Link
                href={`/opportunities/${item.opportunity_id}`}
                className="text-base font-semibold text-[var(--ink-primary)] hover:text-[var(--brand-primary)] hover:underline"
              >
                {item.opportunity_title || "Tracked Opportunity"}
              </Link>
            ) : (
              <h3 className="text-base font-semibold text-[var(--ink-primary)]">
                {item.opportunity_title || item.title_override}
              </h3>
            )}
          </div>

          <div className="flex items-center gap-2">
            <Select
              aria-label="Application status"
              value={item.status}
              onChange={(e) => onStatusChange(item.id, e.target.value)}
              className="w-48"
            >
              {Object.entries(APPLICATION_STATUS_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </Select>
            {item.external_link && (
              <Button variant="outline" size="icon" asChild>
                <a
                  href={item.external_link}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label="Open external application portal"
                >
                  <ExternalLink className="h-4 w-4" />
                </a>
              </Button>
            )}
            <Button
              variant="ghost"
              size="icon"
              onClick={() => onDelete(item.id)}
              aria-label="Delete application"
            >
              <Trash2 className="h-4 w-4 text-slate-500" />
            </Button>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            aria-label="Next action"
            value={nextAction}
            onChange={(e) => setNextAction(e.target.value)}
            placeholder="Next action..."
          />
          <Input
            aria-label="Notes"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Notes, links, mentor feedback..."
          />
        </div>
        <div className="flex justify-end">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => onSaveNotes(item.id, notes, nextAction)}
          >
            Save notes
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
