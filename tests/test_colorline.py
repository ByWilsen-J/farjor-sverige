"""Color Line-datumkällan och normalisering av hamnnamn."""
import unittest
from datetime import date

import colorline_scraper as cl
import update_fartyg as uf
from route_registry import ACTIVE_BY_ROUTE, normalize_port, route_key_from_instance

ROUTE = cl.ROUTES[0]  # Strömstad -> Sandefjord


def payload(*sailings, from_code="SMD", to_code="SAD"):
    return {
        "date": "2026-12-31T00:00:00.000",
        "sailings": list(sailings),
        "fromPort": {"code": from_code, "name": "Strømstad"},
        "toPort": {"code": to_code, "name": "Sandefjord"},
        "maxDate": "2027-04-30T20:00:00.000",
    }


def sailing(dep, arr, status="SCHEDULED", ship="Color Hybrid"):
    return {"code": "X", "ship": {"name": ship}, "departureDate": dep, "arrivalDate": arr, "status": status}


class ColorLineParseTests(unittest.TestCase):
    def test_parses_departure_arrival_and_ship(self):
        rows = cl.parse_payload(payload(sailing("2026-12-31T23:30:00.000", "2027-01-01T02:00:00.000")), ROUTE)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row["date"], row["avgtid"], row["ankomstdatum"], row["anktid"]), ("2026-12-31", "23:30", "2027-01-01", "02:00"))
        self.assertEqual((row["avghamn"], row["ankhamn"], row["fartyg"], row["rederi"]), ("Strömstad", "Sandefjord", "Color Hybrid", "Color Line"))
        self.assertEqual(row["source_type"], "dynamic_schedule")
        self.assertEqual(row["source_detail"], cl.SOURCE_DETAIL)

    def test_cancelled_sailing_is_published_as_installd(self):
        rows = cl.parse_payload(payload(
            sailing("2026-12-31T13:30:00.000", "2026-12-31T16:00:00.000", status="CANCELLED"),
            sailing("2026-12-31T20:00:00.000", "2026-12-31T22:30:00.000"),
        ), ROUTE)
        self.assertEqual([(r["avgtid"], r["status"]) for r in rows], [("13:30", "Inställd"), ("20:00", "")])
        self.assertIn("inställd", rows[0]["traffic_comment"])

    def test_unknown_status_is_still_skipped(self):
        rows = cl.parse_payload(payload(
            sailing("2026-12-31T13:30:00.000", "2026-12-31T16:00:00.000", status="SOMETHING_ELSE"),
        ), ROUTE)
        self.assertEqual(rows, [])

    def test_empty_day_is_a_valid_answer(self):
        # Julafton: inga avgångar är ett giltigt svar, inte ett fel.
        self.assertEqual(cl.parse_payload(payload(), ROUTE), [])

    def test_unexpected_answer_is_rejected(self):
        self.assertIsNone(cl.parse_payload({"error": "x"}, ROUTE))
        self.assertIsNone(cl.parse_payload(payload(from_code="SAD", to_code="SMD"), ROUTE))

    def test_coverage_merges_consecutive_days_and_splits_gaps(self):
        days = [date(2026, 12, 23), date(2026, 12, 24), date(2026, 12, 25), date(2026, 12, 27)]
        periods = cl.coverage_periods(days, ROUTE)
        self.assertEqual([(p["date_from"], p["date_to"]) for p in periods],
                         [("2026-12-23", "2026-12-25"), ("2026-12-27", "2026-12-27")])
        self.assertTrue(all(p["source_detail"] == cl.SOURCE_DETAIL for p in periods))

    def test_color_line_is_active_but_not_required(self):
        route = ACTIVE_BY_ROUTE[("Color Line", "Strömstad", "Sandefjord")]
        self.assertFalse(route.required)
        self.assertEqual(route.source_detail, cl.SOURCE_DETAIL)


class PortNormalizationTests(unittest.TestCase):
    def test_gothenburg_terminals_become_goteborg(self):
        for name in ("Gothenburg", "Gothenburg Masthugget", "Gothenburg Majnabbe", " Gothenburg  Masthugget "):
            self.assertEqual(normalize_port(name), "Göteborg")
        self.assertEqual(normalize_port("Strømstad"), "Strömstad")
        self.assertEqual(normalize_port("Kiel"), "Kiel")

    def test_route_key_uses_normalized_ports(self):
        inst = {"rederi": "Stena Line", "avghamn": "Gothenburg Majnabbe", "ankhamn": "Kiel"}
        self.assertEqual(route_key_from_instance(inst), ("Stena Line", "Göteborg", "Kiel"))

    def test_duplicate_under_two_port_names_is_removed(self):
        base = {"rederi": "Stena Line", "datum": "2026-12-10", "ankhamn": "Frederikshavn", "avgtid": "09:00"}
        instances = {"2026-12-10": [
            dict(base, avghamn="Gothenburg Masthugget", source_priority=100, fartyg="Stena Danica"),
            dict(base, avghamn="Göteborg", source_priority=100, fartyg="Stena Danica", source_cached=True),
        ]}
        for rows in instances.values():
            uf.normalize_sailing_ports(rows)
        removed = uf.dedupe_instances(instances)
        self.assertEqual(removed, 1)
        kept = instances["2026-12-10"]
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["avghamn"], "Göteborg")
        self.assertFalse(kept[0].get("source_cached"))
        self.assertIn("|Göteborg|Frederikshavn|09:00", kept[0]["id"])


if __name__ == "__main__":
    unittest.main()
