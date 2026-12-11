"""
Finnlines — Timetable Scraper
=============================
Primär källa (från 2026-12-08): Finnlines officiella ruttsidor (veckotidtabell i
HTML) kombinerade med de officiella sidorna "Timetable changes" (inställda
avgångar). Resultatet är datumrader med auktoritativ täckning, så att inställda
dagar inte fylls på från veckoschemat.

GraphQL-API:t (fetch_graphql_all) nekas sedan oktober 2026 med 403
(WAFForbiddenException) från GitHub Actions och används inte längre i flödet.
Det ligger kvar för felsökning.

Returnerar samma format som övriga skrapare:
  { date, avghamn, ankhamn, avgtid, fartyg, rederi }
"""

import logging
from datetime import date, timedelta
from typing import Optional

import requests

GRAPHQL_URL = "https://dm3xyy44wbeivgqmeymvmw22be.appsync-api.eu-central-1.amazonaws.com/graphql"
API_KEY = "da2-zvuktusyubbstlw7khps4vyeie"
SOURCE_DETAIL = "Finnlines GraphQL timetable API"
HEADERS = {
    "Content-Type": "application/json",
    "x-api-key": API_KEY,
}

PORT_NAMES = {
    "FINLI": "Naantali",
    "SEKPS": "Kapellskär",
    "DETRV": "Travemünde",
    "SEMMA": "Malmö",
}

SHIP_NAMES = {
    "FICO": "Finncanopus",
    "FISI": "Finnsirius",
    "FFEL": "Finnfellow",
    "FIPA": "Finnpartner",
    "FISW": "Finnswan",
    "FITR": "Finntrader",
    "FIST": "Finnstar",
    "FILA": "Finnlady",
    "FIMA": "Finnmaid",
}

RUTTER = [
    ("FINLI", "SEKPS"),
    ("SEKPS", "FINLI"),
    ("DETRV", "SEMMA"),
    ("SEMMA", "DETRV"),
]

SAILINGS_QUERY = """
query ListSailingsAvailability($query: SailingsQuery!) {
  listSailingsAvailability(query: $query) {
    ... on Sailing {
      departurePort
      arrivalPort
      departureDate
      departureTime
      arrivalDate
      arrivalTime
      shipName
      shipCode
    }
    ... on ApiError {
      __typename
    }
  }
}
"""

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("finnlines")


def parse_local_time(dt_str: str) -> tuple[str, str]:
    if not dt_str or len(dt_str) < 16:
        return "", ""
    return dt_str[:10], dt_str[11:16]


def normalize_ship(name: str, code: str = "") -> str:
    if code and code in SHIP_NAMES:
        return SHIP_NAMES[code]
    name = (name or "").strip()
    if name.isupper():
        return name.lower().capitalize()
    return name


def fetch_route(dep: str, arr: str, date_from: date, date_to: date) -> Optional[list]:
    days = max(1, (date_to - date_from).days + 1)
    payload = {
        "query": SAILINGS_QUERY,
        "variables": {
            "query": {
                "currency": "EUR",
                "departurePort": dep,
                "arrivalPort": arr,
                "startDate": date_from.isoformat(),
                "endDate": date_to.isoformat(),
                "numberOfDays": days,
                "numberOfDepartures": 80,
            }
        },
    }
    try:
        resp = requests.post(GRAPHQL_URL, headers=HEADERS, json=payload, timeout=25)
        resp.raise_for_status()
        payload = resp.json()
        if payload.get("errors"):
            log.warning("Finnlines API-fel %s→%s: %s", dep, arr, payload["errors"])
            return None
        result = (payload.get("data") or {}).get("listSailingsAvailability", [])
        if not isinstance(result, list):
            log.warning("Finnlines svarade med oväntat format för %s→%s", dep, arr)
            return None
        return result
    except requests.exceptions.RequestException as e:
        log.error("Finnlines API-fel (%s→%s): %s", dep, arr, e)
        return None


