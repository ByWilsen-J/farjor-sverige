"""Inställda avgångar ska ligga kvar i datan med status "Inställd" (beslut 2026-12-11)."""
import unittest
from datetime import date

import update_fartyg as updater
from schedule_instances import (
    CANCELLED_STATUS, build_base_instances, is_cancelled, make_dynamic_instance,
    merge_dynamic_sailings, normalize_status,
)
from test_schedule_refresh import ANCHOR, schema, sailing


class StatusNormalizationTests(unittest.TestCase):
    def test_operator_texts_become_installd(self):
        for raw in ("CANCELLED", "Cancelled", "canceled", "Inställd", "Aflyst", "Innstilt", "Stena-status: Cancelled"):
            self.assertEqual(normalize_status(raw), CANCELLED_STATUS, raw)

    def test_delay_becomes_forsenad_and_other_values_are_kept(self):
        self.assertEqual(normalize_status("Delayed"), "Försenad")
        self.assertEqual(normalize_status("DELAYED"), "Försenad")
        self.assertEqual(normalize_status("Arrived"), "Arrived")
        self.assertEqual(normalize_status("TALLIED"), "TALLIED")
        self.assertEqual(normalize_status("  "), "")
        self.assertFalse(is_cancelled({"status": "Arrived"}))


class CancelledPipelineTests(unittest.TestCase):
    def test_cancelled_live_row_replaces_weekly_row_and_keeps_status(self):
        data = {"schema": schema()}
        instances = build_base_instances(data, ANCHOR)
        rows = updater.collect_source(
            "Stena-like", lambda: [sailing(status="Cancelled", traffic_comment="Stena-status: Cancelled")],
            ANCHOR, ANCHOR, {},
        )
        self.assertEqual(len(rows), 1, "en inställd avgång är en giltig rad")
        merge_dynamic_sailings(instances, rows)
        day = [i for i in instances["2026-10-21"] if i["avgtid"] == "17:30"]
        self.assertEqual(len(day), 1, "veckoschemats rad får inte ligga kvar bredvid den inställda")
        self.assertEqual(day[0]["status"], CANCELLED_STATUS)
        self.assertTrue(is_cancelled(day[0]))
        self.assertIn("Cancelled", day[0]["anmarkning"])

    def test_status_survives_legacy_roundtrip(self):
        instance = make_dynamic_instance(sailing(status="CANCELLED"))
        _, legacy = updater.sync_legacy_fields_from_instances({"2026-10-21": [instance]})
        meta = next(iter(legacy["2026-10-21"].values()))
        self.assertEqual(meta["status"], CANCELLED_STATUS)
        retained = updater.legacy_dynamic_sailings(legacy)[0]
        self.assertEqual(make_dynamic_instance(retained)["status"], CANCELLED_STATUS)

    def test_dedupe_keeps_single_cancelled_row(self):
        row = make_dynamic_instance(sailing(status="Inställd"))
        instances = {"2026-10-21": [row, dict(row, source_cached=True)]}
        self.assertEqual(updater.dedupe_instances(instances), 1)
        self.assertEqual(instances["2026-10-21"][0]["status"], CANCELLED_STATUS)


if __name__ == "__main__":
    unittest.main()
