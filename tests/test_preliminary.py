"""Avgångar bortom årets publicerade tidtabells-PDF märks som preliminära."""
import unittest

import update_fartyg


def row(kalla, source_type="weekly_schedule"):
    return {"rederi": "TT-Line", "avghamn": "Trelleborg", "ankhamn": "Travemünde",
            "avgtid": "10:00", "source_type": source_type, "kalla": kalla, "anmarkning": ""}


class PreliminaryTests(unittest.TestCase):
    def test_marks_only_later_years_and_weekly_rows(self):
        pdf = "https://www.ttline.com/globalassets/freight/images/pdf-timetable/standard-timetable-2026_tra.pdf"
        data = {
            "2026-12-31": [row(pdf)],
            "2027-01-01": [row(pdf), row(pdf, "date_table"), row("https://rostocktrelleborg.com/timetable/")],
        }
        counts = update_fartyg.mark_beyond_annual_timetables(data)
        self.assertEqual(counts, {"TT-Line": 1})
        self.assertFalse(data["2026-12-31"][0].get("preliminar"))
        self.assertTrue(data["2027-01-01"][0]["preliminar"])
        self.assertIn("Preliminär", data["2027-01-01"][0]["anmarkning"])
        self.assertFalse(data["2027-01-01"][1].get("preliminar"))
        self.assertFalse(data["2027-01-01"][2].get("preliminar"))


if __name__ == "__main__":
    unittest.main()
