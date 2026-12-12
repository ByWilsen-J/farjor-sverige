"""
Viking Line — Timetable Scraper
================================
Hämtar avgångar via Viking Lines interna Protheus API.
API:et är odokumenterat men oautentiserat och publikt cacheat (max-age=180s).

Rutter som täcks:
  STO → HEL  (Stockholm → Helsingfors)
  HEL → STO  (Helsingfors → Stockholm)
  STO → TKU  (Stockholm → Åbo)
  TKU → STO  (Åbo → Stockholm)

Felhantering:
  - Varnar om API-svaret har oväntat schema (trolig API-förändring)
  - Varnar om fartygsnamn saknas i lookup-tabellen (ny båt)
  - Varnar om HTTP-fel uppstår

Se docs/research/viking_line_api_rediscovery_prompt.md om API:et slutar fungera.
"""

import base64
import json
import logging
import sys
import time
from datetime import date, datetime, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

import requests

# ── Konfiguration ──────────────────────────────────────────────────────────────

BASE_URL = "https://www.sales.vikingline.com/protheus-api/v1/ferry/eng/en"
SOURCE_DETAIL = "Viking Protheus ferry API"

SHIP_CODES = {
    "CI": "Viking Cinderella",
    "GA": "Gabriella",
    "GR": "Viking Grace",
    "GL": "Viking Glory",
    "XP": "Viking XPRS",
    "AB": "Amorella",
}

PORT_NAMES = {
    "STO": "Stockholm",
    "HEL": "Helsingfors",
    "TKU": "Åbo",
    "KAP": "Kapellskär",
    "MAR": "Mariehamn",
    "LAN": "Långnäs",
    "TAL": "Tallinn",
}

ROUTES = [
    ("STO", "HEL"),
    ("HEL", "STO"),
    ("STO", "TKU"),
    ("TKU", "STO"),
]

OPERATOR = "Viking Line"
# Officiella tidtabellssidor (samma data som API:t; länkas från sajten).
TIMETABLE_PAGES = {
    frozenset({"STO", "HEL"}): "https://www.sales.vikingline.com/timetable/stockholm-helsinki/",
    frozenset({"STO", "TKU"}): "https://www.sales.vikingline.com/timetable/stockholm-turku/",
}
# "OTHER" används av API:t för turer som inte går i ordinarie linjetrafik:
# julkryssningar, underhållsdagar och redan avgångna turer. Verifierat
# 2026-12-12 mot tidtabellssidornas "Planned changes in the timetable".
NON_REGULAR_AVAILABILITY = {"OTHER"}


class SailingBatch(list):
    """Lista med avgångar plus vilka rutt-dagar API:t faktiskt svarat för."""

    def __init__(self, rows=(), coverage=()):
        super().__init__(rows)
        self.coverage = list(coverage)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("viking_line")


# ── API-anrop ──────────────────────────────────────────────────────────────────

def build_params(search_date: str, dep: str, arr: str) -> str:
    payload = {
        "searchDate": search_date,
        "departurePort": dep,
        "arrivalPort": arr,
        "numberOfAdults": 1,
        "childrenAges": [],
        "vehicle": {"code": "NONE", "quantity": 1},
        "club": "NONE",
    }
    return base64.b64encode(
        json.dumps(payload, separators=(",", ":")).encode()
    ).decode()


def fetch_week(search_date: str, dep: str, arr: str) -> Optional[dict]:
    encoded = build_params(search_date, dep, arr)
    url = f"{BASE_URL}/search-ferry/week/{encoded}"
    try:
        r = requests.get(url, headers={"Accept": "application/json"}, timeout=15)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.HTTPError as e:
        log.error("HTTP-fel vid anrop till Viking Line API: %s — %s", url, e)
        log.error(">>> API:et kan ha forandrats. Se docs/research/viking_line_api_rediscovery_prompt.md")
        return None
    except requests.exceptions.RequestException as e:
        log.error("Natverksfel: %s", e)
        return None


# ── Schemavalidering ───────────────────────────────────────────────────────────

REQUIRED_JOURNEY_FIELDS = {
    "departurePort", "arrivalPort", "departureDate", "arrivalDate", "ship"
}
REQUIRED_DATE_FIELDS = {"localDateTime", "localTime", "timeZoneInfo"}


