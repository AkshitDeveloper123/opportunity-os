"use client";

import React, { useEffect, useState } from "react";
import {
  Sparkles,
  Send,
  CheckCircle2,
  XCircle,
  ShieldAlert,
  History,
  Database,
} from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type {
  ActionApprovalItem,
  AgentRunItem,
  AssistantChatResponse,
} from "@/lib/types";
import { formatDateDisplay } from "@/lib/utils";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

interface ChatMessage {
  role: "user" | "assistant";
  text: string;
  freshness?: string;
  tools?: Array<Record<string, unknown>>;
}

export default function AssistantPage() {
  const { pushToast } = useToast();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  const [providerInfo, setProviderInfo] = useState<{
    provider: string;
    configured: boolean;
  }>({ provider: "none", configured: false });
  const [approvals, setApprovals] = useState<ActionApprovalItem[]>([]);
  const [runs, setRuns] = useState<AgentRunItem[]>([]);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiFetch<{ ai: { provider: string; configured: boolean } }>("/api/v1/health"),
      apiFetch<ActionApprovalItem[]>("/api/v1/assistant/approvals"),
      apiFetch<AgentRunItem[]>("/api/v1/assistant/runs"),
    ])
      .then(([health, appRes, runRes]) => {
        if (!active) return;
        setProviderInfo(health.ai);
        setApprovals(appRes);
        setRuns(runRes);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const sendPrompt = async (promptText: string) => {
    const trimmed = promptText.trim();
    if (!trimmed) return;
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setInput("");
    setSending(true);
    try {
      const res = await apiFetch<AssistantChatResponse>("/api/v1/assistant/chat", {
        method: "POST",
        body: JSON.stringify({ message: trimmed }),
      });
      setProviderInfo({ provider: res.provider, configured: res.provider_configured });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.reply,
          freshness: res.data_freshness_label,
          tools: res.tool_calls,
        },
      ]);
      if (res.proposed_approvals.length > 0) {
        setApprovals((prev) => [...res.proposed_approvals, ...prev]);
      }
      const updatedRuns = await apiFetch<AgentRunItem[]>("/api/v1/assistant/runs");
      setRuns(updatedRuns);
    } catch (err) {
      pushToast({
        title: "Assistant error",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    } finally {
      setSending(false);
    }
  };

  const handleDecision = async (id: string, approve: boolean) => {
    try {
      const updated = await apiFetch<ActionApprovalItem>(
        `/api/v1/assistant/approvals/${id}/${approve ? "approve" : "reject"}`,
        { method: "POST" }
      );
      setApprovals((prev) => prev.map((a) => (a.id === id ? updated : a)));
      pushToast({
        title: approve ? "Approved and executed" : "Proposal rejected",
        tone: approve ? "success" : "info",
      });
    } catch (err) {
      pushToast({
        title: "Decision failed",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-[var(--ai-accent)]" />
            Controlled AI Assistant
          </h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            Answers strictly from persisted OpportunityOS records using user-scoped tools. Drafts
            tasks or roadmaps only after your explicit approval.
          </p>
        </div>

        <Badge variant={providerInfo.configured ? "ai" : "warning"}>
          {providerInfo.configured
            ? `Provider active: ${providerInfo.provider.toUpperCase()}`
            : "Local deterministic mode (AI_PROVIDER=none)"}
        </Badge>
      </div>

      {!providerInfo.configured && (
        <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-[var(--warning-soft)] p-3.5 text-xs text-amber-950">
          <ShieldAlert className="h-4 w-4 text-[var(--warning)] shrink-0 mt-0.5" />
          <div>
            <strong>No external LLM key configured.</strong> The assistant is running in
            deterministic local mode using your real database records and eligibility engine—never
            pretending an LLM ran. Set <code className="font-mono">AI_PROVIDER=openai</code> or{" "}
            <code className="font-mono">gemini</code> in <code className="font-mono">.env</code>{" "}
            to enable model-generated responses.
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Conversation Panel */}
        <Card className="lg:col-span-2 flex flex-col">
          <CardHeader>
            <CardTitle>Ask about opportunities, eligibility, or deadlines</CardTitle>
            <CardDescription>
              Try quick prompts or ask in natural language.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex-1 flex flex-col justify-between space-y-4">
            <div className="flex flex-wrap gap-2">
              {[
                "Find AI hackathons and draft a prep task",
                "Summarise my upcoming deadlines",
                "Explain my profile eligibility gaps",
                "Create a 7-day preparation plan for a hackathon",
              ].map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => sendPrompt(prompt)}
                  className="rounded-full border border-violet-200 bg-[var(--ai-soft)] px-3 py-1 text-xs font-medium text-[var(--ai-accent)] hover:bg-violet-100 cursor-pointer"
                >
                  {prompt}
                </button>
              ))}
            </div>

            <div className="space-y-3 min-h-[240px] max-h-[420px] overflow-y-auto rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-4">
              {messages.length === 0 ? (
                <p className="text-sm text-[var(--ink-muted)] text-center py-12">
                  Ask a question above to run scoped profile, deadline, and opportunity tools.
                </p>
              ) : (
                messages.map((m, idx) => (
                  <div
                    key={idx}
                    className={`rounded-xl p-3 text-sm ${
                      m.role === "user"
                        ? "ml-8 bg-[var(--brand-primary)] text-white"
                        : "mr-8 bg-white border border-[var(--border-subtle)] text-[var(--ink-primary)]"
                    }`}
                  >
                    <p className="whitespace-pre-line">{m.text}</p>
                    {m.role === "assistant" && m.freshness && (
                      <div className="mt-2 pt-2 border-t border-[var(--border-subtle)] flex flex-wrap items-center gap-2 text-[11px] text-[var(--ink-muted)]">
                        <Database className="h-3 w-3" />
                        <span>Source basis: {m.freshness.replace("_", " ")}</span>
                        {m.tools && m.tools.length > 0 && (
                          <span>
                            · Tools: {m.tools.map((t) => String(t.tool)).join(", ")}
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendPrompt(input);
              }}
              className="flex gap-2"
            >
              <Input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about deadlines, eligibility, or draft a task..."
                aria-label="Assistant prompt"
              />
              <Button type="submit" variant="ai" disabled={sending}>
                <Send className="h-4 w-4" />
                {sending ? "Running..." : "Send"}
              </Button>
            </form>
          </CardContent>
        </Card>

        {/* Approvals & Run History */}
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Pending & Past Approvals</CardTitle>
              <CardDescription>
                State-changing drafts wait here until you explicitly approve.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {approvals.length === 0 ? (
                <p className="text-xs text-[var(--ink-muted)]">
                  No action proposals yet. Ask the assistant to draft a task or prep roadmap.
                </p>
              ) : (
                approvals.slice(0, 6).map((a) => (
                  <div
                    key={a.id}
                    className="rounded-lg border border-[var(--border-subtle)] p-3 text-xs space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <Badge
                        variant={
                          a.status === "pending"
                            ? "warning"
                            : a.status === "executed"
                            ? "positive"
                            : "neutral"
                        }
                      >
                        {a.status}
                      </Badge>
                      <span className="text-[var(--ink-muted)]">{a.action_type}</span>
                    </div>
                    <p className="font-semibold text-sm text-[var(--ink-primary)]">{a.title}</p>
                    <p className="text-[var(--ink-secondary)]">{a.summary}</p>
                    {a.status === "pending" && (
                      <div className="flex gap-2 pt-1">
                        <Button
                          size="sm"
                          className="flex-1"
                          onClick={() => handleDecision(a.id, true)}
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleDecision(a.id, false)}
                        >
                          <XCircle className="h-3.5 w-3.5" /> Reject
                        </Button>
                      </div>
                    )}
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <History className="h-4 w-4" /> Recent Agent Runs
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {runs.length === 0 ? (
                <p className="text-xs text-[var(--ink-muted)]">No runs recorded yet.</p>
              ) : (
                runs.slice(0, 5).map((r) => (
                  <div
                    key={r.id}
                    className="rounded-lg border border-[var(--border-subtle)] p-2.5 text-xs space-y-1"
                  >
                    <div className="flex justify-between">
                      <span className="font-semibold">{r.provider}</span>
                      <span className="text-[var(--ink-muted)]">
                        {formatDateDisplay(r.created_at)}
                      </span>
                    </div>
                    <p className="truncate text-[var(--ink-secondary)]">{r.prompt_redacted}</p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
