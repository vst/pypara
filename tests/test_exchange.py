"""Pins the behaviour of foreign exchange rates, the rate service contract and conversions of monetary values."""

import datetime
from collections.abc import Iterable, Iterator
from decimal import Decimal
from typing import get_args, get_origin

import pytest

from pypara.commons.errors import ProgrammingError
from pypara.currencies import Currencies, Currency
from pypara.exchange import FXRate, FXRateLookupError, FXRateService
from pypara.monetary import Money, NoMoney, NoPrice, Price, SomeMoney, SomePrice

EUR = Currencies["EUR"]
JPY = Currencies["JPY"]
USD = Currencies["USD"]

D1 = datetime.date(2020, 1, 1)
D2 = datetime.date(2020, 1, 2)


class StubFXRateService(FXRateService):
    """Provides an FX rate service which serves given rates and records queries it receives."""

    def __init__(self, rates: dict[tuple[Currency, Currency], Decimal]) -> None:
        """Initialize the service with rates to serve by currency pairs."""
        self.rates = rates
        self.calls: list[tuple[Currency, Currency, datetime.date, bool]] = []

    def query(self, ccy1: Currency, ccy2: Currency, asof: datetime.date, strict: bool = False) -> FXRate | None:
        self.calls.append((ccy1, ccy2, asof, strict))
        value = self.rates.get((ccy1, ccy2))
        return None if value is None else FXRate(ccy1, ccy2, asof, value)

    def queries(self, queries: Iterable[FXRateService.TQuery], strict: bool = False) -> Iterable[FXRate | None]:
        return [self.query(ccy1, ccy2, asof, strict) for ccy1, ccy2, asof in queries]


@pytest.fixture
def service() -> Iterator[StubFXRateService]:
    """Set the default FX rate service for the duration of the test."""
    previous = FXRateService.default
    stub = StubFXRateService({(EUR, USD): Decimal("1.105"), (USD, JPY): Decimal("109.455"), (USD, USD): Decimal(2)})
    FXRateService.default = stub
    yield stub
    FXRateService.default = previous


def test_lookup_error() -> None:
    error = FXRateLookupError(EUR, USD, D1)
    assert isinstance(error, LookupError)
    assert not isinstance(error, (KeyError, ValueError))
    assert (error.ccy1, error.ccy2, error.asof) == (EUR, USD, D1)
    assert str(error) == f"Foreign exchange rate for {EUR}/{USD} not found as of 2020-01-01"
    assert str(error).startswith("Foreign exchange rate for Currency(code='EUR', name='Euro', decimals=2, ")


def test_rate_is_a_named_tuple() -> None:
    rate = FXRate(EUR, USD, D1, Decimal(2))
    assert isinstance(rate, tuple)
    assert rate == (EUR, USD, D1, Decimal(2))
    assert (rate.ccy1, rate.ccy2, rate.date, rate.value) == (rate[0], rate[1], rate[2], rate[3]) == tuple(rate)
    assert rate == FXRate(EUR, USD, D1, Decimal("2.00"))
    assert hash(rate) == hash(FXRate(EUR, USD, D1, Decimal("2.00")))
    assert len({rate, FXRate(EUR, USD, D1, Decimal("2.00")), FXRate(EUR, USD, D2, Decimal(2))}) == 2

    with pytest.raises(AttributeError):
        rate.value = Decimal(3)  # type: ignore[misc]


def test_rate_inversion() -> None:
    rate = FXRate(EUR, USD, D1, Decimal(2))
    assert ~rate == FXRate(USD, EUR, D1, Decimal("0.5"))
    assert ~~rate == rate

    ## The value is inverted with the precision of the decimal context, hence a round trip may not be exact:
    third = FXRate(EUR, USD, D1, Decimal(3))
    assert str((~third).value) == "0.3333333333333333333333333333"
    assert str((~~third).value) == "3.000000000000000000000000000"
    assert (~~third).value == Decimal(3)

    seventh = FXRate(EUR, USD, D1, Decimal(7))
    assert (~~seventh).value != Decimal(7)


