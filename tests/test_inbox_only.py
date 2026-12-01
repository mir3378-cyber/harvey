"""Inbox-only countries: cold email there goes only to a company's published inbox, never a named person."""
from types import SimpleNamespace

import pytest

from harvey import inbox_only
from harvey.config import ComplianceConfig
from harvey.models.prospect import COMPANY_INBOX_SOURCE, Prospect
from tests.test_company_inbox import OWNER, fallback_scout
from tests.test_outbox_native import make_sender, FakeProvider, state  # noqa: F401 (state is a fixture)


def cfg(codes, geography=("London, United Kingdom", "United States")):
    return SimpleNamespace(compliance=ComplianceConfig(inbox_only_countries=list(codes)),
                           icp=SimpleNamespace(geography=list(geography), geo_coordinates={}))


def test_codes_are_normalised_and_checked():
    assert ComplianceConfig(inbox_only_countries=["gb", "UK", "ie", "GB"]).inbox_only_countries == ["GB", "IE"]
    assert ComplianceConfig(inbox_only_countries="fr").inbox_only_countries == ["FR"]
    with pytest.raises(ValueError):
        ComplianceConfig(inbox_only_countries=["Narnia"])
    assert ComplianceConfig().inbox_only_countries == []


@pytest.mark.parametrize("location, geography, expected", [
    ("London, United Kingdom", ("United States",), True),
    ("Dublin, Ireland", ("United States",), True),
    ("Austin, TX", ("London, United Kingdom",), False),
    ("", ("London, United Kingdom", "United States"), True),   # unknown + targets include GB: strict
    ("", ("United States",), False),                           # unknown, targets only the US
])
def test_decide(location, geography, expected):
    only, why = inbox_only.decide(cfg(["GB", "IE"], geography), location)
    assert only is expected
    assert (inbox_only.INBOX_ONLY_REASON in why) is expected


def test_nothing_changes_without_the_setting():
    assert inbox_only.decide(cfg([]), "London, United Kingdom") == (False, "")


@pytest.mark.asyncio
async def test_scout_skips_named_people_and_uses_the_inbox():
    scout = fallback_scout(team=OWNER)
    scraped = []

    async def scrape(domain):
        scraped.append(domain)
        return OWNER

    async def only(company_id):
        return True, "inbox-only country (GB)"

    scout._scrape_team_page = scrape
    scout._inbox_only = only
    contacts = await scout._contacts_from_company("c1", "acme.co.uk", "Acme", "Accounting")
    assert [p.is_company_inbox for p in contacts] == [True] and scraped == []


@pytest.mark.asyncio
async def test_scout_unchanged_outside_inbox_only_countries():
    scout = fallback_scout(team=OWNER)

    async def not_only(company_id):
        return False, ""

    scout._inbox_only = not_only
    contacts = await scout._contacts_from_company("c1", "acme.com", "Acme", "Accounting")
    assert [p.first_name for p in contacts] == ["Jo"]


def item(email):
    return {"id": "x", "kind": "sequence", "step": 1, "to_email": email, "subject": "a short subject",
            "body": "A short, plain note. Question?", "approved_by": "you", "prospect_id": "p"}


@pytest.mark.asyncio
async def test_sender_holds_named_cold_email_but_not_the_inbox(state):
    sender = make_sender(state, FakeProvider())
    sender.config.compliance = ComplianceConfig(inbox_only_countries=["GB"])
    sender.config.icp = SimpleNamespace(geography=["London, United Kingdom"], geo_coordinates={})
    named = Prospect(first_name="Jo", last_name="Li", title="Owner", company="Acme", email="jo@acme.co.uk",
                     email_status="verified", email_verified=True)
    blocked = await sender._blocked(item("jo@acme.co.uk"), named, False)
    assert blocked and blocked[0] == "failed" and "published inbox" in blocked[1]

    team = Prospect(email="info@acme.co.uk", company="Acme", title="General inbox", source=COMPANY_INBOX_SOURCE,
                    email_status="verified", email_verified=True)
    blocked = await sender._blocked(item("info@acme.co.uk"), team, False)
    assert not blocked or "published inbox" not in blocked[1]


@pytest.mark.asyncio
async def test_replies_are_never_held_by_it(state):
    sender = make_sender(state, FakeProvider())
    sender.config.compliance = ComplianceConfig(inbox_only_countries=["GB"])
    sender.config.icp = SimpleNamespace(geography=["London, United Kingdom"], geo_coordinates={})
    named = Prospect(first_name="Jo", last_name="Li", title="Owner", company="Acme", email="jo@acme.co.uk",
                     email_status="verified", email_verified=True)
    reply = {**item("jo@acme.co.uk"), "kind": "reply"}
    blocked = await sender._blocked(reply, named, False)
    assert not blocked or "published inbox" not in blocked[1]
