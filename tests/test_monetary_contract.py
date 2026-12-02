"""Pins the parts of the contract of monetary value objects which other tests do not cover."""

import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

import pytest

from pypara import monetary
from pypara.currencies import Currencies
from pypara.monetary import (
    IncompatibleCurrencyError,
    MonetaryOperationException,
    Money,
    NoMoney,
    NoneMoney,
    NonePrice,
    NoPrice,
    Price,
    SomeMoney,
    SomePrice,
)

if TYPE_CHECKING:
    from collections.abc import Callable

EUR = Currencies["EUR"]
USD = Currencies["USD"]
DATE = datetime.date(2020, 1, 1)


def test_public_names() -> None:
    assert sorted(monetary.__all__) == [
        "IncompatibleCurrencyError",
        "MonetaryOperationException",
        "Money",
        "NoMoney",
        "NoPrice",
        "NoneMoney",
        "NonePrice",
        "Price",
        "SomeMoney",
        "SomePrice",
    ]


def test_undefined_values_are_singletons() -> None:
    assert type(NoMoney) is NoneMoney
    assert type(NoPrice) is NonePrice
    assert Money.na() is NoMoney
    assert Price.na() is NoPrice
    assert Money.of(None, Decimal(1), DATE) is NoMoney
    assert Money.of(USD, None, DATE) is NoMoney
    assert Money.of(USD, Decimal(1), None) is NoMoney
    assert Price.of(None, Decimal(1), DATE) is NoPrice
    assert Price.of(USD, None, DATE) is NoPrice
    assert Price.of(USD, Decimal(1), None) is NoPrice


def test_defined_values_are_tuples() -> None:
    money = Money.of(USD, Decimal("1.005"), DATE)
    assert type(money) is SomeMoney
    assert isinstance(money, tuple)
    assert tuple(money) == (USD, Decimal("1.00"), DATE)

    price = Price.of(USD, Decimal("1.005"), DATE)
    assert type(price) is SomePrice
    assert isinstance(price, tuple)
    assert tuple(price) == (USD, Decimal("1.005"), DATE)


@pytest.mark.parametrize(
    "value",
    [Money.of(USD, Decimal(1), DATE), Price.of(USD, Decimal(1), DATE), NoMoney, NoPrice],
    ids=["SomeMoney", "SomePrice", "NoneMoney", "NonePrice"],
)
def test_values_are_not_hashable(value: Money | Price) -> None:
    ## NOTE: Monetary value objects define equality but not a hash as of v0.1.1. Hence, they can not be used as
    ## dictionary keys or as members of sets although they are immutable.
    assert type(value).__hash__ is None

    with pytest.raises(TypeError, match=r"unhashable type: "):
        hash(value)

    ## NOTE: The message for set elements and dictionary keys is more elaborate as of Python 3.14.
    with pytest.raises(TypeError, match=r"unhashable type: "):
        {value}  # noqa: B018


def test_equality_of_money_and_price() -> None:
    money = SomeMoney(USD, Decimal(1), DATE)
    price = SomePrice(USD, Decimal(1), DATE)
    assert tuple(money) == tuple(price)

    ## Money and price are different things even if they carry the same information:
    assert not (money == price)  # noqa: SIM201
    assert not (price == money)  # noqa: SIM201

    ## NOTE: Monetary value objects define equality but not inequality as of v0.1.1. Inequality is therefore
    ## inherited from tuples, which compares fields only. Hence, money and price which carry the same information
    ## are neither equal nor unequal.
    assert not (money != price)  # noqa: SIM202
    assert not (price != money)  # noqa: SIM202

    ## Otherwise, equality and inequality are consistent:
    assert money == SomeMoney(USD, Decimal("1.00"), DATE)
    assert not (money != SomeMoney(USD, Decimal("1.00"), DATE))  # noqa: SIM202
    assert money != SomeMoney(USD, Decimal(2), DATE)
    assert money != SomePrice(USD, Decimal(2), DATE)

    ## Undefined values are equal to themselves only:
    assert NoMoney == Money.na()
    assert NoPrice == Price.na()
    assert NoMoney != NoPrice
    assert NoMoney != money
    assert money != NoMoney
    assert NoPrice != price
    assert price != NoPrice


def test_incompatible_currency_error() -> None:
    assert issubclass(IncompatibleCurrencyError, ValueError)

    error = IncompatibleCurrencyError(USD, EUR)
    assert (error.ccy1, error.ccy2, error.operation) == (USD, EUR, "<Unspecified>")
    assert str(error) == "USD vs EUR are incompatible for operation '<Unspecified>'."

    usd, eur = Money.of(USD, Decimal(1), DATE), Money.of(EUR, Decimal(1), DATE)
    cases: list[tuple[str, Callable[[], object]]] = [
        ("addition", lambda: usd + eur),
        ("subtraction", lambda: usd - eur),
        ("< comparison", lambda: usd < eur),
        ("<= comparison", lambda: usd <= eur),
        ("> comparison", lambda: usd > eur),
        (">= comparison", lambda: usd >= eur),
    ]
    for operation, attempt in cases:
        with pytest.raises(IncompatibleCurrencyError) as excinfo:
            attempt()
        assert (excinfo.value.ccy1, excinfo.value.ccy2, excinfo.value.operation) == (USD, EUR, operation)
        assert str(excinfo.value) == f"USD vs EUR are incompatible for operation '{operation}'."


def test_monetary_operation_exception() -> None:
    ## NOTE: The exception is part of the public interface under this name, although nothing raises it as of v0.1.1.
    assert issubclass(MonetaryOperationException, TypeError)
    assert MonetaryOperationException.__name__ == "MonetaryOperationException"


def test_undefined_values_have_no_numeric_value() -> None:
    for value in (NoMoney, NoPrice):
        with pytest.raises(TypeError, match=r"^Undefined monetary values do not have quantity information\.$"):
            float(value)
        with pytest.raises(TypeError, match=r"^Undefined monetary values do not have quantity information\.$"):
            int(value)
        assert bool(value) is False