def test_rate_smart_constructor() -> None:
    assert FXRate.of(EUR, USD, D1, Decimal(2)) == FXRate(EUR, USD, D1, Decimal(2))
    assert FXRate.of(EUR, EUR, D1, Decimal("1.00")) == FXRate(EUR, EUR, D1, Decimal(1))

    with pytest.raises(ValueError, match=r"^CCY/1 must be of type `Currency`\.$"):
        FXRate.of("EUR", USD, D1, Decimal(2))  # type: ignore[arg-type]

    with pytest.raises(ValueError, match=r"^CCY/2 must be of type `Currency`\.$"):
        FXRate.of(EUR, "USD", D1, Decimal(2))  # type: ignore[arg-type]

    with pytest.raises(ValueError, match=r"^FX rate value can not be equal to or less than `zero`\.$"):
        FXRate.of(EUR, USD, D1, Decimal(0))

    with pytest.raises(ValueError, match=r"^FX rate value can not be equal to or less than `zero`\.$"):
        FXRate.of(EUR, USD, D1, Decimal(-1))

    with pytest.raises(ValueError, match=r"^FX rate to the same currency must be `one`\.$"):
        FXRate.of(EUR, EUR, D1, Decimal(2))


def test_rate_smart_constructor_does_not_check_date_and_value_types() -> None:
    ## NOTE: Types of the date and the value are not checked as of v0.1.1 although the implementation intends to.
    date: object = FXRate.of(EUR, USD, "2020-01-01", Decimal(2)).date  # type: ignore[arg-type]
    assert date == "2020-01-01"

    value: object = FXRate.of(EUR, USD, D1, 2).value  # type: ignore[arg-type]
    assert type(value) is int


def test_service_contract() -> None:
    assert FXRateService.default is None
    assert get_origin(FXRateService.TQuery) is tuple
    assert get_args(FXRateService.TQuery) == (Currency, Currency, datetime.date)

    ## The service is abstract:
    with pytest.raises(TypeError, match="abstract"):
        FXRateService()  # type: ignore[abstract]

    ## Both query methods must be implemented:
    assert sorted(FXRateService.__abstractmethods__) == ["queries", "query"]


def test_conversion_requires_default_service() -> None:
    assert FXRateService.default is None

    with pytest.raises(ProgrammingError, match=r"^Did you implement and set the default FX rate service\?$"):
        Money.of(EUR, Decimal(1), D1).convert(USD)

    with pytest.raises(ProgrammingError, match=r"^Did you implement and set the default FX rate service\?$"):
        Price.of(EUR, Decimal(1), D1).convert(USD)

    ## Undefined values do not need the service:
    assert NoMoney.convert(USD) is NoMoney
    assert NoPrice.convert(USD) is NoPrice


def test_money_conversion(service: StubFXRateService) -> None:
    money = Money.of(EUR, Decimal("100.00"), D1)

    ## The value date is the date of conversion by default, the result is in the target currency:
    assert money.convert(USD) == SomeMoney(USD, Decimal("110.50"), D1)
    assert service.calls == [(EUR, USD, D1, False)]

    ## The date of conversion is carried forward as the value date:
    assert money.convert(USD, D2) == SomeMoney(USD, Decimal("110.50"), D2)
    assert money.convert(USD, asof=D2, strict=True) == SomeMoney(USD, Decimal("110.50"), D2)
    assert service.calls[1:] == [(EUR, USD, D2, False), (EUR, USD, D2, True)]


def test_money_conversion_quantizes_to_target_currency(service: StubFXRateService) -> None:
    assert service.rates[(USD, JPY)] == Decimal("109.455")

    ## Yen has no minor units, results are rounded half-to-even:
    converted = [Money.of(USD, Decimal(qty), D1).convert(JPY).qty_or_none() for qty in ("1.00", "100.00", "0.01")]
    assert [str(qty) for qty in converted] == ["109", "10946", "1"]

    ## US Dollar has two decimals:
    assert str(Money.of(EUR, Decimal("0.05"), D1).convert(USD).qty_or_none()) == "0.06"
    assert str(Money.of(EUR, Decimal("0.03"), D1).convert(USD).qty_or_none()) == "0.03"


