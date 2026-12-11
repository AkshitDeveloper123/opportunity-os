"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Bookmark } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { OpportunityListItem, OpportunityListResponse } from "@/lib/types";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";
import { OpportunityCard } from "@/components/opportunities/opportunity-card";

export default function SavedPage() {
  const { pushToast } = useToast();
  const [items, setItems] = useState<OpportunityListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<OpportunityListResponse>("/api/v1/saved")
      .then((res) => setItems(res.items))
      .catch((err) =>
        setError(err instanceof ApiError ? err.detail : "Failed to load saved listings.")
      )
      .finally(() => setLoading(false));
  }, []);

  const handleToggleSave = async (id: string, currentlySaved: boolean) => {
    try {
      await apiFetch(`/api/v1/opportunities/${id}/save`, {
        method: currentlySaved ? "DELETE" : "POST",
      });
      if (currentlySaved) {
        setItems((prev) => prev.filter((item) => item.id !== id));
      }
      pushToast({
        title: currentlySaved ? "Removed from Saved" : "Saved",
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Action failed",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[var(--ink-primary)]">
          Saved Opportunities
        </h1>
        <p className="text-sm text-[var(--ink-muted)] mt-1">
          Bookmarked hackathons, internships, and programmes ordered by nearest deadline.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-200 bg-[var(--danger-soft)] p-4 text-sm text-[var(--danger)]"
        >
          {error}
        </div>
      )}

      {loading ? (
        <CardListSkeleton count={2} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Bookmark}
          title="No saved opportunities yet"
          description="Save hackathons or internships from Discover to compare eligibility and deadlines here."
          action={
            <Button asChild>
              <Link href="/discover">Explore Opportunity Radar</Link>
            </Button>
          }
        />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {items.map((item) => (
            <OpportunityCard
              key={item.id}
              item={item}
              onToggleSave={handleToggleSave}
            />
          ))}
        </div>
      )}
    </div>
  );
}
