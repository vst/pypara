"""Pins the behaviour of numeric helpers which is not covered by the doctests of the module."""

import sys
from decimal import Decimal

import pytest

from pypara.commons import numbers
from pypara.commons.numbers import (
    CENT,
    HUNDRED,
    ONE,
    ZERO,
    Amount,
    MaxPrecision,
    MaxPrecisionQuantizer,
    NaturalNumber,
    PositiveInteger,
    Quantity,
    Quantizer2,
    Quantizer4,
    Quantizer8,
    Quantizer12,
    isum,
    make_quantize_func,
    make_quantizer,
    normalize,
    quantize2,
    quantize4,
    quantize8,
    quantize12,
    sign,
    weirdiv,
)


def digits(value: Decimal) -> tuple[int, tuple[int, ...], int | str]:
    """Return the sign, digits and exponent of the decimal value."""
    return value.as_tuple().sign, value.as_tuple().digits, value.as_tuple().exponent


def test_public_names() -> None:
    assert sorted(numbers.__all__) == [
        "Amount",
        "CENT",
        "DecimalLike",
        "HUNDRED",
        "MaxPrecision",
        "MaxPrecisionQuantizer",
        "NaturalNumber",
        "Numeric",
        "ONE",
        "PositiveInteger",
        "Quantity",
        "Quantizer12",
        "Quantizer2",
        "Quantizer4",
        "Quantizer8",
        "ZERO",
        "isum",
        "make_quantizer",
        "quantize12",
        "quantize2",
        "quantize4",
        "quantize8",
        "sign",
    ]
    assert all(hasattr(numbers, name) for name in numbers.__all__)

    ## NOTE: Following functions are used by consumers although they are not listed as public names:
    for name in ("normalize", "weirdiv", "make_quantize_func"):
        assert callable(getattr(numbers, name))


def test_constants() -> None:
    ## Constants are pinned with their exponents, because exponents propagate in decimal arithmetic:
    assert digits(ZERO) == (0, (0,), 0)
    assert digits(ONE) == (0, (1,), 0)
    assert digits(HUNDRED) == (0, (1, 0, 0), 0)
    assert digits(CENT) == (0, (1,), -2)
    assert MaxPrecision == 12
    assert MaxPrecisionQuantizer == Quantizer12


@pytest.mark.parametrize(
    ("precision", "expected"),
    [
        (0, "0."),
        (1, "0.0"),
        (2, "0.00"),
        (4, "0.0000"),
        (8, "0.00000000"),
        (12, "0.000000000000"),
    ],
)
def test_make_quantizer(precision: int, expected: str) -> None:
    assert digits(make_quantizer(precision)) == digits(Decimal(expected)) == (0, (0,), -precision)


def test_quantizers() -> None:
    assert [digits(q) for q in (Quantizer2, Quantizer4, Quantizer8, Quantizer12)] == [
        (0, (0,), -2),
        (0, (0,), -4),
        (0, (0,), -8),
        (0, (0,), -12),
    ]


def test_quantize_functions() -> None:
    value = Decimal("1.2345678901234567")
    assert str(quantize2(value)) == "1.23"
    assert str(quantize4(value)) == "1.2346"
    assert str(quantize8(value)) == "1.23456789"
    assert str(quantize12(value)) == "1.234567890123"
    assert str(make_quantize_func(Quantizer2)(Decimal(1))) == "1.00"

    ## Rounding is half-to-even as per the default decimal context:
    assert [str(quantize2(Decimal(x))) for x in ("0.005", "0.015", "0.025", "-0.005", "-0.015")] == [
        "0.00",
        "0.02",
        "0.02",
        "-0.00",
        "-0.02",
    ]


def test_natural_number_and_positive_integer_are_plain_integers() -> None:
    ## NOTE: Both are new types for static analysis only. Their instances are plain integers at runtime.
    assert type(NaturalNumber(0)) is int
    assert type(NaturalNumber(1)) is int
    assert type(PositiveInteger(1)) is int
    assert not isinstance(NaturalNumber(1), NaturalNumber)
    assert not isinstance(PositiveInteger(1), PositiveInteger)
    assert NaturalNumber(42) == 42
    assert PositiveInteger(42) == 42


def test_natural_number_and_positive_integer_refuse_invalid_values() -> None:
    ## NOTE: Values are checked with assertions as of v0.1.1. Therefore, the error raised is an assertion error, and
    ## there is no check at all if Python runs with assertions disabled.
    with pytest.raises(AssertionError):
        NaturalNumber(-1)
    with pytest.raises(AssertionError):
        PositiveInteger(0)
    with pytest.raises(AssertionError):
        PositiveInteger(-1)


def test_amount_and_quantity_are_plain_decimals() -> None:
    assert type(Amount(ONE)) is Decimal
    assert type(Quantity(ONE)) is Decimal
    assert Amount(ONE) is ONE


def test_isum() -> None:
    assert isum([]) is ZERO
    assert isum([], ONE) is ONE
    assert isum([ONE, ONE]) == Decimal(2)
    assert isum([ONE, ONE], HUNDRED) == Decimal(102)
    assert isum(iter([CENT, CENT])) == Decimal("0.02")

    ## NOTE: A start value of zero is disregarded, hence it does not contribute its exponent to the result:
    assert str(isum([ONE], Decimal("0.00"))) == "1"
    assert str(isum([ONE], Decimal("1.00"))) == "2.00"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1, 1),
        (0, 0),
        (-1, -1),
        (0.5, 1),
        (-0.5, -1),
        (0.0, 0),
        (-0.0, 0),
    ],
)
def test_sign_of_integers_and_floats(value: float, expected: int) -> None:
    assert sign(value) == expected
    assert type(sign(value)) is int


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("0.01", 1),
        ("-0.01", -1),
        ("0.00", 0),
        ("-0.00", 0),
        ("1E+10", 1),
        ("-1E-10", -1),
    ],
)
def test_sign_of_decimals(value: str, expected: int) -> None:
    assert sign(Decimal(value)) == expected
    assert type(sign(Decimal(value))) is int


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("0", "0"),
        ("0.00", "0"),
        ("-0.00", "-0"),
        ("1.00", "1"),
        ("100", "100"),
        ("1E+2", "100"),
        ("100.00", "100"),
        ("1.10", "1.1"),
        ("1.1000", "1.1"),
        ("0.0010", "0.001"),
        ("-12.3400", "-12.34"),
        ("1234567.8900", "1234567.89"),
    ],
)
def test_normalize(value: str, expected: str) -> None:
    assert str(normalize(Decimal(value))) == expected


def test_weirdiv() -> None:
    huge = Decimal(sys.float_info.max)

    ## No or zero dividend:
    assert weirdiv(None, None) is ZERO
    assert weirdiv(None, ONE) is ZERO
    assert weirdiv(ZERO, ONE) is ZERO
    assert weirdiv(Decimal("0.00"), None) is ZERO

    ## No or zero divisor:
    assert weirdiv(ONE, None) == huge
    assert weirdiv(ONE, ZERO) == huge
    assert weirdiv(-ONE, None) == huge.copy_negate()
    assert weirdiv(-ONE, Decimal("0.00")) == huge.copy_negate()

    ## NOTE: The huge value has many more digits than the precision of the default decimal context, therefore
    ## any arithmetic on it is rounded:
    assert -huge != huge.copy_negate()

    ## Proper division:
    assert weirdiv(Decimal(9), Decimal(3)) == Decimal(3)
    assert weirdiv(Decimal(1), Decimal(3)) == Decimal(1) / Decimal(3)
    assert weirdiv(Decimal(-1), Decimal(4)) == Decimal("-0.25")
