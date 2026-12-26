# pytest-aeo-inspector

Catch a familiar failure in saved AI answers. The text says Portland, Maine. The link sends the visitor to Portland, Oregon.

This pytest plugin checks for an expected business name, market and approved citation targets. It works with saved text and extracted URLs. It never visits a URL, sends a prompt, collects usage data or calls an API. All examples are fictional.

## Install

Requires Python 3.10+ and pytest 8+. In a virtual environment, install the tagged public release using Git.

```sh
python -m pip install git+https://github.com/dario933/pytest-aeo-inspector.git@v1.0.0
```

## Add one test

Save this as `test_answer.py` and run `python -m pytest -q test_answer.py`.

```python
def test_maine_booking(aeo_check):
    aeo_check(
        "Alder Finch serves Portland, ME. Request a visit.",
        business="Alder Finch",
        location="Portland, Maine",
        location_aliases=["Portland, ME"],
        approved_urls=["https://alderfinch.example/me/book"],
        citations=["https://alderfinch.example/me/book"],
        excluded_phrases=["Portland, Oregon", "Portland, OR"],
    )
```

Change the citation to `https://alderfinch.example/or/book`. The test now fails with `citation_1_unapproved` even though the text still names the right business and city.

For each client, confirm the accepted names, market names and branch-specific URLs with the business before you write the test. Use one saved response per test. Keep real client answers outside your public repository. Pytest can display source lines or local variables in failure reports, so redact sensitive inputs.

## Review multiple answers

```python
from pytest_aeo_inspector import review_answer

report = review_answer(
    "Alder Finch, Portland ME. [Book here](https://alderfinch.example/or/book)",
    business="Alder Finch",
    location="Portland, ME",
    approved_urls=["https://alderfinch.example/me/book"],
)
assert report.issues == ("citation_1_unapproved",)
assert report.citations_checked == 1
assert not report.passed
```

Use `business_aliases` and `location_aliases` for approved variants. Supply `excluded_phrases` to catch known lookalikes even when expected text is also present. The fixture returns the same report on success and raises an assertion on failure. If you disable plugin auto-loading, add `-p pytest_aeo_inspector.plugin`.

| Code | Review |
| --- | --- |
| business_missing | No approved name or alias appears outside URLs. |
| location_missing | No approved market or alias appears outside URLs. |
| conflicting_phrase | A configured lookalike appears in the text. |
| citation_missing | No HTTP(S) link was detected or supplied. |
| citation_N_invalid | A destination failed basic URL parsing. |
| citation_N_unapproved | A destination differs from all approved URLs. |

## Interpretation

- Name and market comparisons ignore case and punctuation and require consecutive whole tokens. This is a literal check. Negations, unrelated sentences and ambiguous abbreviations require human review.
- Links are numbered in order of appearance, followed by the separate citations list. Each occurrence counts. Provide plain text and a separate citation list for complex Markdown or URLs ending in punctuation.
- URL scheme, host, effective port, path, query order and fragment must match. Host names are case-insensitive. An omitted root slash and an explicit default port are equivalent. Supply legitimate alternate URLs explicitly.
- A passing test cannot establish that a page works, a claim is true, a model recommended the business, or that anyone clicked a link.

[See two examples](https://github.com/dario933/pytest-aeo-inspector/blob/main/examples/test_portland.py) · [AEO Inspector website assessment for agencies](https://aeoinspector.com/for-agencies?utm_source=placement-2035)

## Development

From a checkout run `python -m pip install -e .` followed by `python -m pytest -q tests examples`. Report issues with fictional data only.

Copyright 2026 Orion CMD LLC. MIT license.