def test_money_conversion_to_same_currency_queries_the_service(service: StubFXRateService) -> None:
    ## NOTE: The service is consulted even if the target currency is the currency of the value as of v0.1.1. Whatever
    ## rate the service returns is applied.
    assert Money.of(USD, Decimal("1.00"), D1).convert(USD) == SomeMoney(USD, Decimal("2.00"), D1)
    assert service.calls == [(USD, USD, D1, False)]


def test_money_conversion_without_rate(service: StubFXRateService) -> None:
    money = Money.of(JPY, Decimal(100), D1)

    ## Undefined money is returned unless strict:
    assert money.convert(USD) is NoMoney
    assert money.convert(USD, strict=False) is NoMoney

    ## Otherwise, a lookup error is raised:
    with pytest.raises(FXRateLookupError) as excinfo:
        money.convert(USD, strict=True)
    assert (excinfo.value.ccy1, excinfo.value.ccy2, excinfo.value.asof) == (JPY, USD, D1)

    with pytest.raises(FXRateLookupError) as excinfo:
        money.convert(USD, D2, strict=True)
    assert excinfo.value.asof == D2

    assert service.calls == [(JPY, USD, D1, False), (JPY, USD, D1, False), (JPY, USD, D1, True), (JPY, USD, D2, True)]


def test_price_conversion(service: StubFXRateService) -> None:
    price = Price.of(EUR, Decimal("100.00"), D1)

    ## Prices are not quantized:
    assert price.convert(USD) == SomePrice(USD, Decimal("110.50000"), D1)
    assert str(price.convert(USD).qty_or_none()) == "110.50000"
    assert str(Price.of(USD, Decimal("0.01"), D1).convert(JPY).qty_or_none()) == "1.09455"

    ## The date of conversion is carried forward as the value date:
    assert price.convert(USD, D2) == SomePrice(USD, Decimal("110.5"), D2)
    assert service.calls == [(EUR, USD, D1, False), (EUR, USD, D1, False), (USD, JPY, D1, False), (EUR, USD, D2, False)]


def test_price_conversion_without_rate(service: StubFXRateService) -> None:
    price = Price.of(JPY, Decimal(100), D1)
    assert price.convert(USD) is NoPrice

    with pytest.raises(FXRateLookupError) as excinfo:
        price.convert(USD, strict=True)
    assert (excinfo.value.ccy1, excinfo.value.ccy2, excinfo.value.asof) == (JPY, USD, D1)
    assert service.calls == [(JPY, USD, D1, False), (JPY, USD, D1, True)]


def test_undefined_values_do_not_query_the_service(service: StubFXRateService) -> None:
    assert NoMoney.convert(USD) is NoMoney
    assert NoMoney.convert(USD, D1, strict=True) is NoMoney
    assert NoPrice.convert(USD) is NoPrice
    assert NoPrice.convert(USD, D1, strict=True) is NoPrice
    assert service.calls == []


def test_errors_of_the_service_propagate(service: StubFXRateService) -> None:
    class BrokenFXRateService(StubFXRateService):
        def query(self, ccy1: Currency, ccy2: Currency, asof: datetime.date, strict: bool = False) -> FXRate | None:
            raise AttributeError(ccy1.code + ccy2.code + str(asof) + str(strict))

    assert service.calls == []
    FXRateService.default = BrokenFXRateService({})

    ## NOTE: Attribute errors raised by the service are passed through as they are:
    with pytest.raises(AttributeError, match=r"^EURUSD2020-01-01False$"):
        Money.of(EUR, Decimal(1), D1).convert(USD)

    with pytest.raises(AttributeError, match=r"^EURUSD2020-01-01True$"):
        Price.of(EUR, Decimal(1), D1).convert(USD, strict=True)