def fetch_graphql_all(date_from: date = None, date_to: date = None) -> list[dict]:
    if date_from is None:
        date_from = date.today()
    if date_to is None:
        date_to = date_from + timedelta(days=14)

    all_sailings = []
    for dep, arr in RUTTER:
        log.info("Hämtar Finnlines %s→%s (%s – %s)…", dep, arr, date_from, date_to)
        data = fetch_route(dep, arr, date_from, date_to)
        if data is None:
            continue
        for sailing in data:
            ds = sailing.get("departureDate", "")
            avgtid = (sailing.get("departureTime", "") or "")[:5]
            ankdatum = sailing.get("arrivalDate", "") or ""
            anktid = (sailing.get("arrivalTime", "") or "")[:5]
            if not ds or not avgtid:
                continue
            fartyg = normalize_ship(sailing.get("shipName", ""), sailing.get("shipCode", ""))
            all_sailings.append({
                "date": ds,
                "avghamn": PORT_NAMES.get(dep, dep),
                "ankhamn": PORT_NAMES.get(arr, arr),
                "avgtid": avgtid,
                "ankomstdatum": ankdatum,
                "anktid": anktid,
                "fartyg": fartyg,
                "rederi": "Finnlines",
                "kalla": GRAPHQL_URL,
                "source_label": "Live-tidtabell",
                "source_detail": SOURCE_DETAIL,
                "source_type": "dynamic_schedule",
            })
        log.info("  %d avgångar.", len(data))
    return all_sailings




# ---------------------------------------------------------------------------
# Officiella ruttsidor + "Timetable changes" (primär källa från 2026-12-08)
# ---------------------------------------------------------------------------
import html as _html
import re as _re

WEB_SOURCE_DETAIL = "Finnlines route timetable with timetable changes"
WEB_SOURCE_LABEL = "Datumtabell"
USER_AGENT = "Mozilla/5.0 (compatible; farjor.axling.nu timetable check)"

# (ruttsida, sida med tidtabellsändringar, hamnar)
WEB_ROUTES = [
    (
        "https://www.finnlines.com/routes/naantali-kapellskar/",
        "https://www.finnlines.com/passengers/routes/timetable-changes-kapellskar-langnas-naantali-2/",
        ("Kapellskär", "Naantali"),
    ),
    (
        "https://www.finnlines.com/routes/malmo-travemunde/",
        "https://www.finnlines.com/passengers/routes/timetable-changes-travemunde-malmo-2/",
        ("Malmö", "Travemünde"),
    ),
]

_WEEKDAYS = {
    "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6,
    "mån": 0, "tis": 1, "ons": 2, "tor": 3, "fre": 4, "lör": 5, "sön": 6,
}
_PORTS = {
    "kapellskär": "Kapellskär", "naantali": "Naantali", "nådendal": "Naantali",
    "malmö": "Malmö", "travemünde": "Travemünde", "travemûnde": "Travemünde",
}
_TIME = r"(?:[01]\d|2[0-3]):[0-5]\d"
_DATE = r"\d{1,2}\.\d{1,2}\.\d{4}"


class SailingBatch(list):
    """Datumrader samt perioder där även tomma dagar är auktoritativa."""

    def __init__(self, rows=(), coverage=()):
        super().__init__(rows)
        self.coverage = list(coverage)


def _text(fragment: str) -> str:
    return _re.sub(r"\s+", " ", _html.unescape(_re.sub(r"<[^>]+>", " ", fragment))).strip()


def _cells(row_html: str) -> list[str]:
    return _re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row_html, flags=_re.S)


def _lines(cell_html: str) -> list[str]:
    return [_text(part) for part in _re.split(r"<br\s*/?>", cell_html) if _text(part)]


def _port(name: str) -> Optional[str]:
    key = _text(name).lower()
    for token, port in _PORTS.items():
        if token in key:
            return port
    return None


def _weekday(token: str) -> int:
    key = token.strip().lower()[:3]
    if key not in _WEEKDAYS:
        raise ValueError(f"okänd veckodag {token!r}")
    return _WEEKDAYS[key]


def _parse_date(value: str) -> date:
    d, m, y = (int(part) for part in value.split("."))
    return date(y, m, d)


