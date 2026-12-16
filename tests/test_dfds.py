"""DFDS: dagar utan avgång inom API:ts horisont är dagar utan trafik (2026-12-16)."""
import unittest
from datetime import date
from unittest import mock

import dfds_scraper as dfds
import update_fartyg as updater


def api_row(ds, dep="19:00", arr_ds=None, arr="09:30", vessel="Luna Seaways"):
    return {"scheduledDeparture": f"{ds}T{dep}:00+01:00",
            "scheduledArrival": f"{arr_ds or ds}T{arr}:00+02:00", "vehicleName": vessel}


class DfdsCoverageTests(unittest.TestCase):
    def fetch(self, responses):
        def fake(pol, pod, start, end):
            return responses.get((pol, pod))
        with mock.patch.object(dfds, "fetch_route", side_effect=fake):
            return dfds.fetch_all(date(2026, 12, 20), date(2027, 3, 16))

    def test_coverage_runs_to_last_published_departure_per_route(self):
        batch = self.fetch({
            ("SEKAN", "LTKLJ"): [api_row("2026-12-23", "17:30", "2026-12-24", "09:00"),
                                 api_row("2026-12-28", "20:30", "2026-12-29", "11:30")],
            ("LTKLJ", "SEKAN"): [],
        })
        self.assertEqual(len(batch), 2)
        self.assertEqual(batch.coverage, [{
            "date_from": "2026-12-20", "date_to": "2026-12-28", "rederi": "DFDS",
            "avghamn": "Karlshamn", "ankhamn": "Klaipėda",
            "source_type": "dynamic_schedule", "source_detail": dfds.SOURCE_DETAIL,
        }])

    def test_christmas_days_inside_coverage_block_weekly_fallback(self):
        batch = self.fetch({("SEKAN", "LTKLJ"): [api_row("2026-12-23"), api_row("2026-12-28")]})
        days = updater.coverage_route_days(batch.coverage, date(2026, 12, 16), date(2027, 3, 16))
        self.assertIn(("2026-12-25", "DFDS", "Karlshamn", "Klaipėda"), days)
        self.assertNotIn(("2026-12-29", "DFDS", "Karlshamn", "Klaipėda"), days)


if __name__ == "__main__":
    unittest.main()
