from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from datetime import date
from typing import Iterable


SWEDISH_PORTS = {
    "Stockholm",
    "Nynäshamn",
    "Kapellskär",
    "Grisslehamn",
    "Göteborg",
    "Trelleborg",
    "Ystad",
    "Malmö",
    "Helsingborg",
    "Strömstad",
    "Karlskrona",
    "Karlshamn",
    "Oxelösund",
    "Umeå",
    "Gävle",
    "Varberg",
}


# Hamnnamn som källorna skriver olika. Göteborgs terminaler (Masthugget för
# Frederikshavn, Majnabbe för Kiel) visas som en hamn så att samma avgång inte
# publiceras två gånger under olika namn.
PORT_ALIASES = {
    "Gothenburg": "Göteborg",
    "Gothenburg Masthugget": "Göteborg",
    "Gothenburg Majnabbe": "Göteborg",
    "Göteborg Masthugget": "Göteborg",
    "Göteborg Majnabbe": "Göteborg",
    "Strømstad": "Strömstad",
    "Gent": "Ghent",
}


def normalize_port(value: object) -> str:
    text = " ".join(str(value or "").split())
    if text in PORT_ALIASES:
        return PORT_ALIASES[text]
    if text.lower().startswith("gothenburg"):
        return "Göteborg"
    return text


def normalize_operator(value: object) -> str:
    text = str(value or "").strip()
    if text == "DFDS (tidigare Tallink Silja)":
        return "DFDS"
    if text.lower() in {"polferries", "polferries (polsca)", "polsca", "unity line"}:
        return "Polferries (POLSCA)"
    return text


@dataclass(frozen=True)
class RouteSource:
    operator: str
    avghamn: str
    ankhamn: str
    source_type: str
    source_detail: str | None
    source_url: str
    note: str = ""
    required: bool = True

    @property
    def key(self) -> tuple[str, str, str]:
        return (normalize_operator(self.operator), self.avghamn, self.ankhamn)


@dataclass(frozen=True)
class RemovedRoute:
    operator: str
    avghamn: str
    ankhamn: str
    reason: str

    @property
    def key(self) -> tuple[str, str, str]:
        return (normalize_operator(self.operator), self.avghamn, self.ankhamn)


DFDS_API = ("dynamic_schedule", "DFDS timetable API", "https://www.dfds.com/api/timetable")
TALLINK_API = ("dynamic_schedule", "Tallink CMS timetable API", "https://cms-web-api-nx.tallink.com/api/seaweb/timetables")
VIKING_API = ("dynamic_schedule", "Viking Protheus ferry API", "https://www.sales.vikingline.com/protheus-api/v1/ferry/eng/en")
FINNLINES_API = ("dynamic_schedule", "Finnlines GraphQL timetable API", "https://dm3xyy44wbeivgqmeymvmw22be.appsync-api.eu-central-1.amazonaws.com/graphql")
# 2026-12-08: GraphQL nekas (403 WAF) från GitHub Actions. Officiella ruttsidor +
# sidorna med tidtabellsändringar ger datumrader inklusive inställda avgångar.
FINNLINES_WEB = ("date_table", "Finnlines route timetable with timetable changes", "https://www.finnlines.com/routes/")
STENA_API = ("dynamic_schedule", "Stena Freight LiveView", "https://stenalinefreight.com/timetable/")
TTLINE_API = ("dynamic_schedule", "TT-Line timetable endpoint", "https://www.ttline.com/en/timetables/")
POLSCA_GDANSK_NYNASHAMN = ("date_table", "Polferries Gdańsk-Nynäshamn timetable", "https://polferries.com/prices-i-timetable/ferries-to-sweden-timetable.html?code=gn")
POLSCA_YS_TIMETABLE = (
    "date_table",
    "Polferries Świnoujście-Ystad timetable",
    "https://polferries.com/prices-i-timetable/ferries-to-sweden-timetable.html?code=ys",
)
POLSCA_ST_TIMETABLE = (
    "date_table",
    "Polferries Świnoujście-Trelleborg timetable",
    "https://polferries.com/prices-i-timetable/ferries-to-sweden-timetable.html?code=st",
)
POLSCA_GDANSK_KARLSHAMN = (
    "date_table",
    "Polferries Gdańsk-Karlshamn timetable",
    "https://polferries.com/prices-i-timetable/ferries-to-sweden-timetable.html?code=gh",
)
MOLSLINJEN_BORNHOLM_API = ("dynamic_schedule", "Molslinjen AI schedule catalog", "https://new.api.molslinjen.dk/api/v1/ai/markup/data-catalog?language=da&line=2")
MOLSLINJEN_ORESUND_API = ("dynamic_schedule", "Molslinjen AI schedule catalog", "https://new.api.molslinjen.dk/api/v1/ai/markup/data-catalog?language=da&line=7")
SUNDBUSSERNE_WEEKLY = ("weekly_schedule", "Sundbusserne sejlplan 2026-03-20", "https://sundbusserne.dk/fartplan/")
# 2026-12-08: colorline.se/tidtabeller hämtar datumtidtabellen från detta
# öppna API (samma anrop som sidans egen tidtabellskomponent gör).
COLORLINE_API = ("dynamic_schedule", "Color Line sailings timetable API", "https://www.colorline.se/tidtabeller")


