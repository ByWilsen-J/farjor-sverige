"""
Color Line — officiell datumtidtabell för Strömstad ↔ Sandefjord
================================================================
colorline.se/tidtabeller visar dagens avgångar genom att anropa ett öppet
API på colorline.com. Samma API svarar för valfritt datum fram till
`maxDate` (i dec 2026: 2027-04-30) och visar även helgdagsavvikelser,
t.ex. inga avgångar 24/12 och en avgång per riktning 25/12.

Verifierat 2026-12-08 mot sidans egen tidtabell (Color Hybrid,
Strömstad 13:30/20:00, Sandefjord 10:00/17:00, överfart 2 h 30 min).

Norge och Sverige har samma tidszon, så tiderna används som de är.
Inställda avgångar (status CANCELLED) publiceras med status "Inställd" så att
sidan kan visa dem överstrukna (beslut 2026-12-11). Andra okända statusvärden
publiceras inte. Dagen räknas som kontrollerad så att inga gamla rader ligger kvar.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests

API_URL = "https://www.colorline.com/api/sailings/timetables"
PUBLIC_URL = "https://www.colorline.se/tidtabeller"
SOURCE_DETAIL = "Color Line sailings timetable API"
OPERATOR = "Color Line"
MAX_WORKERS = 4

ROUTES = [
    {"from": "SMD", "to": "SAD", "avghamn": "Strömstad", "ankhamn": "Sandefjord"},
    {"from": "SAD", "to": "SMD", "avghamn": "Sandefjord", "ankhamn": "Strömstad"},
]

ACTIVE_STATUSES = {"SCHEDULED", "DELAYED", "ON_TIME", "DEPARTED", "ARRIVED", ""}

log = logging.getLogger("colorline")


class SailingBatch(list):
    """Lista med avgångar plus vilka rutt-dagar som faktiskt kontrollerats."""

    def __init__(self, rows=(), coverage=()):
        super().__init__(rows)
        self.coverage = list(coverage)


def _split(value: str) -> tuple[str, str]:
    text = str(value or "")
    if len(text) < 16:
        return "", ""
    return text[:10], text[11:16]


def parse_payload(payload: dict, route: dict) -> list[dict] | None:
    """Returnerar avgångar, eller None om svaret inte ser ut som väntat."""
    if not isinstance(payload, dict) or not isinstance(payload.get("sailings"), list):
        return None
    from_port = (payload.get("fromPort") or {}).get("code")
    to_port = (payload.get("toPort") or {}).get("code")
    if from_port and from_port != route["from"] or to_port and to_port != route["to"]:
        return None
    rows = []
    for sailing in payload["sailings"]:
        if not isinstance(sailing, dict):
            continue
        status = str(sailing.get("status") or "").upper()
        cancelled = "CANCEL" in status
        if status not in ACTIVE_STATUSES and not cancelled:
            log.warning("Color Line: okänd status %r för %s hoppas över", status, sailing.get("departureDate"))
            continue
        dep_date, dep_time = _split(sailing.get("departureDate"))
        arr_date, arr_time = _split(sailing.get("arrivalDate"))
        if not dep_date or not dep_time:
            continue
        ship = str(((sailing.get("ship") or {}).get("name")) or "").strip()
        rows.append({
            "date": dep_date,
            "avghamn": route["avghamn"],
            "ankhamn": route["ankhamn"],
            "avgtid": dep_time,
            "ankomstdatum": arr_date or dep_date,
            "anktid": arr_time,
            "fartyg": ship,
            "rederi": OPERATOR,
            "kalla": PUBLIC_URL,
            "source_label": "Live-tidtabell",
            "source_detail": SOURCE_DETAIL,
            "source_type": "dynamic_schedule",
            "status": "Inställd" if cancelled else ("" if status == "SCHEDULED" else status.title()),
            "traffic_comment": "Color Line: avgången är inställd." if cancelled else "",
            "is_exact": bool(ship),
        })
    return rows


def fetch_day(session: requests.Session, route: dict, day: date) -> tuple[date, list[dict] | None]:
    try:
        response = session.get(
            API_URL,
            params={"from": route["from"], "to": route["to"], "date": day.isoformat()},
            headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"},
            timeout=(10, 20),
        )
        response.raise_for_status()
        return day, parse_payload(response.json(), route)
    except (requests.exceptions.RequestException, ValueError) as exc:
        log.warning("Color Line %s→%s %s: %s", route["from"], route["to"], day, exc)
        return day, None


def coverage_periods(ok_days: list[date], route: dict) -> list[dict]:
    """Slå ihop sammanhängande kontrollerade dagar till perioder."""
    periods: list[dict] = []
    for day in sorted(ok_days):
        if periods and date.fromisoformat(periods[-1]["date_to"]) + timedelta(days=1) == day:
            periods[-1]["date_to"] = day.isoformat()
            continue
        periods.append({
            "date_from": day.isoformat(),
            "date_to": day.isoformat(),
            "rederi": OPERATOR,
            "avghamn": route["avghamn"],
            "ankhamn": route["ankhamn"],
            "source_type": "dynamic_schedule",
            "source_detail": SOURCE_DETAIL,
        })
    return periods


def fetch_all(date_from: date | None = None, date_to: date | None = None) -> SailingBatch:
    today = datetime.now(ZoneInfo("Europe/Stockholm")).date()
    # Passerade dagar behåller senast publicerade rader; hämta från idag.
    start = max(date_from or today, today)
    end = date_to or (today + timedelta(days=92))
    if end < start:
        return SailingBatch()
    days = [start + timedelta(days=offset) for offset in range((end - start).days + 1)]
    result = SailingBatch()
    with requests.Session() as session, ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        for route in ROUTES:
            ok_days = []
            for day, rows in pool.map(lambda d: fetch_day(session, route, d), days):
                if rows is None:
                    continue
                ok_days.append(day)
                result.extend(rows)
            result.coverage.extend(coverage_periods(ok_days, route))
            log.info("Color Line %s→%s: %d av %d dagar kontrollerade", route["avghamn"], route["ankhamn"], len(ok_days), len(days))
    return result


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)-8s  %(message)s")
    today = date.today()
    batch = fetch_all(today, today + timedelta(days=3))
    for row in sorted(batch, key=lambda r: (r["date"], r["avgtid"])):
        print(f"{row['date']} {row['avgtid']}–{row['anktid']} {row['avghamn']}→{row['ankhamn']} {row['fartyg']} {row['status']}")
    print("coverage:", batch.coverage)
