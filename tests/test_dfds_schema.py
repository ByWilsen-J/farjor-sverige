"""DFDS Karlshamn–Klaipėda: reservschema efter API:ts horisont (2026-12-16)."""
import unittest
from collections import Counter
from datetime import date

import update_fartyg as updater
from schedule_instances import make_schema_instance
from verified_schema_overrides import apply_verified_schema_overrides

OLD_ROW = {"id": 97, "kategori": "Passagerare", "rederi": "DFDS", "rutt": "Karlshamn–Klaipėda",
           "avghamn": "Karlshamn", "ankhamn": "Klaipėda", "veckodag": "Mån", "avgtid": "19:00",
           "anktid": "ca 08:00+1", "nasta_dag": True,
           "kalla": "https://assets.ctfassets.net/x/Schedule-KLJ-KAN-2026.pdf"}


class DfdsKlaipedaSchemaTests(unittest.TestCase):
    def rows(self, avghamn, ankhamn):
        schema = apply_verified_schema_overrides([dict(OLD_ROW)])
        return [r for r in schema if r["rederi"] == "DFDS" and (r["avghamn"], r["ankhamn"]) == (avghamn, ankhamn)]

    def test_old_daily_rows_are_replaced_by_weekday_pattern(self):
        out = self.rows("Karlshamn", "Klaipėda")
        self.assertEqual(len(out), 9)
        self.assertNotIn(("Mån", "19:00"), {(r["veckodag"], r["avgtid"]) for r in out})
        self.assertEqual(Counter(r["veckodag"] for r in out)["Ons"], 2)
        back = self.rows("Klaipėda", "Karlshamn")
        self.assertEqual(len(back), 9)
        self.assertNotIn("Fre", {r["veckodag"] for r in back})

    def test_rows_are_preliminary_and_instances_are_counted(self):
        row = self.rows("Karlshamn", "Klaipėda")[0]
        self.assertTrue(row["preliminar"])
        self.assertIn("Preliminär", row["anmarkning"])
        inst = make_schema_instance(row, date(2027, 2, 1))
        self.assertTrue(inst["preliminar"])
        self.assertFalse(inst["is_live"])
        counts = updater.mark_beyond_annual_timetables({"2027-02-01": [inst]})
        self.assertEqual(counts, {"DFDS": 1})


if __name__ == "__main__":
    unittest.main()
