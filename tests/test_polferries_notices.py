"""Polferries driftmeddelanden om inställda avgångar (startsidans varningsruta)."""
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

import polferries_scraper as pf

TODAY = date(2026, 12, 11)

# Uppbyggd efter innehållet i varningsrutan på polferries.se/.com 2026-12-11.
NOTICE_EN = '''<html><body>
<div id="polferries-alert-1" class="alert alert-warning"><h3>Operational notice regarding cancelled departures</h3>
<p>Due to forecast adverse weather conditions, the following departures are cancelled:</p>
<p><strong>M/F Copernicus:</strong> 11.12.2026 from Karlshamn at 22:00</p>
<p><strong>M/F Wawel:</strong> 11.12.2026 from Nynashamn at 18:00, 12.12.2026 from Gdańsk at 18:00</p>
<ul><li>M/F Nova Star: 11.12.2026 from Gdańsk at 18:00; 12.12.2026 from Nynashamn at 18:00</li>
<li>M/F Skania: 11.12.2026 from Gdańsk at 21:00<br>13.12.2026 from Karlshamn at 17:30</li></ul>
<p>We apologise for the inconvenience.</p></div>
<div class="alert" id="polferries-alert-komunikat-2">From 1.11.2026 cash is not accepted in Nynäshamn.</div>
<div class="content"><p>Ystad 11.12.2026 22:45 special offer</p></div>
</body></html>'''

EXPECTED = [
    ("2026-12-11", "Karlshamn", "22:00"),
    ("2026-12-11", "Nynäshamn", "18:00"),
    ("2026-12-12", "Gdańsk", "18:00"),
    ("2026-12-11", "Gdańsk", "18:00"),
    ("2026-12-12", "Nynäshamn", "18:00"),
    ("2026-12-11", "Gdańsk", "21:00"),
    ("2026-12-13", "Karlshamn", "17:30"),
]


def row(ds, dep, arr, time):
    return {"date": ds, "avghamn": dep, "ankhamn": arr, "avgtid": time, "rederi": "Polferries (POLSCA)"}


class NoticeParseTests(unittest.TestCase):
    def test_english_notice(self):
        self.assertEqual(pf.parse_cancellation_notice(NOTICE_EN, TODAY), EXPECTED)

    def test_swedish_wording_dot_times_and_shared_port(self):
        page = '''<section class="polferries-alert"><b>Driftmeddelande om inställda avgångar</b><br>
        M/F Wawel 11.12 och 12.12 kl. 18.00 från Gdańsk är inställda.<br>
        Skania: från Karlshamn 13.12.2026 kl 17:30<br>
        Alla avgångar från Ystad 14.12.2026 är inställda</section>'''
        self.assertEqual(pf.parse_cancellation_notice(page, TODAY), [
            ("2026-12-11", "Gdańsk", "18:00"), ("2026-12-12", "Gdańsk", "18:00"),
            ("2026-12-13", "Karlshamn", "17:30"), ("2026-12-14", "Ystad", ""),
        ])

    def test_notices_without_cancellation_words_are_ignored(self):
        page = '<div class="alert">Bus line 866 will not run from 01.05.23. Terminal Norvik from 9.11.2026 at 10:00.</div>'
        self.assertEqual(pf.parse_cancellation_notice(page, TODAY), [])

    def test_text_outside_alert_boxes_is_ignored(self):
        self.assertEqual(pf.parse_cancellation_notice('<p>Cancelled: 11.12.2026 from Ystad at 22:45</p>', TODAY), [])

    def test_two_times_in_one_part_is_ambiguous_and_skipped(self):
        page = '<div class="alert">Cancelled: 11.12.2026 from Ystad at 13:00 or 22:45</div>'
        self.assertEqual(pf.parse_cancellation_notice(page, TODAY), [])

    def test_year_rollover_without_year(self):
        page = '<div class="alert">Cancelled: 2.1 from Gdańsk at 18:00</div>'
        self.assertEqual(pf.parse_cancellation_notice(page, TODAY), [("2027-01-02", "Gdańsk", "18:00")])


class ApplyTests(unittest.TestCase):
    def test_marks_only_existing_rows(self):
        rows = [row("2026-12-11", "Karlshamn", "Gdańsk", "22:00"),
                row("2026-12-11", "Gdańsk", "Karlshamn", "21:00"),
                row("2026-12-11", "Gdańsk", "Nynäshamn", "18:00"),
                row("2026-12-11", "Gdańsk", "Karlshamn", "06:30")]
        marked = pf.apply_cancellations(rows, EXPECTED + [("2026-12-20", "Ystad", "22:45")])
        self.assertEqual(marked, 3)
        self.assertEqual(len(rows), 4, "inga nya rader får skapas")
        self.assertEqual([r.get("status", "") for r in rows], ["Inställd", "Inställd", "Inställd", ""])
        self.assertEqual(rows[0]["traffic_comment"], pf.NOTICE_COMMENT)

    def test_whole_day_notice_marks_all_departures_from_port(self):
        rows = [row("2026-12-14", "Ystad", "Świnoujście", "13:00"), row("2026-12-14", "Ystad", "Świnoujście", "22:45"),
                row("2026-12-14", "Świnoujście", "Ystad", "10:30")]
        self.assertEqual(pf.apply_cancellations(rows, [("2026-12-14", "Ystad", "")]), 2)
        self.assertEqual(rows[2].get("status", ""), "")

    def test_fetch_all_marks_rows_and_survives_notice_failure(self):
        rows = pf.SailingBatch([row("2026-12-11", "Karlshamn", "Gdańsk", "22:00")], [{"date_from": "2026-12-01"}])
        with patch.object(pf, "_fetch_timetable", side_effect=[rows, pf.SailingBatch(), pf.SailingBatch(), pf.SailingBatch()]), \
             patch.object(pf, "fetch_cancellation_notices", return_value=EXPECTED):
            batch = pf.fetch_all()
        self.assertEqual(batch[0]["status"], "Inställd")
        self.assertEqual(batch.coverage, [{"date_from": "2026-12-01"}])

        def fail(*a, **k):
            raise pf.requests.ConnectionError("nere")
        with patch.object(pf.requests, "get", side_effect=fail):
            self.assertEqual(pf.fetch_cancellation_notices(TODAY), [])

    def test_fetch_notices_reads_both_sites(self):
        response = SimpleNamespace(text=NOTICE_EN, raise_for_status=lambda: None)
        with patch.object(pf.requests, "get", return_value=response) as get:
            self.assertEqual(pf.fetch_cancellation_notices(TODAY), EXPECTED)
        self.assertEqual(get.call_count, len(pf.NOTICE_URLS))


if __name__ == "__main__":
    unittest.main()
