import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { OpportunityCard } from "@/components/opportunities/opportunity-card";
import { EligibilityPanel } from "@/components/opportunities/eligibility-panel";
import type { EligibilityReport, OpportunityListItem } from "@/lib/types";

describe("Opportunity components", () => {
  const sampleItem: OpportunityListItem = {
    id: "11111111-1111-1111-1111-111111111111",
    title: "Sample Northstar Global Buildathon",
    slug: "sample-northstar",
    summary: "Online buildathon with unknown country eligibility.",
    category: "hackathon",
    organiser: "Northstar Sample Lab",
    mode: "online",
    is_date_only: false,
    is_free: true,
    source_platform: "Sample Seed",
    is_demo_data: true,
    is_picked: false,
    verification_status: "sample",
    is_expired: false,
    tags: ["ai", "open_source"],
    skills: [],
    is_saved: false,
    eligibility_status: "uncertain",
    relevance_score: 78,
    urgency_label: "Due in 9d",
    reliability_label: "Sample listing (illustrative)",
    match_reasons: ["Matches your preferred category (hackathon)."],
  };

  it("displays Sample listing, Uncertain badge, and separate Relevance score", () => {
    render(<OpportunityCard item={sampleItem} />);
    expect(screen.getByText("Sample listing")).toBeInTheDocument();
    expect(screen.getByText("Uncertain")).toBeInTheDocument();
    expect(screen.getByText(/Relevance 78\/100/)).toBeInTheDocument();
  });

  it("renders EligibilityPanel unknown reasons and missing profile link", () => {
    const report: EligibilityReport = {
      opportunity_id: sampleItem.id,
      status: "uncertain",
      relevance_score: 78,
      urgency_label: "Due in 9d",
      reliability_label: "Sample listing (illustrative)",
      effort_hours: 10,
      passed_reasons: ["Enrolled student status matches student-only rule."],
      failed_reasons: [],
      unknown_reasons: ["Eligible country / jurisdiction is not specified by the source."],
      match_reasons: ["Matches your preferred category (hackathon)."],
      score_breakdown: {
        category_fit: 20,
        interests_and_topics: 14,
        skills_overlap: 15,
        mode_fit: 15,
        location_fit: 10,
        cost_and_stipend_fit: 4,
        beginner_fit: 0,
        total: 78,
        weights_note: "Weights note",
      },
      missing_profile_fields: ["age"],
      computed_at: new Date().toISOString(),
    };
    render(<EligibilityPanel report={report} />);
    expect(
      screen.getByText(/Eligible country \/ jurisdiction is not specified/)
    ).toBeInTheDocument();
    expect(screen.getByText("Update profile to resolve")).toBeInTheDocument();
  });
});
