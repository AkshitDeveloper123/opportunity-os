"use client";

import React, { useEffect, useState } from "react";
import { Award, Download, Plus, Save, Trash2, AlertTriangle } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { AchievementItem, ProfileBundle } from "@/lib/types";
import { useAuth } from "@/components/layout/auth-context";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { CardListSkeleton } from "@/components/ui/loading-skeleton";

const BRANCHES = [
  "CSE",
  "IT",
  "AI/DS",
  "ECE",
  "EE",
  "Mechanical",
  "Civil",
  "Chemical",
  "Biotechnology",
  "Instrumentation",
  "Aerospace",
  "Other",
];

export default function ProfilePage() {
  const { refreshSession } = useAuth();
  const { pushToast } = useToast();

  const [bundle, setBundle] = useState<ProfileBundle | null>(null);
  const [achievements, setAchievements] = useState<AchievementItem[]>([]);
  const [loading, setLoading] = useState(true);

  const [fullName, setFullName] = useState("");
  const [country, setCountry] = useState("");
  const [state, setState] = useState("");
  const [city, setCity] = useState("");
  const [nationality, setNationality] = useState("");
  const [college, setCollege] = useState("");
  const [degree, setDegree] = useState("");
  const [branch, setBranch] = useState("CSE");
  const [academicYear, setAcademicYear] = useState("");
  const [semester, setSemester] = useState("");
  const [age, setAge] = useState("");
  const [interests, setInterests] = useState("");
  const [careerGoals, setCareerGoals] = useState("");
  const [weeklyHours, setWeeklyHours] = useState("");
  const [saving, setSaving] = useState(false);

  const [newSkill, setNewSkill] = useState("");
  const [newProf, setNewProf] = useState<"beginner" | "intermediate" | "advanced">("intermediate");

  const [achTitle, setAchTitle] = useState("");
  const [achIssuer, setAchIssuer] = useState("");
  const [achCategory, setAchCategory] = useState<
    "hackathon_win" | "finalist" | "certification" | "project" | "open_source" | "scholarship" | "other"
  >("project");

  useEffect(() => {
    let active = true;
    Promise.all([
      apiFetch<ProfileBundle>("/api/v1/profiles/me"),
      apiFetch<AchievementItem[]>("/api/v1/achievements"),
    ])
      .then(([b, a]) => {
        if (!active) return;
        setBundle(b);
        setAchievements(a);
        setFullName(b.full_name);
        setCountry(b.profile.country || "");
        setState(b.profile.state || "");
        setCity(b.profile.city || "");
        setNationality(b.profile.nationality || "");
        setCollege(b.profile.college || "");
        setDegree(b.profile.degree || "");
        setBranch(b.profile.branch || "CSE");
        setAcademicYear(b.profile.academic_year ? String(b.profile.academic_year) : "");
        setSemester(b.profile.semester ? String(b.profile.semester) : "");
        setAge(b.profile.age ? String(b.profile.age) : "");
        setInterests((b.profile.interests || []).join(", "));
        setCareerGoals(b.profile.career_goals || "");
        setWeeklyHours(
          b.profile.weekly_availability_hours ? String(b.profile.weekly_availability_hours) : ""
        );
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await apiFetch<ProfileBundle>("/api/v1/profiles/me", {
        method: "PATCH",
        body: JSON.stringify({
          full_name: fullName,
          country: country || null,
          state: state || null,
          city: city || null,
          nationality: nationality || null,
          college: college || null,
          degree: degree || null,
          branch: branch || null,
          academic_year: academicYear ? Number(academicYear) : null,
          semester: semester ? Number(semester) : null,
          age: age ? Number(age) : null,
          interests: interests
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          career_goals: careerGoals || null,
          weekly_availability_hours: weeklyHours ? Number(weeklyHours) : null,
          onboarding_completed: true,
        }),
      });
      setBundle(updated);
      await refreshSession();
      pushToast({ title: "Profile updated", tone: "success" });
    } catch (err) {
      pushToast({
        title: "Save failed",
        description: err instanceof ApiError ? err.detail : "Verify inputs.",
        tone: "error",
      });
    } finally {
      setSaving(false);
    }
  };

  const handleAddSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSkill.trim()) return;
    try {
      const updated = await apiFetch<ProfileBundle>("/api/v1/profiles/me/skills", {
        method: "POST",
        body: JSON.stringify({ skill_name: newSkill.trim(), proficiency: newProf }),
      });
      setBundle(updated);
      setNewSkill("");
      pushToast({ title: "Skill updated", tone: "success" });
    } catch {
      pushToast({ title: "Could not add skill", tone: "error" });
    }
  };

  const handleDeleteSkill = async (skillRowId: string) => {
    try {
      const updated = await apiFetch<ProfileBundle>(`/api/v1/profiles/me/skills/${skillRowId}`, {
        method: "DELETE",
      });
      setBundle(updated);
    } catch {
      pushToast({ title: "Could not remove skill", tone: "error" });
    }
  };

  const handleAddAchievement = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const created = await apiFetch<AchievementItem>("/api/v1/achievements", {
        method: "POST",
        body: JSON.stringify({
          title: achTitle,
          issuer: achIssuer,
          category: achCategory,
        }),
      });
      setAchievements((prev) => [created, ...prev]);
      setAchTitle("");
      setAchIssuer("");
      pushToast({ title: "Achievement added", tone: "success" });
    } catch (err) {
      pushToast({
        title: "Could not add achievement",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    }
  };

  const handleDeleteAch = async (id: string) => {
    try {
      await apiFetch(`/api/v1/achievements/${id}`, { method: "DELETE" });
      setAchievements((prev) => prev.filter((a) => a.id !== id));
    } catch {
      pushToast({ title: "Delete failed", tone: "error" });
    }
  };

  const handleExportSummary = async () => {
    try {
      const res = await apiFetch<{ markdown: string }>("/api/v1/profiles/me/export");
      const blob = new Blob([res.markdown], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "opportunityos-profile-summary.md";
      a.click();
      URL.revokeObjectURL(url);
      pushToast({ title: "Exported profile summary (.md)", tone: "success" });
    } catch {
      pushToast({ title: "Export failed", tone: "error" });
    }
  };

  if (loading || !bundle) return <CardListSkeleton count={3} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Student Profile & Achievements</h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            Completion: {bundle.completion_percent}% · Private profile details are never shared
            publicly by default.
          </p>
        </div>
        <Button variant="outline" onClick={handleExportSummary}>
          <Download className="h-4 w-4" /> Export summary (.md)
        </Button>
      </div>

      {bundle.missing_for_eligibility.length > 0 && (
        <Card className="border-amber-200 bg-[var(--warning-soft)]">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm text-amber-950 flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-[var(--warning)]" />
              Fields affecting eligibility verification
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-amber-900 space-y-1">
            {bundle.missing_for_eligibility.map((m) => (
              <p key={m.field}>
                <strong>{m.label}:</strong> {m.impact}
              </p>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Profile Form */}
      <Card>
        <CardHeader>
          <CardTitle>Academic & Eligibility Details</CardTitle>
          <CardDescription>
            Age and nationality remain optional—only fill them if you want age/nationality-gated
            listings verified automatically.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSaveProfile} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-1">
                <label htmlFor="p-name" className="text-xs font-medium">
                  Full name
                </label>
                <Input
                  id="p-name"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="p-country" className="text-xs font-medium">
                  Country of residence
                </label>
                <Input
                  id="p-country"
                  value={country}
                  onChange={(e) => setCountry(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="p-state" className="text-xs font-medium">
                  State
                </label>
                <Input id="p-state" value={state} onChange={(e) => setState(e.target.value)} />
              </div>
              <div className="space-y-1">
                <label htmlFor="p-city" className="text-xs font-medium">
                  City
                </label>
                <Input id="p-city" value={city} onChange={(e) => setCity(e.target.value)} />
              </div>
              <div className="space-y-1">
                <label htmlFor="p-college" className="text-xs font-medium">
                  College / University
                </label>
                <Input
                  id="p-college"
                  value={college}
                  onChange={(e) => setCollege(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="p-branch" className="text-xs font-medium">
                  Engineering branch
                </label>
                <Select
                  id="p-branch"
                  value={branch}
                  onChange={(e) => setBranch(e.target.value)}
                >
                  {BRANCHES.map((b) => (
                    <option key={b} value={b}>
                      {b}
                    </option>
                  ))}
                </Select>
              </div>
              <div className="space-y-1">
                <label htmlFor="p-degree" className="text-xs font-medium">
                  Degree
                </label>
                <Input id="p-degree" value={degree} onChange={(e) => setDegree(e.target.value)} />
              </div>
              <div className="space-y-1">
                <label htmlFor="p-year" className="text-xs font-medium">
                  Academic year (1-6)
                </label>
                <Input
                  id="p-year"
                  type="number"
                  min={1}
                  max={6}
                  value={academicYear}
                  onChange={(e) => setAcademicYear(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="p-sem" className="text-xs font-medium">
                  Semester
                </label>
                <Input
                  id="p-sem"
                  type="number"
                  min={1}
                  max={12}
                  value={semester}
                  onChange={(e) => setSemester(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="p-nat" className="text-xs font-medium">
                  Nationality (optional)
                </label>
                <Input
                  id="p-nat"
                  value={nationality}
                  onChange={(e) => setNationality(e.target.value)}
                  placeholder="Optional"
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="p-age" className="text-xs font-medium">
                  Age (optional)
                </label>
                <Input
                  id="p-age"
                  type="number"
                  min={14}
                  max={80}
                  value={age}
                  onChange={(e) => setAge(e.target.value)}
                  placeholder="Optional"
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="p-hours" className="text-xs font-medium">
                  Weekly availability (hours)
                </label>
                <Input
                  id="p-hours"
                  type="number"
                  min={1}
                  max={80}
                  value={weeklyHours}
                  onChange={(e) => setWeeklyHours(e.target.value)}
                />
              </div>
            </div>

            <div className="space-y-1">
              <label htmlFor="p-int" className="text-xs font-medium">
                Technical interests & topics (comma-separated)
              </label>
              <Input
                id="p-int"
                value={interests}
                onChange={(e) => setInterests(e.target.value)}
              />
            </div>

            <div className="space-y-1">
              <label htmlFor="p-goals" className="text-xs font-medium">
                Career goals
              </label>
              <Textarea
                id="p-goals"
                value={careerGoals}
                onChange={(e) => setCareerGoals(e.target.value)}
              />
            </div>

            <div className="flex justify-end">
              <Button type="submit" disabled={saving}>
                <Save className="h-4 w-4" />
                {saving ? "Saving..." : "Save profile"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Skills & Achievements Grid */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Technical Skills</CardTitle>
            <CardDescription>Used for skill-gap analysis and matching explanations.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleAddSkill} className="flex gap-2">
              <Input
                placeholder="Skill (e.g. Docker, Rust)"
                value={newSkill}
                onChange={(e) => setNewSkill(e.target.value)}
              />
              <Select
                aria-label="Skill proficiency"
                value={newProf}
                onChange={(e) =>
                  setNewProf(e.target.value as "beginner" | "intermediate" | "advanced")
                }
                className="w-36"
              >
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </Select>
              <Button type="submit" size="sm">
                <Plus className="h-4 w-4" />
              </Button>
            </form>

            <div className="flex flex-wrap gap-2">
              {bundle.skills.map((s) => (
                <div
                  key={s.id}
                  className="inline-flex items-center gap-1.5 rounded-full border border-[var(--border-subtle)] bg-[var(--bg-subtle)] px-3 py-1 text-xs"
                >
                  <span className="font-medium">{s.name}</span>
                  <span className="text-[var(--ink-muted)]">({s.proficiency})</span>
                  <button
                    type="button"
                    onClick={() => handleDeleteSkill(s.id)}
                    className="ml-1 text-slate-400 hover:text-red-600 cursor-pointer"
                    aria-label={`Remove ${s.name}`}
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Award className="h-4 w-4 text-[var(--brand-primary)]" />
              Achievements & Certificates
            </CardTitle>
            <CardDescription>Self-reported student accomplishments.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleAddAchievement} className="grid gap-2 sm:grid-cols-3">
              <Input
                required
                placeholder="Achievement title"
                value={achTitle}
                onChange={(e) => setAchTitle(e.target.value)}
              />
              <Input
                required
                placeholder="Issuer / Event"
                value={achIssuer}
                onChange={(e) => setAchIssuer(e.target.value)}
              />
              <div className="flex gap-2">
                <Select
                  aria-label="Achievement category"
                  value={achCategory}
                  onChange={(e) =>
                    setAchCategory(
                      e.target.value as
                        | "hackathon_win"
                        | "finalist"
                        | "certification"
                        | "project"
                        | "open_source"
                        | "scholarship"
                        | "other"
                    )
                  }
                >
                  <option value="project">Project</option>
                  <option value="hackathon_win">Hackathon win</option>
                  <option value="finalist">Finalist</option>
                  <option value="certification">Certification</option>
                  <option value="open_source">Open source</option>
                </Select>
                <Button type="submit" size="sm">
                  <Plus className="h-4 w-4" />
                </Button>
              </div>
            </form>

            <div className="space-y-2">
              {achievements.map((a) => (
                <div
                  key={a.id}
                  className="flex items-center justify-between gap-3 rounded-lg border border-[var(--border-subtle)] p-2.5 text-sm"
                >
                  <div>
                    <p className="font-medium">{a.title}</p>
                    <p className="text-xs text-[var(--ink-muted)]">
                      {a.issuer} · <Badge variant="neutral">{a.category}</Badge>
                    </p>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => handleDeleteAch(a.id)}
                    aria-label="Delete achievement"
                  >
                    <Trash2 className="h-4 w-4 text-slate-500" />
                  </Button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
