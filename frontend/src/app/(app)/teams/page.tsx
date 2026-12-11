"use client";

import React, { useEffect, useState } from "react";
import { Users, Plus, UserPlus } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { TeamItem } from "@/lib/types";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";

interface Candidate {
  id: string;
  full_name: string;
  branch: string;
}

export default function TeamsPage() {
  const { pushToast } = useToast();
  const [teams, setTeams] = useState<TeamItem[]>([]);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [loading, setLoading] = useState(true);

  const [teamName, setTeamName] = useState("");
  const [teamDesc, setTeamDesc] = useState("");
  const [lookingRoles, setLookingRoles] = useState("Frontend, ML");

  const [selectedCand, setSelectedCand] = useState<Record<string, string>>({});
  const [placeholderName, setPlaceholderName] = useState<Record<string, string>>({});
  const [memberRole, setMemberRole] = useState<Record<string, string>>({});

  useEffect(() => {
    let active = true;
    Promise.all([
      apiFetch<TeamItem[]>("/api/v1/teams"),
      apiFetch<Candidate[]>("/api/v1/teams/candidates"),
    ])
      .then(([t, c]) => {
        if (!active) return;
        setTeams(t);
        setCandidates(c);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleCreateTeam = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const created = await apiFetch<TeamItem>("/api/v1/teams", {
        method: "POST",
        body: JSON.stringify({
          name: teamName,
          description: teamDesc || null,
          looking_for_roles: lookingRoles
            .split(",")
            .map((r) => r.trim())
            .filter(Boolean),
        }),
      });
      setTeams((prev) => [created, ...prev]);
      setTeamName("");
      setTeamDesc("");
      pushToast({ title: "Team created", tone: "success" });
    } catch (err) {
      pushToast({
        title: "Could not create team",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  const handleAddMember = async (teamId: string) => {
    const candId = selectedCand[teamId];
    const customName = (placeholderName[teamId] || "").trim();
    const candObj = candidates.find((c) => c.id === candId);
    const displayName = candObj ? candObj.full_name : customName;
    if (!displayName) return;

    try {
      const updated = await apiFetch<TeamItem>(`/api/v1/teams/${teamId}/members`, {
        method: "POST",
        body: JSON.stringify({
          user_id: candObj ? candObj.id : null,
          display_name: displayName,
          role: memberRole[teamId] || "member",
        }),
      });
      setTeams((prev) => prev.map((t) => (t.id === teamId ? updated : t)));
      setPlaceholderName((prev) => ({ ...prev, [teamId]: "" }));
      setSelectedCand((prev) => ({ ...prev, [teamId]: "" }));
      pushToast({
        title: candObj ? "Local teammate added" : "Local placeholder saved",
        description: candObj
          ? undefined
          : "Saved locally; no external email or chat invitation was sent.",
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Could not add member",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Student Teams</h1>
        <p className="text-sm text-[var(--ink-muted)] mt-1">
          Organise hackathon and project squads locally. Private emails and contact details are
          never exposed.
        </p>
      </div>

      <Card>
        <CardContent className="p-4">
          <form onSubmit={handleCreateTeam} className="grid gap-3 sm:grid-cols-4">
            <Input
              required
              placeholder="Team name"
              value={teamName}
              onChange={(e) => setTeamName(e.target.value)}
            />
            <Input
              placeholder="Project focus / summary"
              value={teamDesc}
              onChange={(e) => setTeamDesc(e.target.value)}
            />
            <Input
              placeholder="Looking for roles (comma-separated)"
              value={lookingRoles}
              onChange={(e) => setLookingRoles(e.target.value)}
            />
            <Button type="submit">
              <Plus className="h-4 w-4" /> Create team
            </Button>
          </form>
        </CardContent>
      </Card>

      {loading ? (
        <CardListSkeleton count={2} />
      ) : teams.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No teams yet"
          description="Create a squad above to assign roles and keep track of team tasks."
        />
      ) : (
        <div className="space-y-4">
          {teams.map((team) => (
            <Card key={team.id}>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle>{team.name}</CardTitle>
                    <CardDescription>
                      {team.description || "Hackathon / engineering squad"}
                      {team.opportunity_title ? ` · Linked: ${team.opportunity_title}` : ""}
                    </CardDescription>
                  </div>
                  <Badge variant="neutral">{team.tasks_count} team tasks</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-2 sm:grid-cols-2">
                  {team.members.map((m) => (
                    <div
                      key={m.id}
                      className="flex items-center justify-between rounded-lg border border-[var(--border-subtle)] p-2.5 text-sm"
                    >
                      <div>
                        <p className="font-medium">{m.display_name}</p>
                        <p className="text-xs text-[var(--ink-muted)] capitalize">
                          Role: {m.role}
                        </p>
                      </div>
                      <Badge
                        variant={m.invite_status === "active" ? "positive" : "warning"}
                      >
                        {m.invite_status === "active"
                          ? "Active member"
                          : "Local placeholder (not sent)"}
                      </Badge>
                    </div>
                  ))}
                </div>

                <div className="grid gap-2 sm:grid-cols-4 pt-2 border-t border-[var(--border-subtle)]">
                  <Select
                    aria-label="Select local user"
                    value={selectedCand[team.id] || ""}
                    onChange={(e) =>
                      setSelectedCand((prev) => ({ ...prev, [team.id]: e.target.value }))
                    }
                  >
                    <option value="">Select local student...</option>
                    {candidates.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.full_name} ({c.branch})
                      </option>
                    ))}
                  </Select>
                  <Input
                    placeholder="Or placeholder name..."
                    value={placeholderName[team.id] || ""}
                    onChange={(e) =>
                      setPlaceholderName((prev) => ({ ...prev, [team.id]: e.target.value }))
                    }
                  />
                  <Select
                    aria-label="Member role"
                    value={memberRole[team.id] || "member"}
                    onChange={(e) =>
                      setMemberRole((prev) => ({ ...prev, [team.id]: e.target.value }))
                    }
                  >
                    <option value="member">Member</option>
                    <option value="backend">Backend</option>
                    <option value="frontend">Frontend</option>
                    <option value="ml">ML / AI</option>
                    <option value="design">Design</option>
                  </Select>
                  <Button variant="secondary" onClick={() => handleAddMember(team.id)}>
                    <UserPlus className="h-4 w-4" /> Add member
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
