"""
Stena Line Freight — Timetable Scraper
======================================
Hämtar avgångar och fartygsnamn från Stena Line Freights WordPress-AJAX.

Returnerar samma format som övriga skrapare:
  { date, avghamn, ankhamn, avgtid, fartyg, rederi }
"""

import html
import logging
import re
from collections import Counter
import time
from datetime import date, timedelta
from html.parser import HTMLParser
from typing import Optional

import requests

from route_registry import dense_coverage_period, normalize_port as registry_normalize_port

BASE_URL = "https://stenalinefreight.com"
TIMETABLE_URL = f"{BASE_URL}/timetable/"
AJAX_URL = f"{BASE_URL}/wp/wp-admin/admin-ajax.php"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124 Safari/537.36",
    "Content-Type": "application/x-www-form-urlencoded",
    "X-Requested-With": "XMLHttpRequest",
}
SOURCE_DETAIL = "Stena Freight LiveView"

ROUTES = {
    "GOFR": "Gothenburg – Frederikshavn",
    "GDKA": "Gdynia – Karlskrona",
    "NYVE": "Nynäshamn – Ventspils",
    "GOKI": "Gothenburg – Kiel",
    "TGRO": "Trelleborg – Rostock",
}

PORT_NAMES = {
    "Frederikshavn": "Frederikshavn",
    "Gothenburg": "Göteborg",
    "Göteborg": "Göteborg",
    "Kiel": "Kiel",
    "Gdynia": "Gdynia",
    "Karlskrona": "Karlskrona",
    "Nynäshamn": "Nynäshamn",
    "Trelleborg": "Trelleborg",
    "Rostock": "Rostock",
    "Ventspils": "Ventspils",
}

SHIP_NAMES = {
    "STENA DANICA": "Stena Danica",
    "STENA JUTLANDICA": "Stena Jutlandica",
    "STENA JUTLANDICA (C)": "Stena Jutlandica",
    "STENA EBBA": "Stena Ebba",
    "STENA ESTELLE": "Stena Estelle",
    "STENA SPIRIT": "Stena Spirit",
    "STENA BALTICA": "Stena Baltica",
    "STENA SCANDICA": "Stena Scandica",
    "STENA GERMANICA": "Stena Germanica",
    "STENA SCANDINAVICA": "Stena Scandinavica",
    "MECKLENBURG VORPOMMERN": "Mecklenburg-Vorpommern",
    "MECKLENBURG VORPOMMERN (C)": "Mecklenburg-Vorpommern",
    "SKAANE (C)": "Skåne",
    "SKAANE": "Skåne",
    "SKÅNE": "Skåne",
}

# Kända fartyg per rutt. Används bara för loggning, utom där rutten delas med
# ett annat rederi i Stena Freights lista (ROUTE_STRICT_SHIPS).
ROUTE_ALLOWED_SHIPS = {
    "GOFR": {"Stena Danica", "Stena Jutlandica"},
    "GDKA": {"Stena Ebba", "Stena Estelle", "Stena Spirit"},
    "NYVE": {"Stena Baltica", "Stena Scandica"},
    "GOKI": {"Stena Germanica", "Stena Scandinavica"},
    "TGRO": {"Mecklenburg-Vorpommern", "Skåne"},
}

# Trelleborg–Rostock: Stena Freight listar även TT-Lines avgångar, som redan
# publiceras från TT-Lines egen källa. Där filtreras på Stenas egna fartyg.
# Övriga rutter behåller avgången även när fartyget är nytt, ersättningsfartyg
# eller ännu inte satt (2026-12-16: allt efter 24/12 försvann annars).
ROUTE_STRICT_SHIPS = {"TGRO"}

class SailingBatch(list):
    """Lista med avgångar plus vilka rutt-dagar svaret gäller för."""

    def __init__(self, rows=(), coverage=()):
        super().__init__(rows)
        self.coverage = list(coverage)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("stena")


NO_SAILINGS_RE = re.compile(r"no\s+sailings?", re.I)


class StenaTimetableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows: list[dict] = []
        self.misaligned_dates: list[str] = []
        self.current_date = ""
        self.direction = ""
        self._target = None
        self._buf: list[str] = []
        self._cells: list[tuple[str, str]] = []

    def handle_starttag(self, tag, attrs):
        attrs_d = dict(attrs)
        cls = attrs_d.get("class", "")
        if tag == "h3":
            self._start("h3")
        elif "date" in cls:
            self._start("date")
        elif "Rtable-cell" in cls and "head" not in cls:
            self._start("cell")

    def handle_data(self, data):
        if self._target:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if not self._target:
            return
        if self._target == "h3" and tag == "h3":
            self.direction = self._text()
            self._target = None
        elif self._target == "date":
            self.current_date = self._text()
            self._target = None
        elif self._target == "cell":
            self._cells.append((self.current_date, self._text()))
            self._target = None

    def close(self):
        super().close()
        self._flush_cells()

    def _start(self, target: str):
        if target == "h3":
            self._flush_cells()
        self._target = target
        self._buf = []

    def _text(self) -> str:
        return " ".join(html.unescape("".join(self._buf)).split())

    def _flush_cells(self):
        # Varje avgång är fyra celler (avgång, ankomst, fartyg, status). En dag
        # utan avgångar har i stället en enda cell "No Sailings this day". Den
        # sköt tidigare alla följande celler ett steg, så att avgångstiden
        # hamnade i fel kolumn och allt efter första sådana dag (t.ex. 25/12)
        # föll bort. Cellerna delas därför upp per datum.
        groups: dict[str, list[str]] = {}
        for date_label, text in self._cells:
            groups.setdefault(date_label, []).append(text)
        for date_label, cells in groups.items():
            cells = [c for c in cells if not NO_SAILINGS_RE.search(c)]
            if len(cells) % 4:
                self.misaligned_dates.append(date_label)
                continue
            for i in range(0, len(cells), 4):
                dep_parts = cells[i].split()
                self.rows.append({
                    "direction": self.direction,
                    "date_label": date_label,
                    "dep": dep_parts[0] if dep_parts else "",
                    "arr": cells[i + 1],
                    "vessel": cells[i + 2],
                    "status": cells[i + 3],
                })
        self._cells = []


def normalize_port(port: str) -> str:
    # Stena anger numera terminal ("Gothenburg Masthugget"/"Majnabbe").
    return registry_normalize_port(PORT_NAMES.get(port.strip(), port.strip()))


def normalize_ship(name: str) -> str:
    name = " ".join((name or "").split())
    # Stena märker ibland fartyget med t.ex. "(C)"; det är samma fartyg.
    name = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()
    if name.upper() in {"", "-", "TBA", "TBN", "N/A"}:
        return ""
    return SHIP_NAMES.get(name.upper(), name.title() if name.isupper() else name)


def split_direction(direction: str) -> tuple[str, str]:
    parts = re.split(r"\s+[–-]\s+", direction, maxsplit=1)
    if len(parts) != 2:
        return "", ""
    return normalize_port(parts[0]), normalize_port(parts[1])


def parse_date_label(label: str) -> str:
    m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", label or "")
    return m.group(1) if m else ""


def parse_time_only(text: str) -> str:
    m = re.search(r"\b(\d{1,2}:\d{2})\b", text or "")
    return m.group(1).zfill(5) if m else ""


def infer_arrival_date(dep_date_iso: str, dep_time: str, arr_time: str) -> str:
    if not dep_date_iso or not dep_time or not arr_time:
        return dep_date_iso
    dep_match = re.search(r"\b(\d{1,2}):(\d{2})\b", dep_time)
    arr_match = re.search(r"\b(\d{1,2}):(\d{2})\b", arr_time)
    if not dep_match or not arr_match:
        return dep_date_iso
    dep_minutes = int(dep_match.group(1)) * 60 + int(dep_match.group(2))
    arr_minutes = int(arr_match.group(1)) * 60 + int(arr_match.group(2))
    if arr_minutes < dep_minutes:
        return (date.fromisoformat(dep_date_iso) + timedelta(days=1)).isoformat()
    return dep_date_iso


def build_traffic_comment(status: str) -> str:
    value = " ".join((status or "").split())
    if not value:
        return ""
    if re.search(r"^(on time|scheduled|planerad)$", value, re.I):
        return ""
    return f"Stena-status: {value}"


