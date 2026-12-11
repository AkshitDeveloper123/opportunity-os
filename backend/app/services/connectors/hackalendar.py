from datetime import UTC, datetime
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.security import validate_public_http_url
from app.services.connectors.base import BaseConnector, ConnectorResult, NormalizedOpportunity

COUNTRY_NAMES = {
    "IN": "India",
    "FR": "France",
    "NL": "Netherlands",
    "DE": "Germany",
    "GB": "United Kingdom",
    "US": "United States",
    "ES": "Spain",
    "IT": "Italy",
    "CH": "Switzerland",
}


def _parse_hackalendar_dt(raw: str | None) -> tuple[datetime | None, bool]:
    if not raw or not isinstance(raw, str):
        return None, False
    cleaned = raw.strip()
    if len(cleaned) == 10 and cleaned[4] == "-" and cleaned[7] == "-":
        # Preserve calendar date-only semantics without inventing a timezone
        dt = datetime.fromisoformat(cleaned).replace(tzinfo=UTC)
        return dt, True
    try:
        dt = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC), False
    except ValueError:
        return None, False


def parse_hackalendar_payload(payload: dict[str, Any]) -> list[NormalizedOpportunity]:
    """Normalize Hackalendar /api/events JSON payload using documented fields."""
    events = payload.get("data") or []
    now = datetime.now(UTC)
    items: list[NormalizedOpportunity] = []

    for ev in events:
        if not isinstance(ev, dict) or not ev.get("id") or not ev.get("name"):
            continue
        start_dt, start_date_only = _parse_hackalendar_dt(ev.get("startAt"))
        end_dt, end_date_only = _parse_hackalendar_dt(ev.get("endAt"))
        deadline_dt, deadline_date_only = _parse_hackalendar_dt(ev.get("registrationDeadline"))

        tp = ev.get("temporalPrecision")
        is_date_only = start_date_only or end_date_only or deadline_date_only
        if isinstance(tp, dict) and tp.get("start") == "date":
            is_date_only = True

        mode = str(ev.get("mode") or "online").lower()
        if mode not in {"online", "in_person", "hybrid"}:
            mode = "online"

        country_code = ev.get("countryCode")
        country = (
            COUNTRY_NAMES.get(str(country_code).upper(), country_code)
            if country_code
            else None
        )
        city = ev.get("cityLabel") or ev.get("city")
        themes = [str(t).strip().lower() for t in (ev.get("themes") or []) if t]

        desc = str(ev.get("description") or "").strip()
        summary = (
            desc.splitlines()[0][:280]
            if desc
            else f"Hackathon listed via Hackalendar ({mode})."
        )

        source_url = ev.get("url")
        reg_url = ev.get("registrationUrl") or source_url
        if source_url and not validate_public_http_url(str(source_url))[0]:
            source_url = None
        if reg_url and not validate_public_http_url(str(reg_url))[0]:
            reg_url = source_url

        last_checked, _ = _parse_hackalendar_dt(ev.get("lastVerifiedAt"))
        prize = ev.get("prizePool")
        is_free = ev.get("isFree")
        fee_amount = None if is_free is not False else "Paid (check organiser registration)"

        # Never invent open_to_all_countries from missing data
        elig_countries = [country] if country and mode == "in_person" else None

        items.append(
            NormalizedOpportunity(
                external_id=str(ev["id"]),
                source_key="hackalendar",
                source_platform="Hackalendar",
                title=str(ev["name"]).strip()[:240],
                summary=summary,
                description=desc or summary,
                category="hackathon",
                organiser=str(ev.get("organizer") or "Organiser on Hackalendar").strip()[:180],
                mode=mode,
                country=country,
                country_code=str(country_code) if country_code else None,
                city=str(city) if city else None,
                venue=str(ev["venue"]) if ev.get("venue") else None,
                application_deadline_at=deadline_dt,
                event_start_at=start_dt,
                event_end_at=end_dt,
                timezone=ev.get("timezone"),
                is_date_only=is_date_only,
                temporal_precision=tp if isinstance(tp, dict) else None,
                is_free=is_free if isinstance(is_free, bool) else None,
                fee_amount=fee_amount,
                prize_text=str(prize) if prize else None,
                official_source_url=source_url,
                registration_url=reg_url,
                is_picked=bool(ev.get("picked", False)),
                last_checked_at=last_checked or now,
                tags=themes,
                open_to_all_countries=None,
                eligible_countries=elig_countries,
                source_eligibility_text=(
                    f"Listed on Hackalendar ({mode.replace('_', ' ')}). "
                    "Verify participant eligibility on organiser registration page."
                ),
                raw_payload=ev,
            )
        )
    return items


class HackalendarConnector(BaseConnector):
    source_key = "hackalendar"

    def __init__(self, api_url: str | None = None, max_pages: int = 5):
        settings = get_settings()
        self.api_url = api_url or settings.hackalendar_api_url
        self.max_pages = max_pages

    def fetch_records(self) -> ConnectorResult:
        all_records: list[NormalizedOpportunity] = []
        offset = 0
        pages = 0

        with httpx.Client(timeout=15.0) as client:
            while pages < self.max_pages:
                resp = client.get(
                    self.api_url,
                    params={"limit": 100, "offset": offset},
                    headers={"Accept": "application/json"},
                )
                resp.raise_for_status()
                payload = resp.json()
                all_records.extend(parse_hackalendar_payload(payload))
                meta = payload.get("meta") or {}
                pages += 1
                if not meta.get("hasMore") or meta.get("nextOffset") is None:
                    break
                offset = int(meta["nextOffset"])

        return ConnectorResult(
            records=all_records,
            rate_limit_info="Public feed synced cleanly",
        )
