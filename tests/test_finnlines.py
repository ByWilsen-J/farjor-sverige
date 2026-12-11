"""Finnlines: officiella ruttsidor + tidtabellsändringar som datumkälla."""
import unittest
from datetime import date

import finnlines_scraper as scraper

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def week_table(rows, header="<th>DEPARTURE</th><th>AT</th><th>ARRIVAL</th><th>AT</th>"):
    body = "".join(
        f"<tr><td>{day}</td><td>{'<br>'.join(dep)}</td><td>{'<br>'.join(arr_day)}</td><td>{'<br>'.join(arr)}</td></tr>"
        for day, dep, arr_day, arr in rows
    )
    return f"<table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table>"


def simple_week(dep_time, arr_time, next_day=False):
    rows = []
    for i, day in enumerate(DAYS):
        arr_day = DAYS[(i + 1) % 7] if next_day else day
        rows.append((day, [dep_time], [arr_day], [arr_time]))
    return rows


ROUTE_PAGE = (
    "<h2>Timetables Travemünde–Malmö</h2>" + week_table(simple_week("03:00", "11:45"))
    + "<h2>Timetables Malmö–Travemünde</h2>" + week_table(simple_week("22:00", "07:00", next_day=True))
)


def changes_page(rows, port="MALMÖ"):
    body = "".join(
        f"<tr><td>{d}</td><td>{t}</td><td></td><td></td><td>{info}</td></tr>" for d, t, info in rows
    )
    return f"<table><thead><tr><th>departure<br>{port}</th><th>at</th><th>arrival</th><th>at</th><th>info</th></tr></thead><tbody>{body}</tbody></table>"


def active(rows):
    return [r for r in rows if r.get("status") != "Inställd"]


def cancelled(rows):
    return [r for r in rows if r.get("status") == "Inställd"]


class FinnlinesWebTests(unittest.TestCase):
    def build(self, changes, start=date(2026, 12, 21), end=date(2026, 12, 27)):
        return scraper.build_route_sailings(
            ROUTE_PAGE, changes, ("Malmö", "Travemünde"), "url", start, end)

    def test_direction_from_heading_and_next_day_arrival(self):
        batch = self.build("")
        malmo = [r for r in batch if r["avghamn"] == "Malmö"]
        self.assertEqual(len(malmo), 7)
        self.assertEqual(malmo[0]["date"], "2026-12-21")
        self.assertEqual(malmo[0]["ankomstdatum"], "2026-12-22")
        self.assertEqual(malmo[0]["source_type"], "date_table")
        self.assertEqual({(c["avghamn"], c["ankhamn"]) for c in batch.coverage},
                         {("Malmö", "Travemünde"), ("Travemünde", "Malmö")})

    def test_single_day_cancellation_marks_all_that_day_and_keeps_coverage(self):
        batch = self.build(changes_page([("24.12.2026", "", "No departures.")]))
        dates = {r["date"] for r in active(batch) if r["avghamn"] == "Malmö"}
        self.assertNotIn("2026-12-24", dates)
        self.assertIn("2026-12-25", dates)
        stopped = cancelled(batch)
        self.assertEqual([(r["date"], r["avghamn"], r["avgtid"]) for r in stopped],
                         [("2026-12-24", "Malmö", "22:00")])
        self.assertIn("No departures.", stopped[0]["traffic_comment"])
        self.assertEqual({r["date"] for r in batch if r["avghamn"] == "Travemünde"},
                         {f"2026-12-{d}" for d in range(21, 28)})
        self.assertEqual(len(batch.coverage), 2)

    def test_range_with_weekday_filter_and_time(self):
        batch = self.build(changes_page([("21.12.2026–27.12.2026", "22:00", "No departures on Sun–Fri.")]))
        self.assertEqual([r["date"] for r in active(batch) if r["avghamn"] == "Malmö"], ["2026-12-26"])
        self.assertEqual(len(cancelled(batch)), 6)

    def test_morning_rule_only_hits_morning(self):
        page = changes_page([("21.12.2026–27.12.2026", "", "No morning departures.")], port="TRAVEMÜNDE")
        batch = self.build(page)
        self.assertFalse(active([r for r in batch if r["avghamn"] == "Travemünde"]))
        self.assertEqual(len(cancelled([r for r in batch if r["avghamn"] == "Travemünde"])), 7)
        self.assertEqual(len(active([r for r in batch if r["avghamn"] == "Malmö"])), 7)

    def test_unknown_change_text_refuses_route(self):
        with self.assertRaises(ValueError):
            self.build(changes_page([("24.12.2026", "", "Changed departure time.")]))

    def test_incomplete_week_table_refuses_route(self):
        broken = ROUTE_PAGE.replace("<tr><td>Sun</td>", "<tr><td>Xyz</td>", 1)
        with self.assertRaises(ValueError):
            scraper.parse_route_tables(broken)

    def test_failed_route_does_not_stop_others(self):
        calls = []

        def fake_get(url):
            calls.append(url)
            if "naantali" in url:
                raise scraper.requests.exceptions.HTTPError("403")
            return "" if "timetable-changes" in url else ROUTE_PAGE

        original = scraper._get
        scraper._get = fake_get
        try:
            batch = scraper.fetch_all(date(2026, 12, 21), date(2026, 12, 21))
        finally:
            scraper._get = original
        self.assertEqual({r["avghamn"] for r in batch}, {"Malmö", "Travemünde"})
        self.assertEqual(len(batch.coverage), 2)


if __name__ == "__main__":
    unittest.main()