def get_nonce() -> Optional[str]:
    try:
        resp = requests.get(TIMETABLE_URL, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        match = re.search(r'"security"\s*:\s*"([^"]{8,12})"', resp.text)
        return match.group(1) if match else None
    except requests.exceptions.RequestException as e:
        log.error("Kunde inte hämta Stena nonce: %s", e)
        return None


def fetch_route(route_code: str, date_from: date, date_to: date, nonce: str) -> Optional[str]:
    payload = {
        "action": "timetable",
        "data[from]": date_from.isoformat(),
        "data[to]": date_to.isoformat(),
        "data[routeCode]": route_code,
        "security": nonce,
    }
    try:
        resp = requests.post(AJAX_URL, data=payload, headers=HEADERS, timeout=25)
        resp.raise_for_status()
        result = resp.json()
        if not result.get("success"):
            log.warning("Stena API-fel %s: %s", route_code, result)
            return None
        return result.get("data", {}).get("content", "")
    except requests.exceptions.RequestException as e:
        log.error("Stena API-fel (%s): %s", route_code, e)
        return None


def parse_timetable(html_text: str) -> list[dict]:
    parser = StenaTimetableParser()
    parser.feed(html_text or "")
    parser.close()
    if parser.misaligned_dates:
        log.warning("Stena: oväntat antal celler, dagar hoppas över: %s", parser.misaligned_dates[:10])
    return parser.rows


def fetch_all(date_from: date = None, date_to: date = None) -> list[dict]:
    if date_from is None:
        date_from = date.today()
    if date_to is None:
        date_to = date_from + timedelta(days=14)

    nonce = get_nonce()
    if not nonce:
        log.error("Ingen Stena nonce hittades.")
        return []

    all_sailings = SailingBatch()
    for route_code, route_name in ROUTES.items():
        log.info("Hämtar Stena %s (%s – %s)…", route_name, date_from, date_to)
        html_text = fetch_route(route_code, date_from, date_to, nonce)
        if not html_text:
            continue
        rows = parse_timetable(html_text)
        dropped: Counter = Counter()
        unknown_ships: Counter = Counter()
        kept_dates: list[str] = []
        days_by_direction: dict[tuple[str, str], list[str]] = {}
        for row in rows:
            ds = parse_date_label(row.get("date_label", ""))
            avghamn, ankhamn = split_direction(row.get("direction", ""))
            if not ds or not avghamn or not ankhamn or not re.fullmatch(r"\d{1,2}:\d{2}", row.get("dep") or ""):
                dropped["ofullständig rad"] += 1
                if dropped["ofullständig rad"] <= 3:
                    log.info("  Stena %s: ofullständig rad %r", route_code, row)
                continue
            anktid = parse_time_only(row.get("arr", ""))
            ankomstdatum = infer_arrival_date(ds, row["dep"], anktid)
            status = " ".join((row.get("status", "") or "").split())
            vessel = normalize_ship(row.get("vessel", ""))
            allowed_ships = ROUTE_ALLOWED_SHIPS.get(route_code)
            if allowed_ships and vessel not in allowed_ships:
                if route_code in ROUTE_STRICT_SHIPS:
                    dropped[f"annat rederis fartyg ({vessel or 'okänt'})"] += 1
                    continue
                unknown_ships[vessel or "(inget fartyg angivet)"] += 1
            kept_dates.append(ds)
            days_by_direction.setdefault((avghamn, ankhamn), []).append(ds)
            all_sailings.append({
                "date": ds,
                "avghamn": avghamn,
                "ankhamn": ankhamn,
                "avgtid": row["dep"],
                "ankomstdatum": ankomstdatum,
                "anktid": anktid,
                "fartyg": vessel,
                "rederi": "Stena Line",
                "kalla": TIMETABLE_URL,
                "source_label": "Live-tidtabell",
                "source_detail": SOURCE_DETAIL,
                "source_type": "dynamic_schedule",
                "status": status,
                "traffic_comment": build_traffic_comment(status),
            })
        # Inom svarets sammanhängande period är en dag utan avgång en dag utan
        # trafik, så veckoschemat får inte fylla i den. Därefter gäller reserven.
        for (avghamn, ankhamn), days in days_by_direction.items():
            period = dense_coverage_period(days, max(date_from, date.today()))
            if not period:
                continue
            all_sailings.coverage.append({
                "date_from": period[0],
                "date_to": period[1],
                "rederi": "Stena Line",
                "avghamn": avghamn,
                "ankhamn": ankhamn,
                "source_type": "dynamic_schedule",
                "source_detail": SOURCE_DETAIL,
            })
        log.info("  %d avgångar i svaret, %d behållna%s.", len(rows), len(kept_dates),
                 f" ({min(kept_dates)} – {max(kept_dates)})" if kept_dates else "")
        if dropped:
            log.info("  Stena %s bortfiltrerade: %s", route_code, dict(dropped))
        if unknown_ships:
            log.warning("Stena %s: fartyg utanför känd lista behålls: %s", route_code, dict(unknown_ships))
        time.sleep(1)
    return all_sailings


if __name__ == "__main__":
    import sys
    from_d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    to_d = from_d + timedelta(days=7)
    for s in fetch_all(from_d, to_d):
        print(f"  {s['date']}  {s['avgtid']}  {s['avghamn']}→{s['ankhamn']}  {s['fartyg']}")
