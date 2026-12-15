"""Mock North American property comparable sales (comps) & underwriting lookup."""

from __future__ import annotations

import re
from typing import Any

MOCK_PROPERTIES: list[dict[str, Any]] = [
    {
        "id": "US-TX-01",
        "address": "412 Oak Ridge Dr, Austin, TX 78704",
        "city": "Austin",
        "region": "TX",
        "country": "US",
        "property_type": "Single Family",
        "sqft": 1850,
        "beds": 3,
        "baths": 2.0,
        "estimated_arv": 540000.0,
        "avg_price_per_sqft": 292.0,
        "market_notes": "South Austin 78704 infill corridor with strong retail flip demand.",
        "recent_comp_sales": [
            {"address": "408 Oak Ridge Dr, Austin, TX", "sold_price": 535000.0, "sqft": 1820, "sold_date": "2026-10-18", "distance_miles": 0.1},
            {"address": "519 Barton Creek Ln, Austin, TX", "sold_price": 548000.0, "sqft": 1890, "sold_date": "2026-09-29", "distance_miles": 0.4},
            {"address": "311 Kinney Ave, Austin, TX", "sold_price": 537000.0, "sqft": 1840, "sold_date": "2026-11-02", "distance_miles": 0.6},
        ],
    },
    {
        "id": "US-AZ-02",
        "address": "2815 E Desert Sage Way, Phoenix, AZ 85016",
        "city": "Phoenix",
        "region": "AZ",
        "country": "US",
        "property_type": "Single Family",
        "sqft": 1720,
        "beds": 3,
        "baths": 2.0,
        "estimated_arv": 465000.0,
        "avg_price_per_sqft": 270.0,
        "market_notes": "Arcadia Lite pocket; renovated 3/2 ranches sell in under 25 days.",
        "recent_comp_sales": [
            {"address": "2840 E Desert Sage Way, Phoenix, AZ", "sold_price": 460000.0, "sqft": 1700, "sold_date": "2026-10-25", "distance_miles": 0.2},
            {"address": "3012 N 32nd St, Phoenix, AZ", "sold_price": 472000.0, "sqft": 1750, "sold_date": "2026-11-08", "distance_miles": 0.5},
        ],
    },
    {
        "id": "US-GA-03",
        "address": "1140 Peachtree Glen Rd, Atlanta, GA 30316",
        "city": "Atlanta",
        "region": "GA",
        "country": "US",
        "property_type": "Single Family",
        "sqft": 1640,
        "beds": 3,
        "baths": 2.0,
        "estimated_arv": 415000.0,
        "avg_price_per_sqft": 253.0,
        "market_notes": "East Atlanta Village; high demand for updated bungalows near BeltLine.",
        "recent_comp_sales": [
            {"address": "1122 Peachtree Glen Rd, Atlanta, GA", "sold_price": 410000.0, "sqft": 1610, "sold_date": "2026-10-12", "distance_miles": 0.1},
            {"address": "980 Flat Shoals Ave, Atlanta, GA", "sold_price": 422000.0, "sqft": 1680, "sold_date": "2026-11-01", "distance_miles": 0.5},
        ],
    },
    {
        "id": "US-FL-04",
        "address": "609 Bayshore Palms Ct, Tampa, FL 33606",
        "city": "Tampa",
        "region": "FL",
        "country": "US",
        "property_type": "Townhouse",
        "sqft": 1580,
        "beds": 3,
        "baths": 2.5,
        "estimated_arv": 490000.0,
        "avg_price_per_sqft": 310.0,
        "market_notes": "Hyde Park adjacent; verify flood zone and wind mitigation insurance.",
        "recent_comp_sales": [
            {"address": "615 Bayshore Palms Ct, Tampa, FL", "sold_price": 485000.0, "sqft": 1560, "sold_date": "2026-10-19", "distance_miles": 0.1},
            {"address": "742 W Swann Ave, Tampa, FL", "sold_price": 496000.0, "sqft": 1600, "sold_date": "2026-11-10", "distance_miles": 0.4},
        ],
    },
    {
        "id": "US-CO-05",
        "address": "1925 Columbine Park Blvd, Denver, CO 80211",
        "city": "Denver",
        "region": "CO",
        "country": "US",
        "property_type": "Duplex",
        "sqft": 2250,
        "beds": 4,
        "baths": 3.0,
        "estimated_arv": 695000.0,
        "avg_price_per_sqft": 309.0,
        "market_notes": "LoHi/Sunnyside duplex submarket; strong dual-unit rental comps.",
        "recent_comp_sales": [
            {"address": "1911 Columbine Park Blvd, Denver, CO", "sold_price": 690000.0, "sqft": 2200, "sold_date": "2026-10-05", "distance_miles": 0.2},
            {"address": "2140 W 38th Ave, Denver, CO", "sold_price": 702000.0, "sqft": 2300, "sold_date": "2026-11-11", "distance_miles": 0.5},
        ],
    },
    {
        "id": "US-TN-06",
        "address": "834 Magnolia Music Row, Nashville, TN 37206",
        "city": "Nashville",
        "region": "TN",
        "country": "US",
        "property_type": "Single Family",
        "sqft": 1780,
        "beds": 3,
        "baths": 2.5,
        "estimated_arv": 525000.0,
        "avg_price_per_sqft": 295.0,
        "market_notes": "East Nashville 37206; consistent appreciation for renovated craftsman homes.",
        "recent_comp_sales": [
            {"address": "848 Magnolia Music Row, Nashville, TN", "sold_price": 520000.0, "sqft": 1760, "sold_date": "2026-10-21", "distance_miles": 0.1},
            {"address": "1012 Woodland St, Nashville, TN", "sold_price": 532000.0, "sqft": 1810, "sold_date": "2026-11-04", "distance_miles": 0.4},
        ],
    },
    {
        "id": "US-NC-07",
        "address": "1422 Plaza Midwood Ter, Charlotte, NC 28205",
        "city": "Charlotte",
        "region": "NC",
        "country": "US",
        "property_type": "Single Family",
        "sqft": 1690,
        "beds": 3,
        "baths": 2.0,
        "estimated_arv": 455000.0,
        "avg_price_per_sqft": 269.0,
        "market_notes": "Plaza Midwood corridor; quick absorption for turnkey single-family listings.",
        "recent_comp_sales": [
            {"address": "1409 Plaza Midwood Ter, Charlotte, NC", "sold_price": 450000.0, "sqft": 1670, "sold_date": "2026-10-14", "distance_miles": 0.2},
            {"address": "1650 Central Ave, Charlotte, NC", "sold_price": 462000.0, "sqft": 1715, "sold_date": "2026-11-09", "distance_miles": 0.5},
        ],
    },
    {
        "id": "US-TX-08",
        "address": "3318 Bishop Arts Way, Dallas, TX 75208",
        "city": "Dallas",
        "region": "TX",
        "country": "US",
        "property_type": "Duplex",
        "sqft": 2100,
        "beds": 4,
        "baths": 2.0,
        "estimated_arv": 480000.0,
        "avg_price_per_sqft": 229.0,
        "market_notes": "North Oak Cliff; strong BRRRR and small multi-family investor activity.",
        "recent_comp_sales": [
            {"address": "3304 Bishop Arts Way, Dallas, TX", "sold_price": 475000.0, "sqft": 2080, "sold_date": "2026-10-08", "distance_miles": 0.2},
            {"address": "2910 W Davis St, Dallas, TX", "sold_price": 488000.0, "sqft": 2140, "sold_date": "2026-11-12", "distance_miles": 0.6},
        ],
    },
    {
        "id": "US-OH-09",
        "address": "742 German Village Ln, Columbus, OH 43206",
        "city": "Columbus",
        "region": "OH",
        "country": "US",
        "property_type": "Single Family",
        "sqft": 1520,
        "beds": 3,
        "baths": 1.5,
        "estimated_arv": 340000.0,
        "avg_price_per_sqft": 224.0,
        "market_notes": "Midwest cash-flow and light-rehab market with resilient entry-level demand.",
        "recent_comp_sales": [
            {"address": "756 German Village Ln, Columbus, OH", "sold_price": 335000.0, "sqft": 1500, "sold_date": "2026-10-16", "distance_miles": 0.2},
            {"address": "890 S High St, Columbus, OH", "sold_price": 346000.0, "sqft": 1550, "sold_date": "2026-11-05", "distance_miles": 0.5},
        ],
    },
    {
        "id": "US-IN-10",
        "address": "518 Fountain Square Ave, Indianapolis, IN 46203",
        "city": "Indianapolis",
        "region": "IN",
        "country": "US",
        "property_type": "Single Family",
        "sqft": 1450,
        "beds": 3,
        "baths": 2.0,
        "estimated_arv": 285000.0,
        "avg_price_per_sqft": 197.0,
        "market_notes": "Fountain Square revitalization zone; popular for wholesale-to-flip spreads.",
        "recent_comp_sales": [
            {"address": "524 Fountain Square Ave, Indianapolis, IN", "sold_price": 280000.0, "sqft": 1430, "sold_date": "2026-10-22", "distance_miles": 0.1},
            {"address": "640 Virginia Ave, Indianapolis, IN", "sold_price": 291000.0, "sqft": 1480, "sold_date": "2026-11-06", "distance_miles": 0.4},
        ],
    },
    {
        "id": "CA-ON-11",
        "address": "214 Riverdale Maple Ave, Toronto, ON M4K 1N2",
        "city": "Toronto",
        "region": "ON",
        "country": "CA",
        "property_type": "Townhouse",
        "sqft": 1680,
        "beds": 3,
        "baths": 2.5,
        "estimated_arv": 1180000.0,
        "avg_price_per_sqft": 702.0,
        "market_notes": "East-end Toronto semi/townhouse pocket; basement suite adds strong upside.",
        "recent_comp_sales": [
            {"address": "220 Riverdale Maple Ave, Toronto, ON", "sold_price": 1165000.0, "sqft": 1660, "sold_date": "2026-10-28", "distance_miles": 0.1},
            {"address": "188 Broadview Ave, Toronto, ON", "sold_price": 1195000.0, "sqft": 1710, "sold_date": "2026-11-15", "distance_miles": 0.4},
        ],
    },
    {
        "id": "CA-BC-12",
        "address": "1645 Kitsilano Cedar St, Vancouver, BC V6J 3A9",
        "city": "Vancouver",
        "region": "BC",
        "country": "CA",
        "property_type": "Condo",
        "sqft": 1050,
        "beds": 2,
        "baths": 2.0,
        "estimated_arv": 985000.0,
        "avg_price_per_sqft": 938.0,
        "market_notes": "Westside Kitsilano concrete strata; check strata reserve fund and special levies.",
        "recent_comp_sales": [
            {"address": "1660 Kitsilano Cedar St, Vancouver, BC", "sold_price": 975000.0, "sqft": 1040, "sold_date": "2026-10-17", "distance_miles": 0.1},
            {"address": "1820 W 4th Ave, Vancouver, BC", "sold_price": 998000.0, "sqft": 1070, "sold_date": "2026-11-14", "distance_miles": 0.3},
        ],
    },
    {
        "id": "CA-AB-13",
        "address": "912 Bridgeland Ridge NE, Calgary, AB T2E 3L4",
        "city": "Calgary",
        "region": "AB",
        "country": "CA",
        "property_type": "Single Family",
        "sqft": 1760,
        "beds": 3,
        "baths": 2.5,
        "estimated_arv": 645000.0,
        "avg_price_per_sqft": 366.0,
        "market_notes": "Inner-city Calgary infill demand remains brisk with legal suite zoning.",
        "recent_comp_sales": [
            {"address": "920 Bridgeland Ridge NE, Calgary, AB", "sold_price": 640000.0, "sqft": 1740, "sold_date": "2026-10-30", "distance_miles": 0.2},
            {"address": "745 1st Ave NE, Calgary, AB", "sold_price": 652000.0, "sqft": 1790, "sold_date": "2026-11-18", "distance_miles": 0.4},
        ],
    },
    {
        "id": "CA-ON-14",
        "address": "348 Glebe Canal Rd, Ottawa, ON K1S 2K8",
        "city": "Ottawa",
        "region": "ON",
        "country": "CA",
        "property_type": "Duplex",
        "sqft": 2050,
        "beds": 4,
        "baths": 2.0,
        "estimated_arv": 790000.0,
        "avg_price_per_sqft": 385.0,
        "market_notes": "Stable government-backed rental market in central Ottawa near Rideau Canal.",
        "recent_comp_sales": [
            {"address": "354 Glebe Canal Rd, Ottawa, ON", "sold_price": 782000.0, "sqft": 2020, "sold_date": "2026-10-11", "distance_miles": 0.2},
            {"address": "412 Bank St, Ottawa, ON", "sold_price": 798000.0, "sqft": 2080, "sold_date": "2026-11-07", "distance_miles": 0.5},
        ],
    },
    {
        "id": "CA-QC-15",
        "address": "4512 Rue Saint-Denis, Montreal, QC H2J 2L3",
        "city": "Montreal",
        "region": "QC",
        "country": "CA",
        "property_type": "Multi-Family",
        "sqft": 2480,
        "beds": 6,
        "baths": 3.0,
        "estimated_arv": 865000.0,
        "avg_price_per_sqft": 349.0,
        "market_notes": "Plateau-Mont-Royal triplex; verify TAL lease terms and masonry envelope.",
        "recent_comp_sales": [
            {"address": "4528 Rue Saint-Denis, Montreal, QC", "sold_price": 855000.0, "sqft": 2440, "sold_date": "2026-10-20", "distance_miles": 0.1},
            {"address": "4390 Ave du Mont-Royal, Montreal, QC", "sold_price": 878000.0, "sqft": 2520, "sold_date": "2026-11-16", "distance_miles": 0.4},
        ],
    },
]


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\s]", " ", (text or "").lower()).strip()


