"""Pins the behaviour of common helpers which is not covered by the doctests of their modules."""

import re

import pytest

from pypara.commons.errors import ProgrammingError
from pypara.commons.functional import chunk, identity
from pypara.commons.guid import makeguid


def test_programming_error() -> None:
    assert issubclass(ProgrammingError, Exception)
    assert not issubclass(ProgrammingError, (AssertionError, ValueError, TypeError))

    ## Nothing happens if the condition holds:
    ProgrammingError.passert(True)  # noqa: FBT003
    ProgrammingError.passert(True, "Message")  # noqa: FBT003

    ## Otherwise:
    with pytest.raises(ProgrammingError, match=r"^Broken coherence. Check your code against domain logic to fix it.$"):
        ProgrammingError.passert(False)  # noqa: FBT003
    with pytest.raises(ProgrammingError, match=r"^Message$"):
        ProgrammingError.passert(False, "Message")  # noqa: FBT003

    ## NOTE: An empty message is replaced with the default message:
    with pytest.raises(ProgrammingError, match=r"^Broken coherence"):
        ProgrammingError.passert(False, "")  # noqa: FBT003


def test_programming_error_subclasses_raise_themselves() -> None:
    class CustomError(ProgrammingError):
        pass

    with pytest.raises(CustomError):
        CustomError.passert(False)  # noqa: FBT003


def test_identity() -> None:
    value = object()
    assert identity(value) is value
    assert identity(None) is None


def test_chunk() -> None:
    chunks = chunk([1, 2, 3, 4, 5], 2)
    assert not isinstance(chunks, list)
    assert list(chunks) == [[1, 2], [3, 4], [5]]
    assert list(chunk([1, 2], 5)) == [[1, 2]]
    assert list(chunk([], 5)) == []

    with pytest.raises(ValueError, match=r"^range\(\) arg 3 must not be zero$"):
        list(chunk([1, 2], 0))


def test_makeguid() -> None:
    guid = makeguid()
    assert type(guid) is str
    assert re.fullmatch(r"[0-9a-f]{32}", guid)
    assert makeguid() != guid
