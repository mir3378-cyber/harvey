"""Inbox-only countries (compliance.inbox_only_countries).

In these countries cold email may only go to a company's own published inbox
(info@, office@), never to a named person. Checked twice: when the Scout looks
for contacts at a company, and by the Sender before a cold email goes out, so
a named prospect from any other source (an import, a job board) is held too.

A company's country comes from its stored location (send_window.country_for,
the same reading the send window uses). When Harvey can't be sure of it and
icp.geography names one of these countries, the company counts as
inbox-only: an unknown is treated as the stricter case.
"""
from harvey.config import compliance_of
from harvey.send_window import _place, country_for

INBOX_ONLY_REASON = "inbox-only country"


def countries(config) -> set[str]:
    return set(compliance_of(config).inbox_only_countries or [])


def _geography_touches(config, codes: set[str]) -> bool:
    icp = getattr(config, "icp", None)
    coords = getattr(icp, "geo_coordinates", None) or {}
    for place in getattr(icp, "geography", None) or []:
        country, certain = country_for(place, coords.get(place, ""))
        if not certain or country in codes:
            return True
    return False


def decide(config, location: str, point: str = "") -> tuple[bool, str]:
    """(inbox only?, why) for a company at this location."""
    codes = countries(config)
    if not codes:
        return False, ""
    country, certain = country_for(location or "", point or "")
    if certain:
        return (country in codes), (f"{INBOX_ONLY_REASON} ({country})" if country in codes else "")
    if _geography_touches(config, codes):
        return True, f"{INBOX_ONLY_REASON} (country not certain; targets include {', '.join(sorted(codes))})"
    return False, ""


async def for_prospect(config, state, prospect) -> tuple[bool, str]:
    if not countries(config) or prospect is None:
        return False, ""
    location, point = await _place(state, prospect)
    return decide(config, location, point)


async def for_company(config, state, company_id: str) -> tuple[bool, str]:
    if not countries(config):
        return False, ""
    location = ""
    if company_id:
        company = await state.get_company(company_id)
        location = (getattr(company, "location", "") or "") if company else ""
    point = ""
    if location.strip():
        cached = await state.get_setting("geo:" + location.strip().lower())
        point = "" if not cached or cached == "-" else cached
    return decide(config, location, point)