def one_way(operator: str, avghamn: str, ankhamn: str, source: tuple[str, str | None, str], note: str = "") -> RouteSource:
    source_type, source_detail, source_url = source
    return RouteSource(operator, avghamn, ankhamn, source_type, source_detail, source_url, note)


def two_way(operator: str, left: str, right: str, source: tuple[str, str | None, str], note: str = "") -> list[RouteSource]:
    return [
        one_way(operator, left, right, source, note),
        one_way(operator, right, left, source, note),
    ]


ACTIVE_ROUTES: tuple[RouteSource, ...] = (
    # Sverige-Finland / Åland
    *two_way("Wasaline", "Umeå", "Vasa", ("weekly_schedule", None, "https://www.wasaline.com/en/timetable/")),
    *two_way("Eckerö Linjen", "Eckerö", "Grisslehamn", ("weekly_schedule", None, "https://www.eckerolinjen.se/en/timetable")),
    # 2026-12-12: Protheus API återverifierat (200 från GitHub Actions, samma
    # tider och undantag som vikingline.se). Veckoschemat är reserv.
    *two_way("Viking Line", "Stockholm", "Helsingfors", VIKING_API, "Officiellt veckoschema (vikingline.se, 01.10.2026–21.06.2027) används som reserv om API:t inte svarar."),
    *two_way("Viking Line", "Stockholm", "Åbo", VIKING_API, "Officiellt veckoschema (vikingline.se, 01.09.2026–31.12.2027) används som reserv om API:t inte svarar."),
    *two_way("Tallink Silja", "Stockholm", "Helsingfors", TALLINK_API),
    *two_way("Tallink Silja", "Stockholm", "Åbo", TALLINK_API),
    *two_way("Tallink Silja", "Stockholm", "Tallinn", TALLINK_API),
    *two_way("Bornholmslinjen", "Ystad", "Rønne", MOLSLINJEN_BORNHOLM_API),

    # DFDS är primär källa för Klaipėda-linjerna mot Sverige för att undvika
    # dubbelpublicering av samma samtrafikerade avgångar via TT-Line.
    *two_way("DFDS", "Paldiski", "Kapellskär", DFDS_API),
    *two_way("DFDS", "Klaipėda", "Karlshamn", DFDS_API, "Samtrafik med TT-Line; DFDS API används som ensam publicerad källa."),
    *two_way("DFDS", "Klaipėda", "Trelleborg", DFDS_API, "Samtrafik med TT-Line; DFDS API används som ensam publicerad källa."),
    *two_way("DFDS", "Immingham", "Göteborg", DFDS_API),
    *two_way("DFDS", "Ghent", "Göteborg", DFDS_API),
    *two_way("DFDS", "Brevik", "Göteborg", DFDS_API),
    *two_way("DFDS", "Zeebrugge", "Göteborg", DFDS_API),

    # Finnlines
    *two_way("Finnlines", "Naantali", "Kapellskär", FINNLINES_WEB),
    *two_way("Finnlines", "Travemünde", "Malmö", FINNLINES_WEB),
    *two_way("Finnlines", "Świnoujście", "Malmö", ("weekly_schedule", None, "https://www.finnlines.com/sv/rutter/malmo-swinoujscie/")),

    # Stena Line
    *two_way("Stena Line", "Frederikshavn", "Göteborg", STENA_API),
    *two_way("Stena Line", "Kiel", "Göteborg", STENA_API),
    *two_way("Stena Line", "Gdynia", "Karlskrona", STENA_API),
    *two_way("Stena Line", "Rostock", "Trelleborg", STENA_API),
    *two_way("Stena Line", "Nynäshamn", "Ventspils", STENA_API),
    *two_way("Øresundslinjen", "Helsingør", "Helsingborg", MOLSLINJEN_ORESUND_API),
    *two_way("Sundbusserne", "Helsingør", "Helsingborg", SUNDBUSSERNE_WEEKLY),
    # Ingen veckofallback: saknas datumrader visas linjen som "Inte med i
    # listan" i översikten i stället för att gissade tider publiceras.
    *[replace(route, required=False) for route in two_way("Color Line", "Sandefjord", "Strömstad", COLORLINE_API)],

    # TT-Line. Klaipėda-linjerna hanteras via DFDS ovan för att inte dubbla
    # samma samtrafikerade avgångar.
    *two_way("TT-Line", "Travemünde", "Trelleborg", TTLINE_API),
    *two_way("TT-Line", "Rostock", "Trelleborg", TTLINE_API),
    *two_way("TT-Line", "Świnoujście", "Trelleborg", TTLINE_API),
    *two_way("TT-Line", "Travemünde", "Karlshamn", TTLINE_API),
    one_way(
        "TT-Line",
        "Rostock",
        "Karlshamn",
        ("weekly_schedule", None, "https://www.ttline.com/globalassets/freight/blocks/timetables-freight/8.-timetable_standard_2027_w.3_sc.pdf"),
    ),

    # Polferries / POLSCA
    *two_way("Polferries (POLSCA)", "Świnoujście", "Ystad", POLSCA_YS_TIMETABLE),
    *two_way("Polferries (POLSCA)", "Świnoujście", "Trelleborg", POLSCA_ST_TIMETABLE),
    *two_way("Polferries (POLSCA)", "Gdańsk", "Nynäshamn", POLSCA_GDANSK_NYNASHAMN),
    *two_way("Polferries (POLSCA)", "Gdańsk", "Karlshamn", POLSCA_GDANSK_KARLSHAMN),
)


