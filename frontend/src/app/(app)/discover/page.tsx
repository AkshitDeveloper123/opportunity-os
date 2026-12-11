"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  Compass,
  Filter,
  LayoutGrid,
  List,
  Plus,
  Search,
  RotateCcw,
} from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { OpportunityListItem, OpportunityListResponse } from "@/lib/types";
import { CATEGORY_LABELS } from "@/lib/utils";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { OpportunityCard } from "@/components/opportunities/opportunity-card";

export default function DiscoverPage() {
  return (
    <Suspense fallback={<CardListSkeleton count={4} />}>
      <DiscoverPageContent />
    </Suspense>
  );
}

function DiscoverPageContent() {
  const searchParams = useSearchParams();
  const { pushToast } = useToast();

  const [q, setQ] = useState(() => searchParams.get("q") || "");
  const [category, setCategory] = useState("all");
  const [mode, setMode] = useState("all");
  const [eligibilityStatus, setEligibilityStatus] = useState("all");
  const [deadlineWindow, setDeadlineWindow] = useState("all");
  const [topic, setTopic] = useState("");
  const [country, setCountry] = useState("");
  const [stateFilter, setStateFilter] = useState("");
  const [city, setCity] = useState("");
  const [sourcePlatform, setSourcePlatform] = useState("all");
  const [freeOnly, setFreeOnly] = useState(false);
  const [hasStipend, setHasStipend] = useState(false);
  const [beginnerOnly, setBeginnerOnly] = useState(false);
  const [includeExpired, setIncludeExpired] = useState(false);
  const [sort, setSort] = useState("relevance");
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");
  const [showFilters, setShowFilters] = useState(false);

  const [items, setItems] = useState<OpportunityListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Submit listing modal state
  const [submitOpen, setSubmitOpen] = useState(false);
  const [subTitle, setSubTitle] = useState("");
  const [subOrganiser, setSubOrganiser] = useState("");
  const [subCategory, setSubCategory] = useState("hackathon");
  const [subMode, setSubMode] = useState<"online" | "in_person" | "hybrid">("online");
  const [subUrl, setSubUrl] = useState("");
  const [subSummary, setSubSummary] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const buildQuery = useCallback(
    (targetPage: number) => {
      const params = new URLSearchParams();
      params.set("page", String(targetPage));
      params.set("page_size", "8");
      params.set("sort", sort);
      if (q.trim()) params.set("q", q.trim());
      if (category !== "all") params.set("category", category);
      if (mode !== "all") params.set("mode", mode);
      if (eligibilityStatus !== "all") params.set("eligibility_status", eligibilityStatus);
      if (deadlineWindow !== "all") params.set("deadline_window", deadlineWindow);
      if (topic.trim()) params.set("topic", topic.trim());
      if (country.trim()) params.set("country", country.trim());
      if (stateFilter.trim()) params.set("state", stateFilter.trim());
      if (city.trim()) params.set("city", city.trim());
      if (sourcePlatform !== "all") params.set("source_platform", sourcePlatform);
      if (freeOnly) params.set("free_only", "true");
      if (hasStipend) params.set("has_stipend", "true");
      if (beginnerOnly) params.set("beginner_friendly", "true");
      if (includeExpired) params.set("include_expired", "true");
      return params.toString();
    },
    [
      sort,
      q,
      category,
      mode,
      eligibilityStatus,
      deadlineWindow,
      topic,
      country,
      stateFilter,
      city,
      sourcePlatform,
      freeOnly,
      hasStipend,
      beginnerOnly,
      includeExpired,
    ]
  );

  const loadOpportunities = useCallback(
    async (targetPage = 1, append = false) => {
      if (append) setLoadingMore(true);
      else setLoading(true);
      setError(null);
      try {
        const res = await apiFetch<OpportunityListResponse>(
          `/api/v1/opportunities?${buildQuery(targetPage)}`
        );
        setItems((prev) => (append ? [...prev, ...res.items] : res.items));
        setTotal(res.total);
        setPage(res.page);
        setHasMore(res.has_more);
      } catch (err) {
        setError(err instanceof ApiError ? err.detail : "Failed to load opportunities.");
      } finally {
        setLoading(false);
        setLoadingMore(false);
      }
    },
    [buildQuery]
  );

  useEffect(() => {
    let active = true;
    const query = buildQuery(1);
    apiFetch<OpportunityListResponse>(`/api/v1/opportunities?${query}`)
      .then((res) => {
        if (!active) return;
        setItems(res.items);
        setTotal(res.total);
        setPage(res.page);
        setHasMore(res.has_more);
        setError(null);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof ApiError ? err.detail : "Failed to load opportunities.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [buildQuery]);

  const handleToggleSave = async (id: string, currentlySaved: boolean) => {
    try {
      await apiFetch(`/api/v1/opportunities/${id}/save`, {
        method: currentlySaved ? "DELETE" : "POST",
      });
      setItems((prev) =>
        prev.map((item) =>
          item.id === id ? { ...item, is_saved: !currentlySaved } : item
        )
      );
      pushToast({
        title: currentlySaved ? "Removed from Saved" : "Opportunity saved",
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Save failed",
        description: err instanceof ApiError ? err.detail : "Please try again.",
        tone: "error",
      });
    }
  };

  const handleDismiss = async (id: string) => {
    try {
      await apiFetch(`/api/v1/opportunities/${id}/dismiss`, { method: "POST" });
      setItems((prev) => prev.filter((item) => item.id !== id));
      setTotal((t) => Math.max(0, t - 1));
      pushToast({ title: "Hidden from feed", tone: "info" });
    } catch (err) {
      pushToast({
        title: "Could not hide listing",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  const handleResetFilters = () => {
    setQ("");
    setCategory("all");
    setMode("all");
    setEligibilityStatus("all");
    setDeadlineWindow("all");
    setTopic("");
    setCountry("");
    setStateFilter("");
    setCity("");
    setSourcePlatform("all");
    setFreeOnly(false);
    setHasStipend(false);
    setBeginnerOnly(false);
    setIncludeExpired(false);
    setSort("relevance");
  };

  const handleSubmitListing = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiFetch("/api/v1/opportunities/submit", {
        method: "POST",
        body: JSON.stringify({
          title: subTitle,
          organiser: subOrganiser,
          category: subCategory,
          mode: subMode,
          official_source_url: subUrl,
          summary: subSummary,
        }),
      });
      pushToast({
        title: "Submitted for review",
        description: "Your opportunity link was queued for admin verification.",
        tone: "success",
      });
      setSubmitOpen(false);
      setSubTitle("");
      setSubOrganiser("");
      setSubUrl("");
      setSubSummary("");
    } catch (err) {
      pushToast({
        title: "Submission failed",
        description: err instanceof ApiError ? err.detail : "Check URL and required fields.",
        tone: "error",
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[var(--ink-primary)]">
            Opportunity Radar
          </h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            Hackathon-strong discovery with honest provenance, separate relevance ranking, and
            deterministic eligibility verification.
          </p>
        </div>

        <Dialog open={submitOpen} onOpenChange={setSubmitOpen}>
          <DialogTrigger asChild>
            <Button variant="outline">
              <Plus className="h-4 w-4" />
              Submit listing URL
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Submit an opportunity for review</DialogTitle>
              <DialogDescription>
                Share an official public hackathon, internship, or scholarship URL. Links are
                validated against unsafe local addresses and reviewed before publishing.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleSubmitListing} className="space-y-3">
              <div className="space-y-1">
                <label htmlFor="sub-title" className="text-xs font-medium">
                  Title
                </label>
                <Input
                  id="sub-title"
                  required
                  minLength={4}
                  value={subTitle}
                  onChange={(e) => setSubTitle(e.target.value)}
                  placeholder="National Robotics Hackathon 2027"
                />
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <label htmlFor="sub-org" className="text-xs font-medium">
                    Organiser
                  </label>
                  <Input
                    id="sub-org"
                    required
                    value={subOrganiser}
                    onChange={(e) => setSubOrganiser(e.target.value)}
                    placeholder="IEEE Student Branch"
                  />
                </div>
                <div className="space-y-1">
                  <label htmlFor="sub-cat" className="text-xs font-medium">
                    Category
                  </label>
                  <Select
                    id="sub-cat"
                    value={subCategory}
                    onChange={(e) => setSubCategory(e.target.value)}
                  >
                    {Object.entries(CATEGORY_LABELS).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </Select>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <label htmlFor="sub-mode" className="text-xs font-medium">
                    Mode
                  </label>
                  <Select
                    id="sub-mode"
                    value={subMode}
                    onChange={(e) =>
                      setSubMode(e.target.value as "online" | "in_person" | "hybrid")
                    }
                  >
                    <option value="online">Online</option>
                    <option value="in_person">In-person</option>
                    <option value="hybrid">Hybrid</option>
                  </Select>
                </div>
                <div className="space-y-1">
                  <label htmlFor="sub-url" className="text-xs font-medium">
                    Official HTTPS URL
                  </label>
                  <Input
                    id="sub-url"
                    type="url"
                    required
                    value={subUrl}
                    onChange={(e) => setSubUrl(e.target.value)}
                    placeholder="https://example.org/hackathon"
                  />
                </div>
              </div>
              <div className="space-y-1">
                <label htmlFor="sub-summary" className="text-xs font-medium">
                  Summary
                </label>
                <Textarea
                  id="sub-summary"
                  required
                  minLength={10}
                  value={subSummary}
                  onChange={(e) => setSubSummary(e.target.value)}
                  placeholder="Brief description of scope, dates, and who can apply."
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => setSubmitOpen(false)}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={submitting}>
                  {submitting ? "Submitting..." : "Submit for review"}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Category Quick Tabs */}
      <div className="flex flex-wrap items-center gap-2">
        {[
          { key: "all", label: "All Categories" },
          { key: "hackathon", label: "Hackathons" },
          { key: "internship", label: "Internships" },
          { key: "competition", label: "Competitions" },
          { key: "open_source", label: "Open Source" },
          { key: "research", label: "Research" },
          { key: "fellowship", label: "Fellowships" },
          { key: "workshop", label: "Workshops" },
          { key: "conference", label: "Conferences" },
          { key: "scholarship", label: "Scholarships" },
        ].map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setCategory(tab.key)}
            className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors cursor-pointer ${
              category === tab.key
                ? "border-[var(--brand-primary)] bg-[var(--brand-primary)] text-white"
                : "border-[var(--border-subtle)] bg-white text-[var(--ink-secondary)] hover:bg-slate-50"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Primary Search + Core Filters Bar */}
      <Card>
        <CardContent className="p-4 space-y-4">
          <div className="flex flex-wrap gap-3 items-center">
            <div className="relative flex-1 min-w-[220px]">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <Input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search title, organiser, topic, description..."
                aria-label="Search opportunities"
                className="pl-9"
              />
            </div>

            <Select
              aria-label="Filter by mode"
              value={mode}
              onChange={(e) => setMode(e.target.value)}
              className="w-full sm:w-36"
            >
              <option value="all">All modes</option>
              <option value="online">Online</option>
              <option value="in_person">In-person</option>
              <option value="hybrid">Hybrid</option>
            </Select>

            <Select
              aria-label="Filter by eligibility"
              value={eligibilityStatus}
              onChange={(e) => setEligibilityStatus(e.target.value)}
              className="w-full sm:w-44"
            >
              <option value="all">All eligibility</option>
              <option value="eligible">Eligible</option>
              <option value="likely_eligible">Likely eligible</option>
              <option value="uncertain">Uncertain</option>
              <option value="not_eligible">Not eligible</option>
            </Select>

            <Select
              aria-label="Sort opportunities"
              value={sort}
              onChange={(e) => setSort(e.target.value)}
              className="w-full sm:w-44"
            >
              <option value="relevance">Sort: Relevance</option>
              <option value="nearest_deadline">Sort: Nearest deadline</option>
              <option value="recently_added">Sort: Recently added</option>
              <option value="event_date">Sort: Event date</option>
              <option value="source_freshness">Sort: Source freshness</option>
            </Select>

            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowFilters((s) => !s)}
            >
              <Filter className="h-4 w-4" />
              More filters
            </Button>

            <div className="flex rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-0.5">
              <button
                type="button"
                onClick={() => setViewMode("grid")}
                aria-label="Grid view"
                className={`rounded-md p-1.5 ${
                  viewMode === "grid" ? "bg-white shadow-xs" : "text-slate-500"
                }`}
              >
                <LayoutGrid className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => setViewMode("list")}
                aria-label="List view"
                className={`rounded-md p-1.5 ${
                  viewMode === "list" ? "bg-white shadow-xs" : "text-slate-500"
                }`}
              >
                <List className="h-4 w-4" />
              </button>
            </div>
          </div>

          {showFilters && (
            <div className="grid gap-3 pt-3 border-t border-[var(--border-subtle)] sm:grid-cols-2 lg:grid-cols-4">
              <Input
                placeholder="Topic or skill (e.g. Python, ai)"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                aria-label="Filter by topic or skill"
              />
              <Input
                placeholder="Country (e.g. India)"
                value={country}
                onChange={(e) => setCountry(e.target.value)}
                aria-label="Filter by country"
              />
              <Input
                placeholder="State (e.g. Karnataka)"
                value={stateFilter}
                onChange={(e) => setStateFilter(e.target.value)}
                aria-label="Filter by state"
              />
              <Input
                placeholder="City (e.g. Bengaluru)"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                aria-label="Filter by city"
              />
              <Select
                aria-label="Deadline window"
                value={deadlineWindow}
                onChange={(e) => setDeadlineWindow(e.target.value)}
              >
                <option value="all">Any deadline</option>
                <option value="closing_soon">Closing within 7 days</option>
                <option value="this_month">Due within 30 days</option>
              </Select>
              <Select
                aria-label="Filter by source"
                value={sourcePlatform}
                onChange={(e) => setSourcePlatform(e.target.value)}
              >
                <option value="all">All sources</option>
                <option value="Sample Seed">Sample Seed</option>
                <option value="Hackalendar">Hackalendar</option>
                <option value="Brabble">Brabble</option>
                <option value="Manual Submission">Manual Submission</option>
              </Select>
              <div className="flex flex-wrap items-center gap-4 sm:col-span-2 text-xs">
                <label className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={freeOnly}
                    onChange={(e) => setFreeOnly(e.target.checked)}
                  />
                  Free entry only
                </label>
                <label className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={hasStipend}
                    onChange={(e) => setHasStipend(e.target.checked)}
                  />
                  Has stipend
                </label>
                <label className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={beginnerOnly}
                    onChange={(e) => setBeginnerOnly(e.target.checked)}
                  />
                  Beginner-friendly
                </label>
                <label className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={includeExpired}
                    onChange={(e) => setIncludeExpired(e.target.checked)}
                  />
                  Include expired
                </label>
              </div>
            </div>
          )}

          <div className="flex items-center justify-between text-xs text-[var(--ink-muted)]">
            <span>
              Showing {items.length} of {total} matching opportunities
            </span>
            <button
              type="button"
              onClick={handleResetFilters}
              className="inline-flex items-center gap-1 font-medium text-[var(--brand-primary)] hover:underline cursor-pointer"
            >
              <RotateCcw className="h-3 w-3" />
              Reset filters
            </button>
          </div>
        </CardContent>
      </Card>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-200 bg-[var(--danger-soft)] p-4 text-sm text-[var(--danger)]"
        >
          {error}
        </div>
      )}

      {loading ? (
        <CardListSkeleton count={4} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Compass}
          title="No opportunities match these filters"
          description="Try clearing narrow city/eligibility filters or include expired listings to view closed sample entries."
          action={
            <Button variant="outline" onClick={handleResetFilters}>
              Reset all filters
            </Button>
          }
        />
      ) : (
        <>
          <div
            className={
              viewMode === "grid" ? "grid gap-4 lg:grid-cols-2" : "space-y-4"
            }
          >
            {items.map((item) => (
              <OpportunityCard
                key={item.id}
                item={item}
                viewMode={viewMode}
                onToggleSave={handleToggleSave}
                onDismiss={handleDismiss}
              />
            ))}
          </div>

          {hasMore && (
            <div className="flex justify-center pt-2">
              <Button
                variant="outline"
                disabled={loadingMore}
                onClick={() => loadOpportunities(page + 1, true)}
              >
                {loadingMore ? "Loading more..." : "Load more opportunities"}
              </Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