def _match_property(
    property_address: str,
    asking_price: float,
    property_type: str | None = None,
) -> tuple[dict[str, Any], str]:
    """Match an incoming lead address to one of the 15 mock North American comps."""
    addr_norm = _normalize(property_address)
    type_norm = _normalize(property_type or "")

    # 1. Exact or strong street address match
    for prop in MOCK_PROPERTIES:
        prop_addr_norm = _normalize(prop["address"])
        street_part = _normalize(prop["address"].split(",")[0])
        if addr_norm and (
            addr_norm == prop_addr_norm
            or street_part in addr_norm
            or prop_addr_norm in addr_norm
        ):
            return prop, "exact"

    # 2. City match (preferring matching property type if multiple exist)
    city_matches = [
        prop for prop in MOCK_PROPERTIES if prop["city"].lower() in addr_norm
    ]
    if city_matches:
        if type_norm:
            for prop in city_matches:
                if type_norm in prop["property_type"].lower() or prop["property_type"].lower() in type_norm:
                    return prop, "city"
        return city_matches[0], "city"

    # 3. State / Province token match
    addr_tokens = set(addr_norm.split())
    region_matches = [
        prop for prop in MOCK_PROPERTIES if prop["region"].lower() in addr_tokens
    ]
    if region_matches:
        if asking_price > 0:
            region_matches.sort(key=lambda p: abs(p["estimated_arv"] - asking_price))
        return region_matches[0], "region"

    # 4. Market fallback: choose closest comp by property type & price band
    candidates = MOCK_PROPERTIES
    if type_norm:
        typed = [
            prop
            for prop in MOCK_PROPERTIES
            if type_norm in prop["property_type"].lower()
            or prop["property_type"].lower() in type_norm
        ]
        if typed:
            candidates = typed

    if asking_price > 0:
        best = min(candidates, key=lambda p: abs(p["estimated_arv"] - asking_price * 1.2))
    else:
        best = candidates[0]
    return best, "market_fallback"


