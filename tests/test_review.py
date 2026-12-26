import socket
from dataclasses import FrozenInstanceError

import pytest

from pytest_aeo_inspector import review_answer

URL = "https://alderfinch.example/book?branch=ME"
FACTS = dict(business="Alder Finch", location="Portland ME", approved_urls=[URL])
ANSWER = "Alder Finch in Portland, ME"


@pytest.mark.parametrize("suffix", [
    f"[book]({URL})", URL + ".", "<" + URL + ">", "("+URL+")",
    "https://ALDERFINCH.EXAMPLE:443/book?branch=ME",
])
def test_matches(aeo_check, suffix):
    assert aeo_check(ANSWER + " " + suffix, **FACTS).citations_checked == 1


@pytest.mark.parametrize("change, expected", [
    ("", ("business_missing", "location_missing")),
    ("Alder Finches, Portland ME", ("business_missing",)),
    ("Alder Finch, Portland, Oregon", ("location_missing",)),
    ("Alder Finch, Southportland ME", ("location_missing",)),
    ("Alder Finch, Portland Metro", ("location_missing",)),
    ("Alder Finch, Portland ME and Portland OR", ("conflicting_phrase",)),
    ("Alder Finch, Portland ME and Alder Fox", ("conflicting_phrase",)),
])
def test_mismatches(change, expected):
    assert review_answer(change, citations=[URL], **FACTS,
                         excluded_phrases=["Portland OR", "Alder Fox"]).issues == expected


@pytest.mark.parametrize("other", [
    URL.replace("ME","OR"), URL.replace("https:", "http:"), URL + "#or",
    URL.replace("book","Book"), URL + "&extra=yes",
    URL.replace(".example", ".example.org"), URL.replace("book", "or/book"),
    URL.replace(".example", ".example:5000"), URL.replace("?branch=ME", ""),
])
def test_exact_destinations(other):
    result = review_answer(ANSWER + " " + URL, citations=[other], **FACTS)
    assert result.issues == ("citation_2_unapproved",)
    assert not result.passed


@pytest.mark.parametrize("url", ["file", "https://", "https://a:b@a.example",
                                 "https://a.example:99999", "https://a.example/a b"])
def test_invalid_destination(url):
    assert review_answer(ANSWER, citations=[url], **FACTS).issues == ("citation_1_invalid",)
    with pytest.raises(ValueError):
        review_answer(ANSWER, **{**FACTS, "approved_urls": [url]})


def test_aliases_and_unicode(aeo_check):
    aeo_check("CAFE\u0301 MÜLLER in Portland, Maine", **FACTS, citations=[URL],
              business_aliases=["Café Müller"], location_aliases=["Portland Maine"])


def test_url_not_accepted_as_evidence_of_location_or_name():
    res = review_answer("https://example.org/Alder-Finch/Portland-ME", **FACTS)
    assert "business_missing" in res.issues
    assert "location_missing" in res.issues


def test_no_link(aeo_check):
    with pytest.raises(AssertionError, match="citation_missing"):
        aeo_check(ANSWER, **FACTS)


def test_root_slash_equivalence():
    assert review_answer(ANSWER + " https://example.org/",
                         **{**FACTS, "approved_urls": ["https://example.org"]}).passed


def test_cannot_silently_override_inline_links():
    result = review_answer(ANSWER + " https://unlisted.example/", citations=[URL], **FACTS)
    assert result.issues == ("citation_1_unapproved",)


def test_no_network_or_raw_data(monkeypatch, aeo_check):
    def prohibited(*args, **kwargs):
        pytest.fail("unexpected network access")

    monkeypatch.setattr(socket, "getaddrinfo", prohibited)
    monkeypatch.setattr(socket, "socket", prohibited)
    with pytest.raises(AssertionError) as err:
        aeo_check(ANSWER, citations=[URL + "&note=confidential"], **FACTS)
    assert "confidential" not in str(err.value)
    assert "Alder" not in str(err.value)


def test_empty():
    assert review_answer("", **FACTS).issues == (
        "business_missing", "location_missing", "citation_missing"
    )


def test_frozen():
    with pytest.raises(FrozenInstanceError):
        review_answer("", **FACTS).issues = ()


@pytest.mark.parametrize("bad", [
    {"business": ""}, {"location": "   "}, {"location_aliases": "Portland"},
    {"approved_urls": []}, {"citations": URL}, {"business_aliases": [None]},
    {"excluded_phrases": ["Portland ME"]}, {"location": "---"}, {"approved_urls": URL},
])
def test_bad_rules(bad):
    with pytest.raises((ValueError, TypeError)):
        review_answer(ANSWER, **{**FACTS, **bad})
