"use client";

import React, { useEffect, useState } from "react";
import {
  Inbox,
  Plus,
  Trash2,
  Archive,
  CheckCheck,
  ArrowRightCircle,
  AlertCircle,
} from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { InboxItem } from "@/lib/types";
import { formatDateDisplay } from "@/lib/utils";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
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

export default function InboxPage() {
  const { pushToast } = useToast();
  const [items, setItems] = useState<InboxItem[]>([]);
  const [loading, setLoading] = useState(true);

  const [title, setTitle] = useState("");
  const [sourceType, setSourceType] = useState<
    "manual_paste" | "url_capture" | "community_forward" | "email_excerpt" | "whatsapp_paste"
  >("manual_paste");
  const [sourceLabel, setSourceLabel] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [rawContent, setRawContent] = useState("");
  const [creating, setCreating] = useState(false);

  const [reviewItem, setReviewItem] = useState<InboxItem | null>(null);
  const [convertType, setConvertType] = useState<"task" | "opportunity_submission">("task");
  const [convTitle, setConvTitle] = useState("");
  const [convDue, setConvDue] = useState("");
  const [convOrganiser, setConvOrganiser] = useState("");
  const [converting, setConverting] = useState(false);

  useEffect(() => {
    let active = true;
    apiFetch<InboxItem[]>("/api/v1/inbox/items")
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
  }, []);

  const handleCapture = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      const created = await apiFetch<InboxItem>("/api/v1/inbox/items", {
        method: "POST",
        body: JSON.stringify({
          title,
          source_type: sourceType,
          source_label: sourceLabel || null,
          source_url: sourceUrl || null,
          raw_content: rawContent,
        }),
      });
      setItems((prev) => [created, ...prev]);
      setTitle("");
      setSourceLabel("");
      setSourceUrl("");
      setRawContent("");
      pushToast({ title: "Captured to Inbox", tone: "success" });
    } catch (err) {
      pushToast({
        title: "Capture failed",
        description: err instanceof ApiError ? err.detail : "Check inputs.",
        tone: "error",
      });
    } finally {
      setCreating(false);
    }
  };

  const handleStatus = async (id: string, status: string) => {
    try {
      const updated = await apiFetch<InboxItem>(`/api/v1/inbox/items/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      setItems((prev) => prev.map((i) => (i.id === id ? updated : i)));
    } catch {
      pushToast({ title: "Status update failed", tone: "error" });
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiFetch(`/api/v1/inbox/items/${id}`, { method: "DELETE" });
      setItems((prev) => prev.filter((i) => i.id !== id));
      pushToast({ title: "Capture deleted", tone: "info" });
    } catch {
      pushToast({ title: "Delete failed", tone: "error" });
    }
  };

  const openReviewModal = (item: InboxItem) => {
    setReviewItem(item);
    setConvTitle(item.title);
    setConvDue("");
    setConvOrganiser(item.source_label || "");
    setConvertType("task");
  };

  const handleConvert = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reviewItem) return;
    setConverting(true);
    try {
      await apiFetch(`/api/v1/inbox/items/${reviewItem.id}/convert`, {
        method: "POST",
        body: JSON.stringify({
          target_type: convertType,
          title: convTitle,
          due_at: convDue ? new Date(`${convDue}T00:00:00Z`).toISOString() : null,
          organiser: convOrganiser || null,
          official_source_url: reviewItem.source_url || null,
        }),
      });
      setItems((prev) =>
        prev.map((i) =>
          i.id === reviewItem.id
            ? { ...i, status: "converted", converted_type: convertType }
            : i
        )
      );
      pushToast({
        title:
          convertType === "task"
            ? "Converted to Task"
            : "Submitted as Opportunity for review",
        tone: "success",
      });
      setReviewItem(null);
    } catch (err) {
      pushToast({
        title: "Conversion failed",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    } finally {
      setConverting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Unified Capture Inbox</h1>
        <p className="text-sm text-[var(--ink-muted)] mt-1">
          Paste college circulars, email excerpts, WhatsApp announcements, or opportunity URLs,
          then review before converting into tasks or listings.
        </p>
      </div>

      {/* Honest Integration Boundary Cards */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardContent className="p-4 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold">Gmail & Outlook</span>
              <Badge variant="warning">Not connected</Badge>
            </div>
            <p className="text-xs text-[var(--ink-muted)]">
              OAuth credentials are required in server environment settings before mailbox sync can
              be authorized. OpportunityOS never requests email passwords.
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold">WhatsApp Capture</span>
              <Badge variant="neutral">Paste / Share Only</Badge>
            </div>
            <p className="text-xs text-[var(--ink-muted)]">
              OpportunityOS does not access personal WhatsApp groups. Copy and paste messages
              below to extract deadlines safely with your consent.
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold">Manual Capture</span>
              <Badge variant="positive">Active</Badge>
            </div>
            <p className="text-xs text-[var(--ink-muted)]">
              Extracts URLs, categories, and date hints deterministically (or via configured AI)
              with an explicit review step.
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Capture Form */}
      <Card>
        <CardHeader>
          <CardTitle>Capture announcement or link</CardTitle>
          <CardDescription>
            Original text and provenance remain preserved on your account.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleCapture} className="space-y-3">
            <div className="grid gap-3 sm:grid-cols-3">
              <Input
                placeholder="Title (e.g. Robotics Society Workshop)"
                aria-label="Capture title"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
              <Select
                aria-label="Capture source type"
                value={sourceType}
                onChange={(e) =>
                  setSourceType(
                    e.target.value as
                      | "manual_paste"
                      | "url_capture"
                      | "community_forward"
                      | "email_excerpt"
                      | "whatsapp_paste"
                  )
                }
              >
                <option value="manual_paste">Manual paste</option>
                <option value="whatsapp_paste">WhatsApp paste</option>
                <option value="email_excerpt">Email excerpt</option>
                <option value="community_forward">Community message</option>
                <option value="url_capture">Opportunity URL</option>
              </Select>
              <Input
                placeholder="Source label (e.g. CSE Dept Group)"
                aria-label="Source label"
                value={sourceLabel}
                onChange={(e) => setSourceLabel(e.target.value)}
              />
            </div>
            <Input
              type="url"
              placeholder="Optional public HTTPS URL (https://...)"
              aria-label="Capture URL"
              value={sourceUrl}
              onChange={(e) => setSourceUrl(e.target.value)}
            />
            <Textarea
              required
              minLength={5}
              placeholder="Paste the announcement, dates, eligibility notes, or link..."
              aria-label="Capture content"
              value={rawContent}
              onChange={(e) => setRawContent(e.target.value)}
            />
            <div className="flex justify-end">
              <Button type="submit" disabled={creating}>
                <Plus className="h-4 w-4" />
                {creating ? "Capturing..." : "Capture to Inbox"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Captured Items */}
      {loading ? (
        <CardListSkeleton count={2} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Inbox}
          title="Inbox is clear"
          description="Paste a message or announcement above to extract details and convert to a task or opportunity."
        />
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <Card key={item.id}>
              <CardContent className="p-4 space-y-2.5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge
                        variant={
                          item.status === "unread"
                            ? "default"
                            : item.status === "converted"
                            ? "positive"
                            : "neutral"
                        }
                      >
                        {item.status}
                      </Badge>
                      <Badge variant="neutral">{item.source_type.replace("_", " ")}</Badge>
                      {item.source_label && (
                        <span className="text-xs text-[var(--ink-muted)]">
                          from {item.source_label}
                        </span>
                      )}
                      <span className="text-xs text-[var(--ink-muted)]">
                        {formatDateDisplay(item.captured_at)}
                      </span>
                    </div>
                    <h3 className="text-base font-semibold mt-1">{item.title}</h3>
                  </div>

                  <div className="flex items-center gap-1.5">
                    {item.status !== "converted" && (
                      <Button size="sm" onClick={() => openReviewModal(item)}>
                        <ArrowRightCircle className="h-3.5 w-3.5" />
                        Review & convert
                      </Button>
                    )}
                    {item.status === "unread" && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleStatus(item.id, "read")}
                      >
                        <CheckCheck className="h-3.5 w-3.5" /> Mark read
                      </Button>
                    )}
                    {item.status !== "archived" && (
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => handleStatus(item.id, "archived")}
                        aria-label="Archive capture"
                      >
                        <Archive className="h-4 w-4" />
                      </Button>
                    )}
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => handleDelete(item.id)}
                      aria-label="Delete capture"
                    >
                      <Trash2 className="h-4 w-4 text-slate-500" />
                    </Button>
                  </div>
                </div>

                <p className="text-sm text-[var(--ink-secondary)] whitespace-pre-line">
                  {item.raw_content}
                </p>

                {item.extracted_payload && (
                  <div className="rounded-lg bg-[var(--bg-subtle)] p-2.5 text-xs text-[var(--ink-secondary)] flex flex-wrap gap-3">
                    <span>
                      Detected category:{" "}
                      <strong className="capitalize">
                        {String(item.extracted_payload.category || "other")}
                      </strong>
                    </span>
                    <span>
                      Mode:{" "}
                      <strong>{String(item.extracted_payload.mode || "online")}</strong>
                    </span>
                    {Boolean(item.extracted_payload.deadline_hint) && (
                      <span>
                        Date hint:{" "}
                        <strong>{String(item.extracted_payload.deadline_hint)}</strong>
                      </span>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Review & Convert Modal */}
      <Dialog open={Boolean(reviewItem)} onOpenChange={(o) => !o && setReviewItem(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Review & confirm conversion</DialogTitle>
            <DialogDescription>
              Verify extracted details before creating a personal task or submitting a listing.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleConvert} className="space-y-3">
            <div className="space-y-1">
              <label htmlFor="conv-type" className="text-xs font-medium">
                Convert into
              </label>
              <Select
                id="conv-type"
                value={convertType}
                onChange={(e) =>
                  setConvertType(e.target.value as "task" | "opportunity_submission")
                }
              >
                <option value="task">Personal Task</option>
                <option value="opportunity_submission">
                  Opportunity Listing (Admin Review)
                </option>
              </Select>
            </div>
            <div className="space-y-1">
              <label htmlFor="conv-title" className="text-xs font-medium">
                Title
              </label>
              <Input
                id="conv-title"
                required
                value={convTitle}
                onChange={(e) => setConvTitle(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <label htmlFor="conv-due" className="text-xs font-medium">
                Due / Deadline Date (optional)
              </label>
              <Input
                id="conv-due"
                type="date"
                value={convDue}
                onChange={(e) => setConvDue(e.target.value)}
              />
            </div>
            {convertType === "opportunity_submission" && (
              <div className="space-y-1">
                <label htmlFor="conv-org" className="text-xs font-medium">
                  Organiser
                </label>
                <Input
                  id="conv-org"
                  value={convOrganiser}
                  onChange={(e) => setConvOrganiser(e.target.value)}
                  placeholder="Organiser name"
                />
              </div>
            )}
            <div className="flex items-start gap-2 rounded-lg bg-[var(--bg-subtle)] p-2.5 text-xs text-[var(--ink-secondary)]">
              <AlertCircle className="h-4 w-4 shrink-0 text-[var(--brand-primary)] mt-0.5" />
              <span>
                Nothing is created automatically until you confirm below.
              </span>
            </div>
            <div className="flex justify-end gap-2">
              <Button
                type="button"
                variant="ghost"
                onClick={() => setReviewItem(null)}
              >
                Cancel
              </Button>
              <Button type="submit" disabled={converting}>
                {converting ? "Converting..." : "Confirm & create"}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
