"""Pins the parts of the behaviour of accounting models which the doctests of their modules do not cover."""

import datetime
from decimal import Decimal

import pytest

from pypara.accounting.accounts import COA, Code
from pypara.accounting.journaling import Direction, JournalEntry
from pypara.commons.numbers import Quantity

DATE = datetime.date(2020, 1, 1)


def test_direction() -> None:
    assert Direction.of(Quantity(Decimal("0.01"))) is Direction.INC
    assert Direction.of(Quantity(Decimal("-0.01"))) is Direction.DEC
    assert (Direction.INC.value, Direction.DEC.value) == (1, -1)


def test_direction_refuses_zero() -> None:
    ## NOTE: The quantity is checked with an assertion as of v0.1.1. Therefore, the error raised is an assertion
    ## error, and there is no check at all if Python runs with assertions disabled.
    with pytest.raises(AssertionError, match=r"^Encountered a `0` quantity\. This implies a programming error\.$"):
        Direction.of(Quantity(Decimal("0.00")))


def test_journal_entry_postings() -> None:
    coa = COA()
    assets, revenues = coa.find(Code("1")), coa.find(Code("4"))
    assert assets is not None
    assert revenues is not None

    journal = JournalEntry(DATE, "Sale", "source")
    assert journal.post(DATE, assets, Quantity(Decimal(100))) is journal
    assert journal.post(DATE, revenues, Quantity(Decimal(100))) is journal

    ## Zero quantities are not posted:
    assert journal.post(DATE, assets, Quantity(Decimal(0))) is journal
    assert len(journal.postings) == 2

    ## An increment in assets is a debit, an increment in revenues is a credit:
    assert [(p.account, p.direction, p.amount, p.is_debit, p.is_credit) for p in journal.postings] == [
        (assets, Direction.INC, Decimal(100), True, False),
        (revenues, Direction.INC, Decimal(100), False, True),
    ]
    assert [p.account for p in journal.debits] == [assets]
    assert [p.account for p in journal.credits] == [revenues]
    assert len(list(journal.increments)) == 2
    assert len(list(journal.decrements)) == 0

    ## The journal entry is balanced:
    journal.validate()


def test_journal_entry_validation() -> None:
    coa = COA()
    assets, revenues = coa.find(Code("1")), coa.find(Code("4"))
    assert assets is not None
    assert revenues is not None

    journal = JournalEntry(DATE, "Sale", "source")
    journal.post(DATE, assets, Quantity(Decimal(100)))
    journal.post(DATE, revenues, Quantity(Decimal(99)))

    ## NOTE: The balance is checked with an assertion as of v0.1.1. Therefore, the error raised is an assertion error,
    ## and there is no check at all if Python runs with assertions disabled.
    with pytest.raises(AssertionError, match=r"^Total Debits and Credits are not equal: 100 != 99$"):
        journal.validate()

    ## A decrement in assets is a credit which restores the balance:
    journal.post(DATE, assets, Quantity(Decimal(-1)))
    assert [(p.direction, p.amount, p.is_credit) for p in journal.postings][-1] == (Direction.DEC, Decimal(1), True)
    journal.validate()
