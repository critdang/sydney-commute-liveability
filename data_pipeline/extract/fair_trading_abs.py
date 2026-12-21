"""NSW Fair Trading Rental Bond & ABS 2021 Census SAL normalizers."""

from __future__ import annotations

from data_pipeline.sydney_reference_data import get_suburb_dicts


def extract_nsw_rental_bonds(quarter: str = "2026-Q3") -> list[dict]:
    """Return normalized quarterly median weekly rent records per suburb & dwelling type."""
    records: list[dict] = []
    for s in get_suburb_dicts():
        for dwelling, beds, key in (
            ("unit", 1, "median_rent_1br_unit"),
            ("unit", 2, "median_rent_2br_unit"),
            ("house", 3, "median_rent_3br_house"),
        ):
            records.append({
                "quarter": quarter,
                "postcode": s["postcode"],
                "suburb": s["suburb_name"],
                "dwelling_type": dwelling,
                "bedrooms": beds,
                "median_weekly_rent": s[key],
            })
    return records


def extract_abs_census_suburbs() -> list[dict]:
    """Return normalized ABS 2021 Census SAL demographic records."""
    return [
        {
            "census_year": 2021,
            "suburb": s["suburb_name"],
            "postcode": s["postcode"],
            "population": s["population"],
            "median_household_income_wk": s["median_household_income_wk"],
            "commute_by_transit_pct": s["commute_by_transit_pct"],
            "seifa_irsad_score": s["seifa_irsad"],
        }
        for s in get_suburb_dicts()
    ]