def validate_response(data: dict, route_label: str) -> bool:
    if "result" not in data or "dateHits" not in data.get("result", {}):
        log.warning(
            "SCHEMAVARNING [%s]: 'result.dateHits' saknas. "
            "API-strukturen kan ha forandrats. Se rediscovery-prompten.",
            route_label,
        )
        return False
    for date_hit in data["result"]["dateHits"]:
        for hit in date_hit.get("hits", []):
            oj = hit.get("booking", {}).get("outwardJourney", {})
            missing = REQUIRED_JOURNEY_FIELDS - set(oj.keys())
            if missing:
                log.warning(
                    "SCHEMAVARNING [%s]: Falt saknas i outwardJourney: %s. "
                    "API-strukturen kan ha forandrats.",
                    route_label, missing,
                )
                return False
            for date_field in ["departureDate", "arrivalDate"]:
                missing_df = REQUIRED_DATE_FIELDS - set(oj.get(date_field, {}).keys())
                if missing_df:
                    log.warning(
                        "SCHEMAVARNING [%s]: Falt saknas i %s: %s.",
                        route_label, date_field, missing_df,
                    )
                    return False
    return True


# ── Parsing ────────────────────────────────────────────────────────────────────

def resolve_ship(code: str, route_label: str) -> str:
    if code not in SHIP_CODES:
        log.warning(
            "OKAND FARTYGSKOD [%s]: '%s' — ny bat i trafik? Uppdatera SHIP_CODES.",
            route_label, code,
        )
        return f"Okant fartyg ({code})"
    return SHIP_CODES[code]


def extract_sailings(data: dict, dep: str, arr: str) -> list:
    route_label = f"{dep}->{arr}"
    if not validate_response(data, route_label):
        return []
    sailings = []
    for date_hit in data["result"]["dateHits"]:
        for hit in date_hit.get("hits", []):
            oj = hit["booking"]["outwardJourney"]
            ship_code = oj.get("ship", "?")
            sailings.append({
                "date":           date_hit["date"],
                "pol":            PORT_NAMES.get(oj["departurePort"], oj["departurePort"]),
                "pod":            PORT_NAMES.get(oj["arrivalPort"], oj["arrivalPort"]),
                "departure_time": oj["departureDate"]["localTime"],
                "departure_tz":   oj["departureDate"]["timeZoneInfo"],
                "arrival_date":   oj["arrivalDate"]["localDateTime"][:10],
                "arrival_time":   oj["arrivalDate"]["localTime"],
                "arrival_tz":     oj["arrivalDate"]["timeZoneInfo"],
                "ship_code":      ship_code,
                "ship_name":      resolve_ship(ship_code, route_label),
                "stops":          [PORT_NAMES.get(s["port"], s["port"])
                                   for s in oj.get("stops", [])],
                "availability":   hit.get("availability", "UNKNOWN"),
                "kalla":          BASE_URL,
                "source_label":   "Live-tidtabell",
                "source_detail":  SOURCE_DETAIL,
                "source_type":    "dynamic_schedule",
            })
    return sailings


# ── Huvudfunktion ──────────────────────────────────────────────────────────────

def fetch_all_routes(from_date=None):
    search_date = from_date or date.today().isoformat()
    results = {}
    for dep, arr in ROUTES:
        label = f"{dep}->{arr}"
        log.info("Hamtar %s fran %s...", label, search_date)
        data = fetch_week(search_date, dep, arr)
        if data is None:
            results[label] = []
            continue
        sailings = extract_sailings(data, dep, arr)
        log.info("  %d avganger hittade.", len(sailings))
        results[label] = sailings
    return results


PORT_TZ = {"STO": "Europe/Stockholm", "KAP": "Europe/Stockholm"}


def already_departed(s: dict, dep: str, now: datetime | None = None) -> bool:
    tz = ZoneInfo(PORT_TZ.get(dep, "Europe/Helsinki"))
    now = now or datetime.now(tz)
    try:
        departure = datetime.fromisoformat(f"{s['date']}T{s['departure_time'][:5]}").replace(tzinfo=tz)
    except (KeyError, ValueError):
        return False
    return departure <= now.astimezone(tz)