def parse_route_tables(page_html: str) -> dict:
    """{(dep, arr): [{weekday, avgtid, anktid, arr_offset}]} från en ruttsida.

    Kastar ValueError om en tabell inte kan läsas fullständigt; en ofullständig
    tabell används aldrig som underlag för vilka avgångar som finns.
    """
    weekly: dict = {}
    for match in _re.finditer(r"<table.*?</table>", page_html, flags=_re.S):
        table = match.group(0)
        rows = _re.findall(r"<tr[^>]*>(.*?)</tr>", table, flags=_re.S)
        if len(rows) < 2:
            continue
        header = [_text(cell) for cell in _cells(rows[0])]
        dep = _port(header[0]) if header else None
        arr = next((_port(cell) for cell in header[1:] if _port(cell)), None)
        if not (dep and arr):
            headings = _re.findall(r"<h[1-6][^>]*>(.*?)</h[1-6]>", page_html[:match.start()], flags=_re.S)
            title = _text(headings[-1]) if headings else ""
            ports = [_port(part) for part in _re.split(r"[–-]", title)]
            if len(ports) != 2 or not all(ports):
                raise ValueError(f"kan inte avgöra riktning för tabell: {title!r}")
            dep, arr = ports
        entries = []
        for row in rows[1:]:
            cells = _cells(row)
            if len(cells) not in (4, 5):
                raise ValueError(f"oväntat antal kolumner ({len(cells)}) i {dep}–{arr}")
            day = _weekday(_text(cells[0]))
            dep_times = _lines(cells[1])
            arr_days = _lines(cells[-2])
            arr_times = _lines(cells[-1])
            if not dep_times or not (len(dep_times) == len(arr_days) == len(arr_times)):
                raise ValueError(f"ojämn rad för {dep}–{arr} veckodag {day}")
            for dep_time, arr_day, arr_time in zip(dep_times, arr_days, arr_times):
                if not (_re.fullmatch(_TIME, dep_time) and _re.fullmatch(_TIME, arr_time)):
                    raise ValueError(f"ogiltig tid {dep_time!r}/{arr_time!r} för {dep}–{arr}")
                entries.append({
                    "weekday": day, "avgtid": dep_time, "anktid": arr_time,
                    "arr_offset": (_weekday(arr_day) - day) % 7,
                })
        if len({e["weekday"] for e in entries}) != 7:
            raise ValueError(f"{dep}–{arr} saknar veckodagar")
        key = (dep, arr)
        canon = sorted(sorted(e.items()) for e in entries)
        if key in weekly and sorted(sorted(e.items()) for e in weekly[key]) != canon:
            raise ValueError(f"motstridiga tabeller för {dep}–{arr}")
        weekly[key] = entries
    return weekly


def _parse_days_filter(text: str) -> Optional[set]:
    """'on Sun–Fri' / 'on Saturdays' / 'on Sat' -> mängd veckodagar, None om saknas."""
    found = _re.search(r"\bon ([A-Za-z]{3})[a-z]*(?:\s*[–-]\s*([A-Za-z]{3})[a-z]*)?", text)
    if not found:
        return None
    first = _weekday(found.group(1))
    if not found.group(2):
        return {first}
    last = _weekday(found.group(2))
    days, current = set(), first
    while True:
        days.add(current)
        if current == last:
            return days
        current = (current + 1) % 7


def parse_changes(page_html: str) -> list:
    """Tolka inställda avgångar. Kastar ValueError för rader som inte kan klassas säkert."""
    rules = []
    for table in _re.findall(r"<table.*?</table>", page_html, flags=_re.S):
        rows = _re.findall(r"<tr[^>]*>(.*?)</tr>", table, flags=_re.S)
        if not rows:
            continue
        header = _cells(rows[0])
        dep = _port(header[0]) if header else None
        if not dep:
            raise ValueError("okänd avgångshamn i ändringstabell")
        for row in rows[1:]:
            cells = [_text(cell) for cell in _cells(row)]
            if not cells or not any(cells):
                continue
            dates = _re.findall(_DATE, cells[0])
            if len(dates) not in (1, 2):
                raise ValueError(f"okänt datum {cells[0]!r}")
            times = _re.findall(_TIME, cells[1]) if len(cells) > 1 else []
            info = cells[-1].lower()
            rule = {"dep": dep, "start": _parse_date(dates[0]), "end": _parse_date(dates[-1]),
                    "times": times, "days": None, "period": "all", "text": cells[-1]}
            if "no morning departure" in info:
                rule["period"] = "morning"
            elif "no evening departure" in info:
                rule["period"] = "evening"
            elif "no route departure" in info or "not available for regular bookings" in info:
                if not times:
                    raise ValueError(f"kryssning utan tid: {cells!r}")
            elif _re.match(r"no departures?\b", info):
                rule["days"] = _parse_days_filter(cells[-1])
            else:
                raise ValueError(f"okänd ändringstext {cells[-1]!r}")
            rules.append(rule)
    return rules


def _half(time_str: str) -> str:
    return "morning" if time_str < "12:00" else "evening"