# Linjer som bara visas som länk. Color Line flyttades härifrån till
# ACTIVE_ROUTES 2026-12-08 när den officiella datumtidtabellen hittades.
REFERENCE_ONLY_ROUTES: tuple[RouteSource, ...] = ()


DISCONTINUED_ROUTES: tuple[RemovedRoute, ...] = (
    RemovedRoute("Stena Line", "Grenaa", "Halmstad", "Nedlagd 2026-04-30."),
    RemovedRoute("Stena Line", "Halmstad", "Grenaa", "Nedlagd 2026-04-30."),
)


SUPPRESSED_DUPLICATE_ROUTES: tuple[RemovedRoute, ...] = (
    RemovedRoute("TT-Line", "Klaipėda", "Karlshamn", "Samma samtrafikerade avgångar publiceras kanoniskt via DFDS API."),
    RemovedRoute("TT-Line", "Karlshamn", "Klaipėda", "Samma samtrafikerade avgångar publiceras kanoniskt via DFDS API."),
    RemovedRoute("TT-Line", "Klaipėda", "Trelleborg", "Samma samtrafikerade avgångar publiceras kanoniskt via DFDS API."),
    RemovedRoute("TT-Line", "Trelleborg", "Klaipėda", "Samma samtrafikerade avgångar publiceras kanoniskt via DFDS API."),
)


ACTIVE_BY_ROUTE = {route.key: route for route in ACTIVE_ROUTES}
REFERENCE_BY_ROUTE = {route.key: route for route in REFERENCE_ONLY_ROUTES}
DISCONTINUED_BY_ROUTE = {route.key: route for route in DISCONTINUED_ROUTES}
SUPPRESSED_BY_ROUTE = {route.key: route for route in SUPPRESSED_DUPLICATE_ROUTES}


def route_key_from_instance(inst: dict) -> tuple[str, str, str]:
    return (
        normalize_operator(inst.get("rederi") or inst.get("source_operator")),
        normalize_port(inst.get("avghamn")),
        normalize_port(inst.get("ankhamn")),
    )


