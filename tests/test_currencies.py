"""Pins the behaviour of currencies and the currency registry."""

import dataclasses
import pathlib
from decimal import Decimal

import pytest

from pypara.commons.errors import ProgrammingError
from pypara.currencies import Currencies, Currency, CurrencyLookupError, CurrencyRegistry, CurrencyType

#: Defines the path to the file which lists currencies as of v0.1.1: code, name, decimals and type.
BASELINE = pathlib.Path(__file__).parent / "data" / "currencies-v0.1.1.tsv"

#: Defines currencies which have been added since v0.1.1: code, name, decimals and type.
ADDED = [
    ("XSO", "Solana", -1, CurrencyType.CRYPTO),
]


def read_baseline() -> list[tuple[str, str, int, str]]:
    """Return currencies as of v0.1.1 as tuples of code, name, decimals and name of type."""
    lines = BASELINE.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "code\tname\tdecimals\ttype"
    rows = [line.split("\t") for line in lines[1:]]
    return [(code, name, int(decimals), ctype) for code, name, decimals, ctype in rows]


def test_order() -> None:
    ## Get two currency instances:
    ccy1 = Currencies["USD"]
    ccy2 = Currencies["EUR"]

    ## Test:
    assert ccy1 == Currencies["USD"]
    assert ccy1 > ccy2
    assert sorted([ccy1, ccy2]) == [ccy2, ccy1]


def test_baseline_currencies_are_intact() -> None:
    ## NOTE: Consumers persist currency codes. A currency which is removed or renamed can not be read back, and a
    ## change in its number of decimals changes how its monetary values are quantized. Therefore, currencies can be
    ## added to the registry, but currencies as of v0.1.1 must stay as they are.
    baseline = read_baseline()
    assert len(baseline) == 188
    assert len({code for code, _, _, _ in baseline}) == 188

    for code, name, decimals, ctype in baseline:
        currency = Currencies[code]
        assert (currency.code, currency.name, currency.decimals, currency.type.name) == (code, name, decimals, ctype)


@pytest.mark.parametrize(("code", "name", "decimals", "ctype"), ADDED)
def test_added_currencies(code: str, name: str, decimals: int, ctype: CurrencyType) -> None:
    currency = Currencies[code]
    assert (currency.code, currency.name, currency.decimals, currency.type) == (code, name, decimals, ctype)
    assert code not in {baseline[0] for baseline in read_baseline()}


def test_registry_consists_of_baseline_and_added_currencies() -> None:
    assert sorted(Currencies.codes) == sorted([*(row[0] for row in read_baseline()), *(row[0] for row in ADDED)])


def test_solana() -> None:
    ## NOTE: `XSO` is the code which Bloomberg uses for Solana. The native precision of Solana is 9 decimals. As with
    ## other crypto currencies, the number of decimals is not fixed and quantities are quantized to 12 decimals.
    solana = Currencies["XSO"]
    assert solana.quantizer.as_tuple() == (0, (0,), -12)
    assert str(solana.quantize(Decimal("1.000000001"))) == "1.000000001000"
    assert str(solana.quantize(Decimal("1.0000000000005"))) == "1.000000000000"
    assert str(solana.quantize(Decimal("1.0000000000015"))) == "1.000000000002"

    ## It is sorted between its neighbours in the listings:
    index = Currencies.codes.index("XSO")
    assert Currencies.codes[index - 1 : index + 2] == ["XRP", "XSO", "XSU"]


def test_registry_listings() -> None:
    assert len(Currencies) == len(Currencies.all) == len(Currencies.codes) == len(Currencies.codenames) >= 188

    ## Listings are sorted by currency code:
    assert Currencies.codes == sorted(Currencies.codes)
    assert Currencies.codes == [currency.code for currency in Currencies.all]
    assert Currencies.codenames == [(currency.code, currency.name) for currency in Currencies.all]

    ## Listings are plain lists:
    assert type(Currencies.all) is list
    assert type(Currencies.codes) is list
    assert type(Currencies.codenames) is list
    assert all(type(item) is tuple for item in Currencies.codenames)

    ## NOTE: Listings are not copies. The same list is returned each time.
    assert Currencies.all is Currencies.all
    assert Currencies.codes is Currencies.codes
    assert Currencies.codenames is Currencies.codenames


def test_registry_lookups() -> None:
    usd = Currencies["USD"]
    assert (usd.code, usd.name, usd.decimals, usd.type) == ("USD", "US Dollar", 2, CurrencyType.MONEY)

    assert "USD" in Currencies
    assert Currencies.has("USD")
    assert Currencies.get("USD") is usd
    assert Currencies.get("USD", Currencies["EUR"]) is usd

    ## Lookups are case-sensitive and exact:
    for code in ("usd", " USD", "US", "", "XXX"):
        assert code not in Currencies
        assert not Currencies.has(code)
        assert Currencies.get(code) is None
        assert Currencies.get(code, usd) is usd

        with pytest.raises(CurrencyLookupError) as excinfo:
            Currencies[code]
        assert excinfo.value.code == code
        assert str(excinfo.value) == f"Currency identified by code '{code}' does not exist"


def test_lookup_error() -> None:
    error = CurrencyLookupError("XXX")
    assert isinstance(error, LookupError)
    assert not isinstance(error, (KeyError, ValueError))
    assert error.code == "XXX"
    assert error.args == ("Currency identified by code 'XXX' does not exist",)


