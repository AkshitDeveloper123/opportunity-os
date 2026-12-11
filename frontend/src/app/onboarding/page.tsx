"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, CheckCircle2, Sparkles } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { ProfileBundle } from "@/lib/types";
import { useAuth } from "@/components/layout/auth-context";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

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

const CATEGORIES = [
  "hackathon",
  "internship",
  "competition",
  "workshop",
  "conference",
  "research",
  "fellowship",
  "scholarship",
  "open_source",
  "other",
];

export default function OnboardingPage() {
  const router = useRouter();
  const { user, loading, refreshSession } = useAuth();
  const { pushToast } = useToast();

  const [step, setStep] = useState(1);
  const [country, setCountry] = useState("India");
  const [state, setState] = useState("");
  const [city, setCity] = useState("");
  const [college, setCollege] = useState("");
  const [degree, setDegree] = useState("B.Tech");
  const [branch, setBranch] = useState("CSE");
  const [academicYear, setAcademicYear] = useState("2");
  const [interests, setInterests] = useState("ai, backend, open_source");
  const [skillName, setSkillName] = useState("Python");
  const [skillProf, setSkillProf] = useState<"beginner" | "intermediate" | "advanced">("intermediate");
  const [careerGoals, setCareerGoals] = useState("");
  const [selectedCategories, setSelectedCategories] = useState<string[]>([
    "hackathon",
    "internship",
  ]);
  const [selectedModes, setSelectedModes] = useState<string[]>([
    "online",
    "hybrid",
    "in_person",
  ]);
  const [freeOnly, setFreeOnly] = useState<boolean>(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
      return;
    }
    if (user) {
      apiFetch<ProfileBundle>("/api/v1/profiles/me")
        .then((bundle) => {
          if (bundle.profile.country) setCountry(bundle.profile.country);
          if (bundle.profile.state) setState(bundle.profile.state);
          if (bundle.profile.city) setCity(bundle.profile.city);
          if (bundle.profile.college) setCollege(bundle.profile.college);
          if (bundle.profile.degree) setDegree(bundle.profile.degree);
          if (bundle.profile.branch) setBranch(bundle.profile.branch);
          if (bundle.profile.academic_year) {
            setAcademicYear(String(bundle.profile.academic_year));
          }
          if (bundle.profile.interests?.length) {
            setInterests(bundle.profile.interests.join(", "));
          }
          if (bundle.profile.career_goals) setCareerGoals(bundle.profile.career_goals);
          if (bundle.preferences.preferred_categories?.length) {
            setSelectedCategories(bundle.preferences.preferred_categories);
          }
          if (bundle.preferences.preferred_modes?.length) {
            setSelectedModes(bundle.preferences.preferred_modes);
          }
          if (typeof bundle.preferences.free_only === "boolean") {
            setFreeOnly(bundle.preferences.free_only);
          }
        })
        .catch(() => {});
    }
  }, [loading, user, router]);

  const toggleItem = (list: string[], value: string, setter: (v: string[]) => void) => {
    setter(
      list.includes(value) ? list.filter((i) => i !== value) : [...list, value]
    );
  };

  const handleFinish = async (skipToDiscover = false) => {
    setSaving(true);
    try {
      await apiFetch("/api/v1/profiles/me", {
        method: "PATCH",
        body: JSON.stringify({
          country: country || null,
          state: state || null,
          city: city || null,
          college: college || null,
          degree: degree || null,
          branch: branch || null,
          academic_year: academicYear ? Number(academicYear) : null,
          interests: interests
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          career_goals: careerGoals || null,
          onboarding_completed: true,
        }),
      });

      if (skillName.trim()) {
        await apiFetch("/api/v1/profiles/me/skills", {
          method: "POST",
          body: JSON.stringify({
            skill_name: skillName.trim(),
            proficiency: skillProf,
          }),
        });
      }

      await apiFetch("/api/v1/profiles/me/preferences", {
        method: "PUT",
        body: JSON.stringify({
          preferred_categories: selectedCategories,
          preferred_modes: selectedModes,
          free_only: freeOnly,
        }),
      });

      await refreshSession();
      pushToast({
        title: "Profile saved",
        description: "Eligibility and relevance checks now use your profile.",
        tone: "success",
      });
      router.push(skipToDiscover ? "/discover" : "/dashboard");
    } catch (err) {
      pushToast({
        title: "Could not save onboarding",
        description: err instanceof ApiError ? err.detail : "Try again.",
        tone: "error",
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] py-10 px-4">
      <div className="mx-auto max-w-2xl space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-[var(--ink-primary)]">
              Set up your Student OS
            </h1>
            <p className="text-sm text-[var(--ink-muted)]">
              Step {step} of 3 — Only enter what helps check eligibility. All fields remain
              editable later.
            </p>
          </div>
          <Button variant="ghost" size="sm" onClick={() => handleFinish(true)}>
            Skip for now
          </Button>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>
              {step === 1 && "1. Location & Engineering Academics"}
              {step === 2 && "2. Technical Interests & Starting Skill"}
              {step === 3 && "3. Opportunity Preferences"}
            </CardTitle>
            <CardDescription>
              {step === 1 &&
                "Used to evaluate regional, branch, and academic-year eligibility cleanly."}
              {step === 2 &&
                "Powers explainable relevance ranking and skill-gap learning roadmaps."}
              {step === 3 &&
                "Shapes your personalised Opportunity Radar while keeping Explore accessible."}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {step === 1 && (
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label htmlFor="ob-country" className="text-sm font-medium">
                    Country of residence
                  </label>
                  <Input
                    id="ob-country"
                    value={country}
                    onChange={(e) => setCountry(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <label htmlFor="ob-state" className="text-sm font-medium">
                    State
                  </label>
                  <Input
                    id="ob-state"
                    value={state}
                    onChange={(e) => setState(e.target.value)}
                    placeholder="e.g. Karnataka"
                  />
                </div>
                <div className="space-y-1.5">
                  <label htmlFor="ob-city" className="text-sm font-medium">
                    City
                  </label>
                  <Input
                    id="ob-city"
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    placeholder="e.g. Bengaluru"
                  />
                </div>
                <div className="space-y-1.5">
                  <label htmlFor="ob-college" className="text-sm font-medium">
                    College / University
                  </label>
                  <Input
                    id="ob-college"
                    value={college}
                    onChange={(e) => setCollege(e.target.value)}
                    placeholder="Your college name"
                  />
                </div>
                <div className="space-y-1.5">
                  <label htmlFor="ob-branch" className="text-sm font-medium">
                    Engineering branch
                  </label>
                  <Select
                    id="ob-branch"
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
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <label htmlFor="ob-degree" className="text-sm font-medium">
                      Degree
                    </label>
                    <Input
                      id="ob-degree"
                      value={degree}
                      onChange={(e) => setDegree(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label htmlFor="ob-year" className="text-sm font-medium">
                      Year
                    </label>
                    <Select
                      id="ob-year"
                      value={academicYear}
                      onChange={(e) => setAcademicYear(e.target.value)}
                    >
                      <option value="1">Year 1</option>
                      <option value="2">Year 2</option>
                      <option value="3">Year 3</option>
                      <option value="4">Year 4</option>
                    </Select>
                  </div>
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="space-y-4">
                <div className="space-y-1.5">
                  <label htmlFor="ob-interests" className="text-sm font-medium">
                    Topics & interests (comma-separated)
                  </label>
                  <Input
                    id="ob-interests"
                    value={interests}
                    onChange={(e) => setInterests(e.target.value)}
                    placeholder="ai, backend, robotics, open_source"
                  />
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <label htmlFor="ob-skill" className="text-sm font-medium">
                      Primary skill
                    </label>
                    <Input
                      id="ob-skill"
                      value={skillName}
                      onChange={(e) => setSkillName(e.target.value)}
                      placeholder="Python, TypeScript, Embedded..."
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label htmlFor="ob-prof" className="text-sm font-medium">
                      Proficiency
                    </label>
                    <Select
                      id="ob-prof"
                      value={skillProf}
                      onChange={(e) =>
                        setSkillProf(
                          e.target.value as "beginner" | "intermediate" | "advanced"
                        )
                      }
                    >
                      <option value="beginner">Beginner</option>
                      <option value="intermediate">Intermediate</option>
                      <option value="advanced">Advanced</option>
                    </Select>
                  </div>
                </div>
                <div className="space-y-1.5">
                  <label htmlFor="ob-goals" className="text-sm font-medium">
                    Career goals (optional)
                  </label>
                  <Textarea
                    id="ob-goals"
                    value={careerGoals}
                    onChange={(e) => setCareerGoals(e.target.value)}
                    placeholder="e.g. Ship an open-source backend tool and land a summer systems internship."
                  />
                </div>
              </div>
            )}

            {step === 3 && (
              <div className="space-y-5">
                <div>
                  <p className="text-sm font-medium mb-2">Preferred categories</p>
                  <div className="flex flex-wrap gap-2">
                    {CATEGORIES.map((cat) => {
                      const active = selectedCategories.includes(cat);
                      return (
                        <button
                          key={cat}
                          type="button"
                          onClick={() =>
                            toggleItem(selectedCategories, cat, setSelectedCategories)
                          }
                          className={`rounded-full border px-3 py-1 text-xs font-medium capitalize transition-colors ${
                            active
                              ? "border-[var(--brand-primary)] bg-[var(--brand-soft)] text-[var(--brand-primary)]"
                              : "border-[var(--border-subtle)] bg-white text-[var(--ink-secondary)]"
                          }`}
                        >
                          {cat.replace("_", " ")}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <p className="text-sm font-medium mb-2">Preferred modes</p>
                  <div className="flex flex-wrap gap-2">
                    {["online", "hybrid", "in_person"].map((mode) => {
                      const active = selectedModes.includes(mode);
                      return (
                        <button
                          key={mode}
                          type="button"
                          onClick={() =>
                            toggleItem(selectedModes, mode, setSelectedModes)
                          }
                          className={`rounded-full border px-3 py-1 text-xs font-medium capitalize transition-colors ${
                            active
                              ? "border-[var(--brand-primary)] bg-[var(--brand-soft)] text-[var(--brand-primary)]"
                              : "border-[var(--border-subtle)] bg-white text-[var(--ink-secondary)]"
                          }`}
                        >
                          {mode.replace("_", " ")}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <label className="flex items-center gap-2 text-sm text-[var(--ink-primary)] cursor-pointer">
                  <input
                    type="checkbox"
                    checked={freeOnly}
                    onChange={(e) => setFreeOnly(e.target.checked)}
                    className="h-4 w-4 rounded border-slate-300"
                  />
                  Prefer free-entry opportunities when scoring relevance
                </label>
              </div>
            )}

            <div className="flex items-center justify-between pt-4 border-t border-[var(--border-subtle)]">
              <Button
                variant="outline"
                disabled={step === 1}
                onClick={() => setStep((s) => Math.max(1, s - 1))}
              >
                Back
              </Button>
              {step < 3 ? (
                <Button onClick={() => setStep((s) => s + 1)}>
                  Continue
                  <ArrowRight className="h-4 w-4" />
                </Button>
              ) : (
                <Button disabled={saving} onClick={() => handleFinish(false)}>
                  <CheckCircle2 className="h-4 w-4" />
                  {saving ? "Saving..." : "Complete onboarding"}
                </Button>
              )}
            </div>
          </CardContent>
        </Card>

        <p className="flex items-center justify-center gap-1.5 text-xs text-[var(--ink-muted)]">
          <Sparkles className="h-3.5 w-3.5 text-[var(--ai-accent)]" />
          Optional fields like age and nationality are kept blank unless you choose to add them.
        </p>
      </div>
    </div>
  );
}
