from typing import Literal

ENGINEERING_BRANCHES = [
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
]

OPPORTUNITY_CATEGORIES = [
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
]

OPPORTUNITY_MODES = ["online", "in_person", "hybrid"]

ELIGIBILITY_STATUSES = ["eligible", "likely_eligible", "uncertain", "not_eligible"]

APPLICATION_STATUSES = [
    "discovered",
    "interested",
    "preparing",
    "applying",
    "submitted",
    "selected",
    "completed",
    "rejected",
    "withdrawn",
]

VerificationStatus = Literal[
    "verified",
    "pending_review",
    "unverified",
    "sample",
    "rejected",
    "expired",
]
