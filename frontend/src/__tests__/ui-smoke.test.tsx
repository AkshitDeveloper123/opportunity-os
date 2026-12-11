import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { Badge } from "@/components/ui/badge";
import { formatCategory, formatDateDisplay, formatMode } from "@/lib/utils";

describe("OpportunityOS UI primitives and helpers", () => {
  it("formats categories, modes, and date-only timestamps honestly", () => {
    expect(formatCategory("hackathon")).toBe("Hackathon");
    expect(formatCategory("open_source")).toBe("Open Source");
    expect(formatMode("in_person")).toBe("In-person");
    expect(formatDateDisplay(null)).toBe("Not specified");
    expect(
      formatDateDisplay("2026-12-20T00:00:00Z", { isDateOnly: true })
    ).toContain("(date only)");
  });

  it("renders Sample listing badge clearly", () => {
    render(<Badge variant="sample">Sample listing</Badge>);
    expect(screen.getByText("Sample listing")).toBeInTheDocument();
  });
});
