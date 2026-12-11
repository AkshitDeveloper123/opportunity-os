import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const CATEGORY_LABELS: Record<string, string> = {
  hackathon: "Hackathon",
  internship: "Internship",
  competition: "Competition",
  workshop: "Workshop",
  conference: "Conference",
  research: "Research",
  fellowship: "Fellowship",
  scholarship: "Scholarship",
  open_source: "Open Source",
  other: "Other",
};

export const MODE_LABELS: Record<string, string> = {
  online: "Online",
  in_person: "In-person",
  hybrid: "Hybrid",
};

export const APPLICATION_STATUS_LABELS: Record<string, string> = {
  discovered: "Discovered",
  interested: "Interested",
  preparing: "Preparing",
  applying: "Applying",
  submitted: "Submitted",
  selected: "Selected / Participating",
  completed: "Completed",
  rejected: "Rejected",
  withdrawn: "Withdrawn",
};

export function formatCategory(category: string): string {
  return CATEGORY_LABELS[category] ?? category;
}

export function formatMode(mode: string): string {
  return MODE_LABELS[mode] ?? mode;
}

export function formatDateDisplay(
  iso: string | null | undefined,
  options?: { isDateOnly?: boolean; timezone?: string | null }
): string {
  if (!iso) return "Not specified";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return "Not specified";
  if (options?.isDateOnly) {
    return `${dt.toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
      timeZone: "UTC",
    })} (date only)`;
  }
  const tz = options?.timezone || "Asia/Kolkata";
  try {
    const formatted = dt.toLocaleString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      timeZone: tz,
    });
    return `${formatted} (${tz === "Asia/Kolkata" ? "IST" : tz})`;
  } catch {
    return dt.toLocaleString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  }
}
