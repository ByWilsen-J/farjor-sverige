"""Stena Freight: avgångar får inte försvinna för att fartyget är nytt eller saknas (2026-12-16)."""
import unittest
from datetime import date
from unittest import mock

import stena_line_scraper as stena


class FakeDate(date):
    @classmethod
    def today(cls):
        return cls(2026, 12, 16)


def page(direction: str, rows: list[tuple]) -> str:
    parts = [f"<h3>{direction}</h3>"]
    current = None
    for row in rows:
        day, cells = row[0], row[1:]
        if day != current:
            parts.append(f'<div class="date">{day}</div>')
            current = day
        for value in cells:
            parts.append(f'<div class="Rtable-cell">{value}</div>')
    return "".join(parts)


class StenaShipTests(unittest.TestCase):
    def test_normalize_ship_strips_markers(self):
        self.assertEqual(stena.normalize_ship("STENA DANICA (C)"), "Stena Danica")
        self.assertEqual(stena.normalize_ship("SKAANE (C)"), "Skåne")
        self.assertEqual(stena.normalize_ship("TBA"), "")
        self.assertEqual(stena.normalize_ship("STENA VINGA"), "Stena Vinga")

    def run_fetch(self, code: str, html_text: str) -> list[dict]:
        with mock.patch.object(stena, "ROUTES", {code: "test"}), \
             mock.patch.object(stena, "get_nonce", return_value="abc"), \
             mock.patch.object(stena, "fetch_route", return_value=html_text), \
             mock.patch.object(stena.time, "sleep"), \
             mock.patch.object(stena, "date", FakeDate):
            return stena.fetch_all(date(2026, 12, 20), date(2027, 1, 10))

    def test_unknown_or_missing_ship_is_kept_on_own_routes(self):
        html_text = page("Gothenburg Masthugget – Frederikshavn", [
            ("2026-12-23", "09:00", "12:35", "STENA DANICA", ""),
            ("2026-12-28", "09:00", "12:35", "STENA DANICA (C)", ""),
            ("2027-01-05", "09:00", "12:35", "", ""),
            ("2027-01-06", "09:00", "12:35", "STENA VINGA", ""),
        ])
        rows = self.run_fetch("GOFR", html_text)
        self.assertEqual([r["date"] for r in rows], ["2026-12-23", "2026-12-28", "2027-01-05", "2027-01-06"])
        self.assertEqual([r["fartyg"] for r in rows], ["Stena Danica", "Stena Danica", "", "Stena Vinga"])
        self.assertEqual({(r["avghamn"], r["ankhamn"]) for r in rows}, {("Göteborg", "Frederikshavn")})

    def test_no_sailings_day_does_not_shift_following_days(self):
        # Stena visar "No Sailings this day" som en enda cell (25/12 2026).
        html_text = page("Gothenburg Masthugget – Frederikshavn", [
            ("THURSDAY 2026-12-24", "07:30", "11:05", "STENA JUTLANDICA", ""),
            ("FRIDAY 2026-12-25", "No Sailings this day"),
            ("SATURDAY 2026-12-26", "09:00", "12:35", "STENA DANICA", ""),
            ("SATURDAY 2026-12-26", "15:45", "19:20", "STENA JUTLANDICA", ""),
        ])
        rows = self.run_fetch("GOFR", html_text)
        self.assertEqual([(r["date"], r["avgtid"], r["anktid"], r["fartyg"]) for r in rows], [
            ("2026-12-24", "07:30", "11:05", "Stena Jutlandica"),
            ("2026-12-26", "09:00", "12:35", "Stena Danica"),
            ("2026-12-26", "15:45", "19:20", "Stena Jutlandica"),
        ])
        self.assertEqual([(c["date_from"], c["date_to"]) for c in rows.coverage], [("2026-12-20", "2026-12-26")])

    def test_trelleborg_rostock_still_excludes_ttline(self):
        html_text = page("Trelleborg – Rostock", [
            ("2026-12-23", "07:30", "13:15", "SKAANE (C)", ""),
            ("2026-12-23", "09:00", "15:00", "HUCKLEBERRY FINN", ""),
        ])
        rows = self.run_fetch("TGRO", html_text)
        self.assertEqual([r["fartyg"] for r in rows], ["Skåne"])


if __name__ == "__main__":
    unittest.main()
