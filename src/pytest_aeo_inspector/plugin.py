"""Pytest entry point. Does no work until the fixture is requested."""
import pytest

from . import review_answer


def _check(answer, **expectations):
    __tracebackhide__ = True
    result = review_answer(answer, **expectations)
    result.assert_passed()
    return result


@pytest.fixture
def aeo_check():
    """Assert the identity and citation requirements for a saved answer."""
    return _check
