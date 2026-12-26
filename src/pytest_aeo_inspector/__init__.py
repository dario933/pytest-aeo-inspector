"""Offline literal checks for saved AI answers. No requests or model calls."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from unicodedata import normalize
from urllib.parse import urlsplit

# Extract simple plain and Markdown destinations. Pass full URLs as citations
# for pasted links with unmatched parentheses or trailing punctuation.
_LINK = re.compile(r"""https?://[^\s<>"\]\[“”]+""", re.IGNORECASE)
_SPACE = re.compile(r"[\W_]+", re.UNICODE)


def _phrase(value: str) -> str:
    return _SPACE.sub(" ", normalize("NFKC", value).casefold()).strip()


def _values(values: Iterable[str], label: str) -> list[str]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Iterable):
        raise TypeError(f"{label} requires a collection of strings")
    result = list(values)
    if not all(isinstance(x, str) and x.strip() for x in result):
        raise ValueError(f"{label} contains a blank or non-text value")
    return result


def _phrases(values: Iterable[str], label: str) -> set[str]:
    terms = {_phrase(x) for x in _values(values, label)}
    if "" in terms:
        raise ValueError(f"{label} must contain words")
    return terms


def _target(url: str) -> tuple:
    # Do not collapse distinct branch paths, query parameters, fragments,
    # paths that differ in case, or non-default ports.
    try:
        if "\\" in url or any(ch.isspace() or ord(ch) < 32 for ch in url):
            raise ValueError()
        part = urlsplit(url)
        if (part.scheme not in ("http", "https") or not part.hostname
                or part.username is not None or part.netloc.endswith(":")):
            raise ValueError()
        default = 443 if part.scheme == "https" else 80
        return (part.scheme, part.hostname, default if part.port is None else part.port,
                part.path or "/", part.query, part.fragment)
    except ValueError:
        raise ValueError("An absolute HTTP(S) URL without credentials is required") from None


def _extract(answer: str) -> list[str]:
    links = []
    for raw in _LINK.findall(answer):
        url = raw.rstrip(".,;:!?'’")
        while url.endswith(")") and url.count(")") > url.count("("):
            url = url[:-1]
        links.append(url)
    return links


@dataclass(frozen=True)
class Review:
    """Results without raw client records, answers or destination URLs."""

    issues: tuple[str, ...]
    citations_checked: int

    @property
    def passed(self) -> bool:
        return not self.issues

    def assert_passed(self) -> None:
        if self.issues:
            raise AssertionError("AEO Inspector review needed — " + ", ".join(self.issues))


def review_answer(
    answer: str, *, business: str, location: str,
    approved_urls: Iterable[str], citations: Iterable[str] = (),
    business_aliases: Iterable[str] = (), location_aliases: Iterable[str] = (),
    excluded_phrases: Iterable[str] = (),
) -> Review:
    """Require a known name, market and at least one approved citation.

    Every inline or separately supplied destination must be on the list.
    Configure known conflicting names and branches via excluded_phrases.
    """
    if not isinstance(answer, str):
        raise TypeError("answer must be a string")
    names = _phrases([business], "business") | _phrases(business_aliases, "business_aliases")
    markets = _phrases([location], "location") | _phrases(location_aliases, "location_aliases")
    excluded = _phrases(excluded_phrases, "excluded_phrases")
    if excluded & (names | markets):
        raise ValueError("An approved phrase cannot also be excluded")
    allowed = {_target(u) for u in _values(approved_urls, "approved_urls")}
    if not allowed:
        raise ValueError("At least one approved URL is required")
    body = " " + _phrase(_LINK.sub(" ", answer)) + " "

    def mentions(options: set[str]) -> bool:
        return any(f" {term} " in body for term in options)

    issues = []
    if not mentions(names):
        issues.append("business_missing")
    if not mentions(markets):
        issues.append("location_missing")
    if mentions(excluded):
        issues.append("conflicting_phrase")
    links = _extract(answer) + _values(citations, "citations")
    if not links:
        issues.append("citation_missing")
    for number, url in enumerate(links, 1):
        try:
            target = _target(url)
        except ValueError:
            issues.append(f"citation_{number}_invalid")
        else:
            if target not in allowed:
                issues.append(f"citation_{number}_unapproved")
    return Review(tuple(issues), len(links))
