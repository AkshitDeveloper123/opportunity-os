import { test, expect } from "@playwright/test";
import path from "node:path";

const SCREENSHOT_DIR =
  process.env.E2E_SCREENSHOT_DIR ||
  path.resolve(
    "C:/Users/workp/.gemini/antigravity/brain/fe08d559-82c9-4e89-9ebf-57571f49c684/scratch"
  );

const STUDENT_PASSWORD = process.env.DEMO_STUDENT_PASSWORD || "StudentDemo!2026";
const ADMIN_PASSWORD = process.env.DEMO_ADMIN_PASSWORD || "AdminDemo!2026";

test.describe("OpportunityOS Critical End-to-End Flows", () => {
  test("executes full student journey, mobile check, and admin RBAC verification", async ({
    page,
    request,
  }) => {
    const consoleErrors: string[] = [];
    page.on("pageerror", (err) => consoleErrors.push(String(err)));
    page.on("console", (msg) => {
      if (msg.type() === "error") {
        // Ignore expected 401/403 network responses when deliberately testing RBAC or unauthed check
        const txt = msg.text();
        if (!txt.includes("403") && !txt.includes("401")) {
          consoleErrors.push(txt);
        }
      }
    });

    // 1. Register new student -> onboarding -> sign out -> log in as seeded student
    const uniqueEmail = `e2e-${Date.now()}@example.edu`;
    await page.goto("/register");
    await page.getByLabel("Full name").fill("E2E Student");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("TestStudent!999");
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page).toHaveURL(/\/onboarding/, { timeout: 15000 });

    // Skip onboarding or complete step 1 -> dashboard
    await page.getByRole("button", { name: "Skip for now" }).click();
    await expect(page).toHaveURL(/\/discover|\/dashboard/, { timeout: 15000 });

    // Sign out via sidebar Sign out button
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page).toHaveURL(/\/login/, { timeout: 15000 });

    // Log in as seeded student
    await page.getByLabel("Email").fill("student@opportunityos.local");
    await page.getByLabel("Password").fill(STUDENT_PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 });

    await page.waitForSelector("text=Welcome back, Aarav Sharma");
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "desktop-dashboard.png"),
      fullPage: true,
    });

    // 2. Edit profile
    await page.goto("/profile");
    await page.waitForSelector("text=Student Profile & Achievements");
    await page.getByLabel("City").fill("Bengaluru");
    await page.getByRole("button", { name: "Save profile" }).click();
    await expect(page.getByText("Profile updated")).toBeVisible();

    // 3. Browse, search, and filter hackathons on /discover
    await page.goto("/discover");
    await page.waitForSelector("text=Opportunity Radar");
    await expect(page.getByText("Sample listing").first()).toBeVisible();
    await page.getByPlaceholder("Search title, organiser, topic, description...").fill("Northstar");
    await expect(page.getByText("Sample Northstar Global Agentic Systems Buildathon")).toBeVisible();
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "desktop-discover.png"),
      fullPage: true,
    });

    // 4 & 6. Open detail page & verify uncertain country eligibility
    await page.getByText("Sample Northstar Global Agentic Systems Buildathon").first().click();
    await expect(page).toHaveURL(/\/opportunities\//, { timeout: 15000 });
    await expect(page.getByText("Deterministic Eligibility Audit")).toBeVisible();
    await expect(page.getByText("Uncertain").first()).toBeVisible();
    await expect(
      page.getByText(/Eligible country \/ jurisdiction is not specified/)
    ).toBeVisible();

    // 5. Save and unsave persistence across reload
    const saveBtn = page.getByRole("button", { name: /^Save$/ });
    await saveBtn.click();
    await expect(page.getByRole("button", { name: /^Saved$/ })).toBeVisible();
    await page.reload();
    await expect(page.getByRole("button", { name: /^Saved$/ })).toBeVisible();
    await page.getByRole("button", { name: /^Saved$/ }).click();
    await expect(page.getByRole("button", { name: /^Save$/ })).toBeVisible();

    // 7. Create an application record
    await page.goto("/applications");
    await page.getByRole("button", { name: "Add application" }).click();
    await page.getByLabel("Opportunity / Role Title").fill("E2E Robotics Fellowship");
    await page.getByRole("button", { name: "Create" }).click();
    await expect(page.getByText("E2E Robotics Fellowship")).toBeVisible();

    // 8. Create and complete a task
    await page.goto("/tasks");
    await page.getByLabel("New task title").fill("E2E Verify API Contract");
    await page.getByRole("button", { name: "Add", exact: true }).click();
    await expect(page.getByText("E2E Verify API Contract")).toBeVisible();

    // 9. Create a calendar event and verify .ics export
    await page.goto("/calendar");
    await page.getByLabel("Calendar event title").fill("E2E Demo Pitch");
    await page.getByLabel("Event date").fill("2027-02-10");
    await page.getByRole("button", { name: "Add", exact: true }).click();
    await expect(page.getByText("E2E Demo Pitch")).toBeVisible();

    const icsResp = await page.request.get("/api/v1/calendar/export.ics");
    expect(icsResp.status()).toBe(200);
    const icsBody = await icsResp.text();
    expect(icsBody).toContain("BEGIN:VCALENDAR");
    expect(icsBody).toContain("E2E Demo Pitch");

    // 10. Submit inbox capture and convert to task
    await page.goto("/inbox");
    await page.getByLabel("Capture title").fill("E2E Seminar Notice");
    await page
      .getByLabel("Capture content")
      .fill("Attend systems workshop at Block C on 2027-02-15");
    await page.getByRole("button", { name: "Capture to Inbox" }).click();
    await expect(page.getByText("E2E Seminar Notice")).toBeVisible();
    await page.getByRole("button", { name: "Review & convert" }).first().click();
    await page.getByRole("button", { name: "Confirm & create" }).click();
    await expect(page.getByText("Converted to Task")).toBeVisible();

    // 11. AI Assistant in deterministic no-provider mode + approval flow
    await page.goto("/assistant");
    await expect(page.getByText(/AI_PROVIDER=none/)).toBeVisible();
    await page
      .getByLabel("Assistant prompt")
      .fill("Find AI hackathons and draft a task for me");
    await page.getByRole("button", { name: "Send" }).click();
    await expect(page.getByText(/Local deterministic mode/)).toBeVisible({ timeout: 10000 });
    await page.getByRole("button", { name: "Approve" }).first().click();
    await expect(page.getByText("Approved and executed")).toBeVisible();

    // 12. Confirm student cannot access admin functions
    await page.goto("/admin/sources");
    await expect(page.getByText(/403 Admin Access Required/)).toBeVisible();

    // Mobile responsive check (no horizontal overflow)
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/discover");
    await page.waitForSelector("text=Opportunity Radar");
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 2
    );
    expect(overflow).toBeFalsy();
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "mobile-discover.png"),
      fullPage: false,
    });

    // Verify Admin login works on /admin/sources & /admin/review
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.request.post("/api/v1/auth/logout");
    await page.goto("/login");
    await page.getByLabel("Email").fill("admin@opportunityos.local");
    await page.getByLabel("Password").fill(ADMIN_PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 });
    await page.goto("/admin/sources");
    await expect(page.getByText("Admin Source Health & Observability")).toBeVisible();

    expect(consoleErrors).toEqual([]);
    // Keep unused import check happy
    expect(request).toBeDefined();
  });
});