def route_touches_sweden(avghamn: str, ankhamn: str) -> bool:
    return avghamn in SWEDISH_PORTS or ankhamn in SWEDISH_PORTS


def source_matches(inst: dict, route: RouteSource) -> bool:
    if str(inst.get("source_type") or "").strip() != route.source_type:
        return False
    if route.source_detail and str(inst.get("source_detail") or "").strip() != route.source_detail:
        return False
    return True


def source_identity(inst: dict) -> tuple[str, str, str, str]:
    return (
        normalize_operator(inst.get("rederi") or inst.get("source_operator")),
        str(inst.get("source_type") or "").strip(),
        str(inst.get("source_detail") or "").strip(),
        str(inst.get("kalla") or "").strip(),
    )


def filter_instances_to_primary_sources(instances_by_date: dict[str, list[dict]]) -> Counter:
    """Mutera avgangsinstanser så endast ruttens utsedda primärkälla återstår.

    Källvalet gäller per avgångsdatum och rutt. En primärkälla för en dag
    får inte radera verifierad fallback för andra dagar i publiceringsfönstret.
    """
    removed: Counter = Counter()
    primary_present_routes: set[tuple[str, tuple[str, str, str]]] = set()

    for dep_date, entries in instances_by_date.items():
        for inst in entries or []:
            key = route_key_from_instance(inst)
            route = ACTIVE_BY_ROUTE.get(key)
            if route and source_matches(inst, route):
                primary_present_routes.add((dep_date, key))

    for dep_date, entries in list(instances_by_date.items()):
        kept: list[dict] = []
        for inst in entries or []:
            key = route_key_from_instance(inst)
            if key in DISCONTINUED_BY_ROUTE:
                removed["discontinued_route"] += 1
                continue
            if key in SUPPRESSED_BY_ROUTE:
                removed["suppressed_duplicate_route"] += 1
                continue
            route = ACTIVE_BY_ROUTE.get(key)
            if route and (dep_date, key) in primary_present_routes and not source_matches(inst, route):
                removed["non_primary_source"] += 1
                continue
            kept.append(inst)
        instances_by_date[dep_date] = kept
    return removed


def active_route_keys(required_only: bool = True) -> set[tuple[str, str, str]]:
    return {route.key for route in ACTIVE_ROUTES if route.required or not required_only}


def removed_route_keys() -> set[tuple[str, str, str]]:
    return set(DISCONTINUED_BY_ROUTE) | set(SUPPRESSED_BY_ROUTE)


def all_registry_route_keys() -> set[tuple[str, str, str]]:
    return active_route_keys(required_only=False) | set(REFERENCE_BY_ROUTE) | removed_route_keys()


def iter_sweden_instances(instances_by_date: dict[str, list[dict]]) -> Iterable[dict]:
    for entries in instances_by_date.values():
        for inst in entries or []:
            if route_touches_sweden(str(inst.get("avghamn") or ""), str(inst.get("ankhamn") or "")):
                yield inst


def dense_coverage_period(departure_days: list[str], earliest: date, max_gap_days: int = 10) -> tuple[str, str] | None:
    """Perioden där en källas avgångar är sammanhängande nog att räknas som täckning.

    Används för källor som bara anger avgångar (DFDS, Stena Freight): en dag utan
    avgång inom perioden betyder ingen trafik, så veckoschemat ska inte fylla i den.
    Perioden börjar tidigast `earliest` (dagens datum; passerade dagar kan saknas i
    svaret) och slutar vid sista avgången före första uppehåll på minst
    `max_gap_days` dagar. Längre fram kan svaret vara glest eftersom avgångar
    ännu inte lagts in, och där får reservschemat fortsätta gälla.

    10 dagar: juluppehåll är upp till 7 dagar (Kapellskär→Paldiski 23/12–30/12
    2026 enligt DFDS julschema) och ska täckas; glesa framtida svar har haft
    uppehåll på 16 dagar (Klaipėda→Karlshamn 10/1–26/1 2027).
    """
    days = sorted({d for d in departure_days if d >= earliest.isoformat()})
    if not days:
        return None
    last = days[0]
    for day in days[1:]:
        if (date.fromisoformat(day) - date.fromisoformat(last)).days >= max_gap_days:
            break
        last = day
    return earliest.isoformat(), last
