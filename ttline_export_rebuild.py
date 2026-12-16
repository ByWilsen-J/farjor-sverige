#!/usr/bin/env python3
"""Återskapar ttline-export.json från den kompakta överföringen (se docs/ttline-snapshot.md).

Används när exporten hämtas i den inbyggda webbläsaren och förs över till molnmiljön i delar.

Format (UTF-8, radbrytning \\n):
    #TRA;TRE|Travemünde - Trelleborg      rubrik per riktning: nyckel|ruttnamn
    1216220012170700NH                     MMDDHHMM avgång, MMDDHHMM ankomst, fartygskod
    !XX=Fartygsnamn                        (valfritt) ny eller ändrad fartygskod

    python3 ttline_export_rebuild.py del1.txt del2.txt … --sha256 <summa> -o ttline-export.json

Delarna slås ihop i given ordning, utan något emellan. Med --sha256 stoppas skriptet om
summan inte stämmer. Okända fartygskoder och felaktiga rader stoppar skriptet.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

SHIPS = {"AK": "Akka", "HF": "Huckleberry Finn", "MP": "Marco Polo", "ND": "Nils Dacke",
         "NH": "Nils Holgersson", "PP": "Peter Pan", "RH": "Robin Hood", "TB": "Tinker Bell",
         "TS": "Tom Sawyer", "TT": "Kombi-Schiffe"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
ROUTES = {"TRA;TRE", "TRE;TRA", "ROS;TRE", "TRE;ROS", "SWI;TRE", "TRE;SWI", "TRA;KAR", "KAR;TRA", "ROS;KAR"}


def cell(s: str) -> str:
    month, day, hour, minute = int(s[0:2]), int(s[2:4]), int(s[4:6]), s[6:8]
    if not (1 <= month <= 12 and 1 <= day <= 31 and 0 <= hour <= 23 and 0 <= int(minute) <= 59):
        raise ValueError(s)
    return f"{day} {MONTHS[month - 1]}, {hour}:{minute}"


def rebuild(text: str) -> dict:
    ships, out, key, name = dict(SHIPS), {}, None, None
    for no, line in enumerate(text.split("\n"), 1):
        if not line:
            continue
        if line.startswith("!"):
            code, _, ship = line[1:].partition("=")
            ships[code.strip()] = ship.strip()
        elif line.startswith("#"):
            key, _, name = line[1:].partition("|")
            if key not in ROUTES or not name:
                sys.exit(f"Rad {no}: okänd rubrik {line!r}")
            out[key] = []
        else:
            if key is None or len(line) < 18 or not line[:16].isdigit():
                sys.exit(f"Rad {no}: felaktig rad {line!r}")
            code = line[16:]
            if code not in ships:
                sys.exit(f"Rad {no}: okänd fartygskod {code!r}. Lägg till '!{code}=Namn' och kör igen.")
            try:
                dep, arr = cell(line[0:8]), cell(line[8:16])
            except ValueError:
                sys.exit(f"Rad {no}: ogiltigt datum/tid {line!r}")
            out[key].append([dep, arr, f"{ships[code]} [{code}]", name, ""])
    missing = ROUTES - out.keys()
    if missing:
        sys.exit(f"Riktningar saknas: {', '.join(sorted(missing))}")
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("parts", nargs="+")
    parser.add_argument("--sha256", help="SHA-256 för hela den kompakta texten, från sidan")
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()
    data = b"".join(Path(p).read_bytes() for p in args.parts)
    digest = hashlib.sha256(data).hexdigest()
    if args.sha256 and digest != args.sha256.lower():
        sys.exit(f"SHA-256 stämmer inte: {digest} ≠ {args.sha256}")
    export = rebuild(data.decode("utf-8"))
    Path(args.output).write_text(json.dumps(export, ensure_ascii=False), encoding="utf-8")
    print(f"SHA-256 {digest}" + (" (stämmer)" if args.sha256 else " (inte kontrollerad)"))
    print(", ".join(f"{k}: {len(v)}" for k, v in export.items()))


if __name__ == "__main__":
    main()
