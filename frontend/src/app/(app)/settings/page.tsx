"use client";

import React, { useEffect, useState } from "react";
import { Settings, Save, CheckCircle2, AlertCircle } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { ProfileBundle } from "@/lib/types";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";

interface IntegrationItem {
  key: string;
  name: string;
  connected: boolean;
  status: string;
  requirements: string;
}

interface IntegrationsResponse {
  database: { connected: boolean; dialect: string };
  worker: { mode: string; redis_configured: boolean };
  integrations: IntegrationItem[];
}

export default function SettingsPage() {
  const { pushToast } = useToast();
  const [loading, setLoading] = useState(true);
  const [integData, setIntegData] = useState<IntegrationsResponse | null>(null);

  const [frequency, setFrequency] = useState<"realtime" | "daily" | "weekly">("daily");
  const [digestEnabled, setDigestEnabled] = useState(true);
  const [emailEnabled, setEmailEnabled] = useState(false);
  const [quietStart, setQuietStart] = useState("22:30");
  const [quietEnd, setQuietEnd] = useState("07:00");
  const [timezone, setTimezone] = useState("Asia/Kolkata");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiFetch<ProfileBundle>("/api/v1/profiles/me"),
      apiFetch<IntegrationsResponse>("/api/v1/settings/integrations"),
    ])
      .then(([bundle, integ]) => {
        if (!active) return;
        setFrequency(bundle.preferences.notification_frequency);
        setDigestEnabled(bundle.preferences.digest_enabled);
        setEmailEnabled(bundle.preferences.email_notifications_enabled);
        setQuietStart(bundle.preferences.quiet_hours_start || "22:30");
        setQuietEnd(bundle.preferences.quiet_hours_end || "07:00");
        setTimezone(bundle.preferences.timezone || "Asia/Kolkata");
        setIntegData(integ);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSavePrefs = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiFetch("/api/v1/profiles/me/preferences", {
        method: "PUT",
        body: JSON.stringify({
          notification_frequency: frequency,
          digest_enabled: digestEnabled,
          email_notifications_enabled: emailEnabled,
          quiet_hours_start: quietStart,
          quiet_hours_end: quietEnd,
          timezone,
        }),
      });
      pushToast({ title: "Notification preferences saved", tone: "success" });
    } catch (err) {
      pushToast({
        title: "Could not save preferences",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <CardListSkeleton count={3} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
          <Settings className="h-5 w-5 text-[var(--brand-primary)]" />
          Settings & Integration Status
        </h1>
        <p className="text-sm text-[var(--ink-muted)] mt-1">
          Configure reminder schedules, quiet hours, and inspect live integration boundaries.
        </p>
      </div>

      {/* Notification & Quiet Hours Settings */}
      <Card>
        <CardHeader>
          <CardTitle>Notification & Digest Preferences</CardTitle>
          <CardDescription>
            Reminders respect your quiet hours and never duplicate alerts.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSavePrefs} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="space-y-1">
                <label htmlFor="s-freq" className="text-xs font-medium">
                  Reminder frequency
                </label>
                <Select
                  id="s-freq"
                  value={frequency}
                  onChange={(e) =>
                    setFrequency(e.target.value as "realtime" | "daily" | "weekly")
                  }
                >
                  <option value="realtime">Real-time (in-app)</option>
                  <option value="daily">Daily digest</option>
                  <option value="weekly">Weekly digest</option>
                </Select>
              </div>
              <div className="space-y-1">
                <label htmlFor="s-tz" className="text-xs font-medium">
                  Timezone
                </label>
                <Input
                  id="s-tz"
                  value={timezone}
                  onChange={(e) => setTimezone(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="s-qs" className="text-xs font-medium">
                  Quiet hours start
                </label>
                <Input
                  id="s-qs"
                  type="time"
                  value={quietStart}
                  onChange={(e) => setQuietStart(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="s-qe" className="text-xs font-medium">
                  Quiet hours end
                </label>
                <Input
                  id="s-qe"
                  type="time"
                  value={quietEnd}
                  onChange={(e) => setQuietEnd(e.target.value)}
                />
              </div>
            </div>

            <div className="flex flex-wrap gap-6 text-sm">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={digestEnabled}
                  onChange={(e) => setDigestEnabled(e.target.checked)}
                />
                Enable periodic summary digest
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={emailEnabled}
                  onChange={(e) => setEmailEnabled(e.target.checked)}
                />
                Email notifications (requires server SMTP configuration)
              </label>
            </div>

            <div className="flex justify-end">
              <Button type="submit" disabled={saving}>
                <Save className="h-4 w-4" />
                {saving ? "Saving..." : "Save settings"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Runtime & Integration Boundary Status */}
      {integData && (
        <Card>
          <CardHeader>
            <CardTitle>Integrations & Runtime Status</CardTitle>
            <CardDescription>
              Database: <strong>{integData.database.dialect}</strong> · Background worker:{" "}
              <strong>{integData.worker.mode}</strong>
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 md:grid-cols-2">
            {integData.integrations.map((item) => (
              <div
                key={item.key}
                className="rounded-lg border border-[var(--border-subtle)] p-4 space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold flex items-center gap-1.5">
                    {item.connected ? (
                      <CheckCircle2 className="h-4 w-4 text-[var(--positive)]" />
                    ) : (
                      <AlertCircle className="h-4 w-4 text-[var(--warning)]" />
                    )}
                    {item.name}
                  </span>
                  <Badge variant={item.connected ? "positive" : "warning"}>
                    {item.status}
                  </Badge>
                </div>
                <p className="text-xs text-[var(--ink-muted)]">{item.requirements}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
