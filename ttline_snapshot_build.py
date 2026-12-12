#!/usr/bin/env python3
"""Bygger data/ttline_snapshot.json från en export av TT-Lines livetidtabell.

Exporten görs i en vanlig webbläsare på ttline.com/en/freight/timetable/ med
skriptet i docs/ttline-snapshot.md (GitHub Actions får Cloudflare-utmaning).

    python3 ttline_snapshot_build.py export.json [--fetched-at 2026-12-12T08:30:00Z]
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"], 1)}
PORTS = {"Travemünde": "Travemünde", "Travemunde": "Travemünde", "Trelleborg": "Trelleborg",
         "Rostock": "Rostock", "Karlshamn": "Karlshamn", "Świnoujście": "Świnoujście",
         "Swinoujscie": "Świnoujście"}
OUT = Path(__file__).resolve().parent / "data" / "ttline_snapshot.json"


def parse_cell(cell: str, fetched: date) -> tuple[str, str]:
    """'12 December, 10:00' eller 'Old: … New: …' (planerad tid = Old)."""
    text = cell.strip()
    old = re.match(r"Old:\s*(.+?)\s+New:", text)
    if old:
        text = old.group(1)
    m = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+), (\d{1,2}):(\d{2})", text)
    if not m:
        raise ValueError(f"Okänt datumformat: {cell!r}")
    day, month_name, hour, minute = m.groups()
    month = MONTHS[month_name.lower()]
    candidate = date(fetched.year, month, int(day))
    if candidate < fetched - timedelta(days=60):
        candidate = date(fetched.year + 1, month, int(day))
    return candidate.isoformat(), f"{int(hour):02d}:{minute}"


def ship_name(cell: str) -> str:
    name = re.sub(r"\s*\[.*\]$", "", cell).strip()
    # "Kombi-Schiffe" är TT-Lines platshållare när fartyget inte är bestämt.
    return "" if name.lower().startswith("kombi") else name


def build(export: dict, fetched_at: datetime, date_from: date, date_to: date) -> dict:
    fetched = fetched_at.date()
    rows, seen = [], set()
    for items in export.values():
        for dep, arr, ship, route, *_ in items:
            dep_date, dep_time = parse_cell(dep, fetched)
            arr_date, arr_time = parse_cell(arr, fetched)
            left, right = (PORTS[p.strip()] for p in re.split(r"\s+-\s+", route))
            key = (dep_date, left, right, dep_time)
            if key in seen:
                continue
            seen.add(key)
            rows.append({"date": dep_date, "avghamn": left, "ankhamn": right, "avgtid": dep_time,
                         "ankomstdatum": arr_date, "anktid": arr_time, "fartyg": ship_name(ship)})
    rows.sort(key=lambda r: (r["avghamn"], r["ankhamn"], r["date"], r["avgtid"]))
    return {
        "source": "TT-Line Freight live timetable",
        "url": "https://www.ttline.com/en/freight/timetable/",
        "fetched_at": fetched_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "method": "Hämtad i vanlig webbläsare (Cloudflare nekar GitHub Actions). Samma anrop som sidans "
                  "sökformulär, alla nio riktningar, varannan dag; svaret täcker dagen före och efter.",
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("export")
    parser.add_argument("--fetched-at", default=None)
    parser.add_argument("--date-from", required=True)
    parser.add_argument("--date-to", required=True)
    args = parser.parse_args()
    fetched_at = (datetime.fromisoformat(args.fetched_at.replace("Z", "+00:00"))
                  if args.fetched_at else datetime.now(timezone.utc))
    export = json.loads(Path(args.export).read_text(encoding="utf-8"))
    snapshot = build(export, fetched_at, date.fromisoformat(args.date_from), date.fromisoformat(args.date_to))
    OUT.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(snapshot['rows'])} avgångar skrivna till {OUT}")


if __name__ == "__main__":
    main()
