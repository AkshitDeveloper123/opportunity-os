import re
from datetime import UTC, datetime
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.security import validate_public_http_url
from app.services.connectors.base import BaseConnector, ConnectorResult, NormalizedOpportunity

BRABBLE_TYPE_MAP = {
    "HACKATHON": "hackathon",
    "CASE STUDY": "competition",
    "CONTEST": "competition",
    "CODING": "competition",
    "INNOVATION": "hackathon",
    "DESIGN": "competition",
    "COMPETITION": "competition",
    "QUIZ": "competition",
}


def _parse_team(team_str: str | None) -> tuple[int | None, int | None]:
    if not team_str:
        return None, None
    nums = [int(n) for n in re.findall(r"\d+", str(team_str))]
    if len(nums) == 1:
        return nums[0], nums[0]
    if len(nums) >= 2:
        return min(nums[0], nums[1]), max(nums[0], nums[1])
    return None, None


def _parse_mode(mode_raw: str | None) -> str:
    m = (mode_raw or "ONLINE").upper()
    if m == "OFFLINE":
        return "in_person"
    if m == "HYBRID":
        return "hybrid"
    return "online"


def parse_brabble_payload(payload: dict[str, Any]) -> list[NormalizedOpportunity]:
    """Normalize Brabble /api/listings response using documented fields."""
    listings = payload.get("listings") or []
    now = datetime.now(UTC)
    refreshed_raw = payload.get("refreshedAt")
    checked_at = now
    if isinstance(refreshed_raw, str):
        try:
            checked_at = datetime.fromisoformat(
                refreshed_raw.replace("Z", "+00:00")
            ).astimezone(UTC)
        except ValueError:
            pass

    items: list[NormalizedOpportunity] = []
    for row in listings:
        if not isinstance(row, dict) or not row.get("id") or not row.get("title"):
            continue
        title = str(row["title"]).strip()[:240]
        organiser = str(row.get("organiser") or "Organiser via Brabble").strip()[:180]
        raw_type = str(row.get("type") or "HACKATHON").upper()
        category = BRABBLE_TYPE_MAP.get(raw_type, "competition")
        mode = _parse_mode(row.get("mode"))
        city = row.get("city")
        kind = str(row.get("kind") or "competition").lower()

        deadline_dt = None
        start_dt = None
        if isinstance(row.get("deadline"), str):
            try:
                parsed_dt = datetime.fromisoformat(
                    row["deadline"].replace("Z", "+00:00")
                ).astimezone(UTC)
                if kind == "contest":
                    start_dt = parsed_dt
                else:
                    deadline_dt = parsed_dt
            except ValueError:
                pass

        prize_obj = row.get("prize") if isinstance(row.get("prize"), dict) else {}
        prize_label = prize_obj.get("label")
        prize_inr = prize_obj.get("inr")
        team_min, team_max = _parse_team(row.get("team"))

        fee_str = str(row.get("fee") or "").strip()
        is_free = None
        fee_amount = None
        if fee_str.lower() == "free":
            is_free = True
        elif fee_str:
            is_free = False
            fee_amount = fee_str

        reg_url = row.get("url")
        share_url = row.get("shareUrl") or reg_url
        if reg_url and not validate_public_http_url(str(reg_url))[0]:
            reg_url = None
        if share_url and not validate_public_http_url(str(share_url))[0]:
            share_url = reg_url

        elig_list = [str(e) for e in (row.get("eligibility") or []) if e]
        elig_text = "; ".join(elig_list) if elig_list else None

        # Only populate eligible_countries=['India'] when city or text explicitly confirms India
        elig_countries = None
        if city or (elig_text and "india" in elig_text.lower()):
            elig_countries = ["India"]

        platform_name = str(row.get("platform") or "Brabble").strip()
        items.append(
            NormalizedOpportunity(
                external_id=str(row["id"]),
                source_key="brabble",
                source_platform=f"Brabble ({platform_name})",
                title=title,
                summary=f"{raw_type.title()} on {platform_name} by {organiser}.",
                description=(
                    f"{title} hosted by {organiser} (via {platform_name} / Brabble). "
                    + (f"Eligibility notes: {elig_text}" if elig_text else "")
                ),
                category=category,
                organiser=organiser,
                mode=mode,
                country="India" if city else None,
                country_code="IN" if city else None,
                city=str(city) if city else None,
                application_deadline_at=deadline_dt,
                event_start_at=start_dt,
                timezone="Asia/Kolkata" if city else None,
                is_free=is_free,
                fee_amount=fee_amount,
                prize_text=str(prize_label) if prize_label else None,
                prize_inr=int(prize_inr) if isinstance(prize_inr, (int, float)) else None,
                team_size_min=team_min,
                team_size_max=team_max,
                official_source_url=share_url,
                registration_url=reg_url,
                last_checked_at=checked_at,
                tags=[category, platform_name.lower()],
                open_to_all_countries=None,
                eligible_countries=elig_countries,
                source_eligibility_text=elig_text,
                raw_payload=row,
            )
        )
    return items


class BrabbleConnector(BaseConnector):
    source_key = "brabble"

    def __init__(self, api_key: str | None = None, api_url: str | None = None):
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.brabble_api_key
        self.api_url = api_url or settings.brabble_api_url

    def fetch_records(self) -> ConnectorResult:
        if not self.api_key:
            raise RuntimeError("BRABBLE_API_KEY is not configured")

        with httpx.Client(timeout=15.0) as client:
            resp = client.get(
                self.api_url,
                params={"hub": "hackathons", "limit": 50},
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Accept": "application/json",
                },
            )
            resp.raise_for_status()
            remaining = resp.headers.get("x-ratelimit-remaining")
            limit = resp.headers.get("x-ratelimit-limit")
            rate_info = (
                f"Brabble quota remaining: {remaining}/{limit}"
                if remaining and limit
                else "Brabble 1,000 req/day quota active"
            )
            return ConnectorResult(
                records=parse_brabble_payload(resp.json()),
                rate_limit_info=rate_info,
            )