def test_registry_is_a_singleton() -> None:
    assert type(Currencies) is CurrencyRegistry


def test_registry_refuses_registration_out_of_context() -> None:
    with Currencies as register:
        pass

    with pytest.raises(ProgrammingError, match=r"^Can not create currencies outside registry context\.$"):
        register(Currency.of("ZZZ", "Test Currency", 2, CurrencyType.ALTERNATIVE))

    assert "ZZZ" not in Currencies


def test_registry_refuses_duplicates() -> None:
    size = len(Currencies)

    with (
        Currencies as register,
        pytest.raises(ValueError, match=r"^Currency USD is already registered\.$"),
    ):
        register(Currency.of("USD", "Another US Dollar", 2, CurrencyType.MONEY))

    assert len(Currencies) == size
    assert Currencies["USD"].name == "US Dollar"


def test_currency_types() -> None:
    assert {ctype.name: ctype.value for ctype in CurrencyType} == {
        "MONEY": "Money",
        "METAL": "Precious Metal",
        "CRYPTO": "Crypto Currency",
        "ALTERNATIVE": "Alternative",
    }


def test_currency_is_a_frozen_hashable_value() -> None:
    usd1 = Currency.of("USD", "US Dollar", 2, CurrencyType.MONEY)
    usd2 = Currency.of("USD", "US Dollar", 2, CurrencyType.MONEY)

    ## Currencies are compared by all their fields:
    assert usd1 == usd2 == Currencies["USD"]
    assert hash(usd1) == hash(usd2) == hash(Currencies["USD"]) == usd1.hashcache
    assert usd1 != Currency.of("USD", "US Dollars", 2, CurrencyType.MONEY)
    assert usd1 != Currency.of("USD", "US Dollar", 3, CurrencyType.MONEY)
    assert usd1 != Currency.of("USD", "US Dollar", 2, CurrencyType.ALTERNATIVE)
    assert usd1 != "USD"
    assert len({usd1, usd2, Currencies["USD"], Currencies["EUR"]}) == 2

    with pytest.raises(dataclasses.FrozenInstanceError):
        usd1.name = "Dollar"  # type: ignore[misc]

    ## Fields are in this order, which is also the order for comparisons:
    assert [field.name for field in dataclasses.fields(Currency)] == [
        "code",
        "name",
        "decimals",
        "type",
        "quantizer",
        "hashcache",
    ]


@pytest.mark.parametrize(
    ("decimals", "exponent", "value", "expected"),
    [
        (2, -2, "1.005", "1.00"),
        (2, -2, "1.015", "1.02"),
        (2, -2, "-1.015", "-1.02"),
        (3, -3, "1.0005", "1.000"),
        (0, 0, "0.5", "0"),
        (0, 0, "1.5", "2"),
        (-1, -12, "1.0000000000005", "1.000000000000"),
        (-1, -12, "1.0000000000015", "1.000000000002"),
    ],
)
def test_currency_quantization(decimals: int, exponent: int, value: str, expected: str) -> None:
    ## NOTE: Currencies without a fixed number of decimals (-1) are quantized to 12 decimals.
    currency = Currency.of("ZZZ", "Test Currency", decimals, CurrencyType.ALTERNATIVE)
    assert currency.quantizer.as_tuple() == (0, (0,), exponent)
    assert str(currency.quantize(Decimal(value))) == expected


@pytest.mark.parametrize(
    ("code", "name", "decimals", "ctype", "message"),
    [
        (1, "Name", 2, CurrencyType.MONEY, "Currency code must be a string"),
        ("ZZ1", "Name", 2, CurrencyType.MONEY, "Currency code must contain only alphabetic characters"),
        ("ZZ-Z", "Name", 2, CurrencyType.MONEY, "Currency code must contain only alphabetic characters"),
        ("", "Name", 2, CurrencyType.MONEY, "Currency code must contain only alphabetic characters"),
        ("zzz", "Name", 2, CurrencyType.MONEY, "Currency code must be all uppercase"),
        ("ZZZ", 1, 2, CurrencyType.MONEY, "Currency name must be a string"),
        ("ZZZ", "", 2, CurrencyType.MONEY, "Currency name can not be empty"),
        ("ZZZ", " Name", 2, CurrencyType.MONEY, "Trim the currency name"),
        ("ZZZ", "Name ", 2, CurrencyType.MONEY, "Trim the currency name"),
        ("ZZZ", "Name", "2", CurrencyType.MONEY, "Number of decimals must be an integer"),
        ("ZZZ", "Name", -2, CurrencyType.MONEY, "Number of decimals can not be less than -1"),
        ("ZZZ", "Name", 2, "MONEY", "Currency Type must be of type `CurrencyType`"),
    ],
)
def test_currency_smart_constructor_refuses_invalid_values(
    code: str, name: str, decimals: int, ctype: CurrencyType, message: str
) -> None:
    with pytest.raises(ProgrammingError) as excinfo:
        Currency.of(code, name, decimals, ctype)
    assert str(excinfo.value) == message


def test_currency_smart_constructor_accepts_codes_of_any_length() -> None:
    assert Currency.of("Z", "Name", 2, CurrencyType.MONEY).code == "Z"
    assert Currency.of("ZZZZZZZZZZZZZZZZZZZZ", "Name", 2, CurrencyType.MONEY).code == "ZZZZZZZZZZZZZZZZZZZZ"
