import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ttline_scraper as tt
import viking_line_scraper as vl
from route_registry import ACTIVE_BY_ROUTE, source_matches
from update_fartyg import coverage_route_days


def hit(day, dep, arr, ship, availability="AVAILABLE", stops=("MAR",)):
    return {"availability": availability, "booking": {"outwardJourney": {
        "departurePort": "STO", "arrivalPort": "HEL", "ship": ship,
        "departureDate": {"localDateTime": f"{day}T{dep}:00", "localTime": dep, "timeZoneInfo": "Europe/Stockholm"},
        "arrivalDate": {"localDateTime": f"{arr}", "localTime": arr[11:16], "timeZoneInfo": "Europe/Helsinki"},
        "stops": [{"port": p} for p in stops]}}}


class VikingTests(unittest.TestCase):
    def payload(self):
        return {"result": {"dateHits": [
            {"date": "2027-01-06", "hits": [hit("2027-01-06", "16:00", "2027-01-07T10:10:00", "CI")]},
            {"date": "2027-01-08", "hits": []},  # underhåll: inga avgångar
            {"date": "2026-12-25", "hits": [hit("2026-12-25", "04:00", "2026-12-25T19:30:00", "GR", "OTHER", ())]},
        ]}}

    def test_other_is_dropped_and_empty_days_are_covered(self):
        with mock.patch.object(vl, "fetch_week", return_value=self.payload()), \
             mock.patch.object(vl, "ROUTES", [("STO", "HEL")]), mock.patch.object(vl.time, "sleep"):
            batch = vl.fetch_all(date(2026, 12, 20), date(2027, 1, 10))
        self.assertEqual([(r["date"], r["avgtid"], r["anktid"], r["fartyg"]) for r in batch],
                         [("2027-01-06", "16:00", "10:10", "Viking Cinderella")])
        self.assertEqual(batch[0]["kalla"], "https://www.sales.vikingline.com/timetable/stockholm-helsinki/")
        self.assertEqual(batch[0]["status"], "")
        days = coverage_route_days(batch.coverage, date(2026, 12, 20), date(2027, 1, 10))
        self.assertIn(("2027-01-08", "Viking Line", "Stockholm", "Helsingfors"), days)

    def test_departed_other_today_is_kept(self):
        now = datetime(2026, 12, 12, 12, 0, tzinfo=ZoneInfo("Europe/Stockholm"))
        sailing = {"date": "2026-12-12", "pol": "Stockholm", "pod": "Åbo", "departure_time": "07:45",
                   "arrival_time": "19:50", "arrival_date": "2026-12-12", "ship_name": "Viking Grace",
                   "availability": "OTHER", "stops": []}
        rows = vl.to_update_rows([sailing], "STO", "TKU", now)
        self.assertEqual(len(rows), 1)
        self.assertEqual(vl.to_update_rows([dict(sailing, date="2026-12-13")], "STO", "TKU", now), [])

    def test_registry_uses_api_as_primary(self):
        route = ACTIVE_BY_ROUTE[("Viking Line", "Stockholm", "Helsingfors")]
        self.assertTrue(source_matches({"source_type": "dynamic_schedule", "source_detail": vl.SOURCE_DETAIL}, route))


class TTLineSnapshotTests(unittest.TestCase):
    def write(self, fetched_at):
        snap = {"url": tt.SNAPSHOT_URL, "fetched_at": fetched_at, "date_from": "2026-12-12", "date_to": "2027-01-31",
                "rows": [
                    {"date": "2026-12-23", "avghamn": "Trelleborg", "ankhamn": "Travemünde", "avgtid": "22:00",
                     "ankomstdatum": "2026-12-24", "anktid": "07:00", "fartyg": "Peter Pan"},
                    {"date": "2027-02-02", "avghamn": "Trelleborg", "ankhamn": "Travemünde", "avgtid": "09:30",
                     "ankomstdatum": "2027-02-02", "anktid": "19:30", "fartyg": "Nils Holgersson"},
                ]}
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(snap, handle)
        handle.close()
        return Path(handle.name)

    def test_snapshot_rows_match_primary_source_and_cover_empty_holidays(self):
        path = self.write(datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        batch = tt.load_snapshot(date(2026, 12, 20), date(2027, 3, 1), path)
        self.assertEqual([r["date"] for r in batch], ["2026-12-23"])  # utanför bildens period tas bort
        route = ACTIVE_BY_ROUTE[("TT-Line", "Trelleborg", "Travemünde")]
        self.assertTrue(source_matches(batch[0], route))
        self.assertIn("hämtad", batch[0]["source_label"])
        # Sparad ögonblicksbild ska inte märkas som live (granskning 2026-12-16).
        self.assertFalse(batch[0]["is_live"])
        from schedule_instances import make_dynamic_instance
        self.assertFalse(make_dynamic_instance(batch[0])["is_live"])
        days = coverage_route_days(batch.coverage, date(2026, 12, 20), date(2027, 3, 1))
        # Julafton saknar avgång i bilden och ska därför inte fyllas med veckoschema.
        self.assertIn(("2026-12-24", "TT-Line", "Trelleborg", "Travemünde"), days)
        self.assertNotIn(("2027-02-02", "TT-Line", "Trelleborg", "Travemünde"), days)

    def test_repository_snapshot_is_valid(self):
        snap = json.loads(tt.SNAPSHOT_PATH.read_text(encoding="utf-8"))
        self.assertGreater(len(snap["rows"]), 1000)
        for row in snap["rows"]:
            self.assertRegex(row["avgtid"], r"^\d{2}:\d{2}$")
            self.assertGreaterEqual(row["ankomstdatum"], row["date"])
            self.assertIn(("TT-Line", row["avghamn"], row["ankhamn"]), ACTIVE_BY_ROUTE)


if __name__ == "__main__":
    unittest.main()