def to_update_rows(sailings: list, dep: str, arr: str, now: datetime | None = None) -> list[dict]:
    """Gör om API-rader till update_fartyg-format och tar bort icke-ordinarie turer."""
    rows = []
    for s in sailings:
        availability = str(s.get("availability") or "").upper()
        # Redan avgångna turer får också OTHER; de behålls så att dagens
        # lista inte tappar morgonens avgång.
        if availability in NON_REGULAR_AVAILABILITY and not already_departed(s, dep, now):
            continue
        rows.append({
            "date": s["date"],
            "avghamn": s["pol"],
            "ankhamn": s["pod"],
            "avgtid": s["departure_time"][:5],
            "anktid": (s.get("arrival_time") or "")[:5],
            "ankomstdatum": s.get("arrival_date", ""),
            "fartyg": s["ship_name"],
            "rederi": OPERATOR,
            "kalla": TIMETABLE_PAGES.get(frozenset({dep, arr}), BASE_URL),
            "source_label": "Live-tidtabell",
            "source_detail": SOURCE_DETAIL,
            "source_type": "dynamic_schedule",
            "status": "",
        })
    return rows


def coverage_periods(days: list[str], dep: str, arr: str) -> list[dict]:
    periods: list[dict] = []
    for ds in sorted(set(days)):
        day = date.fromisoformat(ds)
        if periods and date.fromisoformat(periods[-1]["date_to"]) + timedelta(days=1) == day:
            periods[-1]["date_to"] = ds
            continue
        periods.append({
            "date_from": ds,
            "date_to": ds,
            "rederi": OPERATOR,
            "avghamn": PORT_NAMES[dep],
            "ankhamn": PORT_NAMES[arr],
            "source_type": "dynamic_schedule",
            "source_detail": SOURCE_DETAIL,
        })
    return periods


def fetch_all(date_from: date | None = None, date_to: date | None = None) -> SailingBatch:
    """Hämtar alla fyra riktningar vecka för vecka.

    Varje datum i API:ts dateHits räknas som kontrollerat, även när det saknar
    avgångar (t.ex. underhåll), så att veckoschemat inte fyller i inställda dagar.
    """
    today = datetime.now(ZoneInfo("Europe/Stockholm")).date()
    start = max(date_from or today, today)
    end = date_to or (start + timedelta(days=92))
    result = SailingBatch()
    seen: set[tuple[str, str, str, str]] = set()
    for dep, arr in ROUTES:
        label = f"{dep}->{arr}"
        checked_days: list[str] = []
        current = start
        while current <= end:
            data = fetch_week(current.isoformat(), dep, arr)
            current += timedelta(days=7)
            if data is None or not validate_response(data, label):
                continue
            for hit in data["result"]["dateHits"]:
                ds = str(hit.get("date") or "")
                if start.isoformat() <= ds <= end.isoformat():
                    checked_days.append(ds)
            sailings = [s for s in extract_sailings(data, dep, arr) if start.isoformat() <= s["date"] <= end.isoformat()]
            for row in to_update_rows(sailings, dep, arr):
                key = (row["date"], row["avghamn"], row["ankhamn"], row["avgtid"])
                if key not in seen:
                    seen.add(key)
                    result.append(row)
            time.sleep(0.2)
        result.coverage.extend(coverage_periods(checked_days, dep, arr))
        log.info("Viking Line %s: %d dagar kontrollerade", label, len(set(checked_days)))
    return result


# ── CLI ────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from_date = sys.argv[1] if len(sys.argv) > 1 else None
    all_sailings = fetch_all_routes(from_date)
    for route, sailings in all_sailings.items():
        print(f"\n{'='*60}")
        print(f"  {route}  ({len(sailings)} avganger)")
        print(f"{'='*60}")
        for s in sailings:
            stops = f" via {', '.join(s['stops'])}" if s["stops"] else ""
            print(
                f"  {s['date']}  {s['departure_time']} -> {s['arrival_time']}"
                f"{stops}  |  {s['ship_name']}  |  {s['availability']}"
            )