def calculate_deal_rating(estimated_arv: float, asking_price: float) -> tuple[float, float, str]:
    """Return (spread, spread_pct, deal_rating) based on ARV vs. asking price."""
    if asking_price <= 0 or estimated_arv <= 0:
        return 0.0, 0.0, "Needs Review"

    spread = round(estimated_arv - asking_price, 2)
    spread_pct = round((spread / estimated_arv) * 100.0, 2)

    if spread_pct >= 20.0:
        rating = "Strong Buy"
    elif spread_pct >= 10.0:
        rating = "Needs Review"
    else:
        rating = "Pass"

    return spread, spread_pct, rating


def lookup_comps(
    property_address: str,
    asking_price: float,
    property_type: str | None = None,
) -> dict[str, Any]:
    """Look up mock North American comps and compute ARV, spread, and deal rating."""
    matched, match_confidence = _match_property(
        property_address=property_address,
        asking_price=asking_price,
        property_type=property_type,
    )
    estimated_arv = float(matched["estimated_arv"])
    spread, spread_pct, deal_rating = calculate_deal_rating(
        estimated_arv=estimated_arv,
        asking_price=float(asking_price),
    )

    return {
        "matched_comp_id": matched["id"],
        "matched_comp_address": matched["address"],
        "matched_city": f"{matched['city']}, {matched['region']}, {matched['country']}",
        "match_confidence": match_confidence,
        "estimated_arv": estimated_arv,
        "spread": spread,
        "spread_pct": spread_pct,
        "deal_rating": deal_rating,
        "avg_price_per_sqft": matched["avg_price_per_sqft"],
        "market_notes": matched["market_notes"],
        "comparable_sales": matched["recent_comp_sales"],
    }