def _apply_rules(sailings: list, rules: list) -> list:
    """Märk avgångar som träffas av en ändringsregel som inställda.

    Raderna behålls med status "Inställd" (beslut 2026-12-11) så att sidan kan
    visa dem överstrukna i stället för att de bara försvinner.
    """
    removed = {}
    for rule in rules:
        day = rule["start"]
        while day <= rule["end"]:
            if rule["days"] is None or day.weekday() in rule["days"]:
                todays = [i for i, s in enumerate(sailings)
                          if s["date"] == day.isoformat() and s["avghamn"] == rule["dep"]]
                scheduled = {sailings[i]["avgtid"] for i in todays}
                unmatched = set(rule["times"]) - scheduled
                for i in todays:
                    t = sailings[i]["avgtid"]
                    if rule["period"] in ("morning", "evening"):
                        hit = _half(t) == rule["period"]
                    elif rule["times"]:
                        # En angiven tid som inte finns i ordinarie tidtabell den dagen
                        # (t.ex. "10:45 or 22:45" en dag med 10:00) ställer in avgången
                        # under samma halva av dygnet.
                        hit = t in rule["times"] or any(_half(x) == _half(t) for x in unmatched)
                    else:
                        hit = True
                    if hit:
                        removed.setdefault(i, rule["text"])
            day += timedelta(days=1)
    for i, text in removed.items():
        sailings[i]["status"] = "Inställd"
        sailings[i]["traffic_comment"] = f"Finnlines tidtabellsändring: {text}".strip()
    return sailings


def _get(url: str) -> str:
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=(10, 25))
    response.raise_for_status()
    return response.text


def build_route_sailings(route_html: str, changes_html: str, ports: tuple, route_url: str,
                         date_from: date, date_to: date) -> SailingBatch:
    weekly = parse_route_tables(route_html)
    wanted = {ports, (ports[1], ports[0])}
    if not wanted <= set(weekly):
        raise ValueError(f"ruttsidan saknar riktning: {wanted - set(weekly)}")
    until = _re.search(r"available until\s*(" + _DATE + ")", _text(route_html), flags=_re.I)
    last = min(date_to, _parse_date(until.group(1))) if until else date_to
    rules = parse_changes(changes_html)
    sailings = []
    day = date_from
    while day <= last:
        for dep, arr in sorted(wanted):
            for entry in weekly[(dep, arr)]:
                if entry["weekday"] != day.weekday():
                    continue
                sailings.append({
                    "date": day.isoformat(), "avghamn": dep, "ankhamn": arr,
                    "avgtid": entry["avgtid"], "anktid": entry["anktid"],
                    "ankomstdatum": (day + timedelta(days=entry["arr_offset"])).isoformat(),
                    "fartyg": "", "rederi": "Finnlines", "kalla": route_url,
                    "source_label": WEB_SOURCE_LABEL, "source_detail": WEB_SOURCE_DETAIL,
                    "source_type": "date_table",
                })
        day += timedelta(days=1)
    coverage = [{
        "rederi": "Finnlines", "avghamn": dep, "ankhamn": arr,
        "date_from": date_from.isoformat(), "date_to": last.isoformat(),
        "source_type": "date_table", "source_detail": WEB_SOURCE_DETAIL,
    } for dep, arr in sorted(wanted)]
    return SailingBatch(_apply_rules(sailings, rules), coverage)


def fetch_all(date_from: date = None, date_to: date = None) -> list:
    if date_from is None:
        date_from = date.today()
    if date_to is None:
        date_to = date_from + timedelta(days=14)
    result = SailingBatch()
    for route_url, changes_url, ports in WEB_ROUTES:
        try:
            batch = build_route_sailings(_get(route_url), _get(changes_url), ports,
                                         route_url, date_from, date_to)
        except Exception as exc:  # en rutt som fallerar får inte stoppa de andra
            log.error("Finnlines %s–%s kunde inte läsas säkert: %s", ports[0], ports[1], exc)
            continue
        log.info("Finnlines %s–%s: %d datumrader.", ports[0], ports[1], len(batch))
        result.extend(batch)
        result.coverage.extend(batch.coverage)
    return result


if __name__ == "__main__":
    import sys
    from_d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    to_d = from_d + timedelta(days=7)
    for s in fetch_all(from_d, to_d):
        print(f"  {s['date']}  {s['avgtid']}  {s['avghamn']}→{s['ankhamn']}  {s['fartyg']}")
