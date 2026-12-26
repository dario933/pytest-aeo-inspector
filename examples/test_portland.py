"""Fictional examples. Run with python -m pytest -q examples."""
from pytest_aeo_inspector import review_answer

MAINE = {
    "business": "Alder Finch",
    "location": "Portland, Maine",
    "location_aliases": ["Portland, ME"],
    "approved_urls": ["https://alderfinch.example/me/book"],
    "excluded_phrases": ["Portland, Oregon", "Portland, OR"],
}


def test_customer_can_find_maine(aeo_check):
    aeo_check("Alder Finch in Portland, ME. Request a visit.",
              citations=["https://alderfinch.example/me/book"], **MAINE)


def test_right_city_wrong_booking_destination():
    answer = "Alder Finch, Portland, Maine. [Book here](https://alderfinch.example/or/book)"
    assert review_answer(answer, **MAINE).issues == ("citation_1_unapproved",)
