"""Pins the behaviour of date/time helpers which is not covered by the doctests of the module."""

import dataclasses
import datetime
from itertools import islice

import pytest
from dateutil.parser import ParserError

from pypara.commons import zeitgeist
from pypara.commons.numbers import NaturalNumber, PositiveInteger
from pypara.commons.zeitgeist import (
    Date,
    DateRange,
    DateTime,
    OpenDateRange,
    Time,
    TimeDelta,
    ensure_date,
    ensure_datetime,
    get_month_end,
    get_month_start,
    get_now,
    get_period_starts,
    get_prev_weekday,
    get_prev_year_end,
    get_quarter_end,
    get_quarter_end_stream,
    get_quarter_start,
    get_today,
    get_tomorrow,
    get_week_end,
    get_week_start,
    get_year_end,
    get_year_half_end,
    get_year_half_start,
    get_year_start,
    get_yesterday,
    make_financial_periods,
)


def test_aliases_are_standard_library_types() -> None:
    assert Date is datetime.date
    assert DateTime is datetime.datetime
    assert Time is datetime.time
    assert TimeDelta is datetime.timedelta


def test_public_names() -> None:
    assert sorted(zeitgeist.__all__) == [
        "Date",
        "DateRange",
        "DateTime",
        "FinancialPeriods",
        "OpenDateRange",
        "PeriodStarts",
        "Time",
        "TimeDelta",
        "ensure_date",
        "ensure_datetime",
        "get_month_end",
        "get_month_start",
        "get_now",
        "get_period_starts",
        "get_prev_weekday",
        "get_prev_year_end",
        "get_quarter_end",
        "get_quarter_end_stream",
        "get_quarter_start",
        "get_today",
        "get_tomorrow",
        "get_week_end",
        "get_week_start",
        "get_year_end",
        "get_year_half_end",
        "get_year_half_start",
        "get_year_start",
        "get_yesterday",
        "make_financial_periods",
    ]
    assert all(hasattr(zeitgeist, name) for name in zeitgeist.__all__)


def test_now_and_today_are_naive_and_local() -> None:
    ## NOTE: Current date and time are taken from the local clock without any timezone information.
    now = get_now()
    assert type(now) is datetime.datetime
    assert now.tzinfo is None
    assert abs(datetime.datetime.now() - now) < datetime.timedelta(minutes=1)

    today = get_today()
    assert type(today) is datetime.date
    assert today in {datetime.date.today(), get_yesterday(datetime.date.today())}

    ## Fields can be replaced:
    assert get_now(year=1981, month=8, day=27, hour=18, minute=19, second=20, microsecond=1) == datetime.datetime(
        1981, 8, 27, 18, 19, 20, 1
    )
    assert get_today(year=1981, month=8, day=27) == datetime.date(1981, 8, 27)


def test_relative_dates_default_to_today() -> None:
    today = get_today()
    assert get_yesterday() == today - datetime.timedelta(days=1)
    assert get_tomorrow() == today + datetime.timedelta(days=1)
    assert get_prev_year_end() == datetime.date(today.year - 1, 12, 31)
    assert get_year_start() == datetime.date(today.year, 1, 1)
    assert get_year_end() == datetime.date(today.year, 12, 31)
    assert get_month_start() == today.replace(day=1)
    assert get_period_starts() == get_period_starts(today)
    assert get_prev_weekday() == get_prev_weekday(today)


@pytest.mark.parametrize(
    ("date", "expected"),
    [
        (datetime.date(2020, 2, 28), datetime.date(2020, 2, 27)),  # Friday
        (datetime.date(2020, 2, 29), datetime.date(2020, 2, 28)),  # Saturday
        (datetime.date(2020, 3, 1), datetime.date(2020, 2, 28)),  # Sunday
        (datetime.date(2020, 3, 2), datetime.date(2020, 2, 28)),  # Monday
        (datetime.date(2020, 3, 3), datetime.date(2020, 3, 2)),  # Tuesday
    ],
)
def test_prev_weekday(date: datetime.date, expected: datetime.date) -> None:
    assert get_prev_weekday(date) == expected
    assert expected.weekday() < 5


@pytest.mark.parametrize(
    ("date", "year", "half", "quarter", "month", "week"),
    [
        (
            datetime.date(2020, 2, 29),
            (datetime.date(2020, 1, 1), datetime.date(2020, 12, 31)),
            (datetime.date(2020, 1, 1), datetime.date(2020, 6, 30)),
            (datetime.date(2020, 1, 1), datetime.date(2020, 3, 31)),
            (datetime.date(2020, 2, 1), datetime.date(2020, 2, 29)),
            (datetime.date(2020, 2, 24), datetime.date(2020, 3, 1)),
        ),
        (
            datetime.date(2019, 12, 31),
            (datetime.date(2019, 1, 1), datetime.date(2019, 12, 31)),
            (datetime.date(2019, 7, 1), datetime.date(2019, 12, 31)),
            (datetime.date(2019, 10, 1), datetime.date(2019, 12, 31)),
            (datetime.date(2019, 12, 1), datetime.date(2019, 12, 31)),
            (datetime.date(2019, 12, 30), datetime.date(2020, 1, 5)),
        ),
        (
            datetime.date(2021, 7, 1),
            (datetime.date(2021, 1, 1), datetime.date(2021, 12, 31)),
            (datetime.date(2021, 7, 1), datetime.date(2021, 12, 31)),
            (datetime.date(2021, 7, 1), datetime.date(2021, 9, 30)),
            (datetime.date(2021, 7, 1), datetime.date(2021, 7, 31)),
            (datetime.date(2021, 6, 28), datetime.date(2021, 7, 4)),
        ),
    ],
)
def test_period_boundaries(
    date: datetime.date,
    year: tuple[datetime.date, datetime.date],
    half: tuple[datetime.date, datetime.date],
    quarter: tuple[datetime.date, datetime.date],
    month: tuple[datetime.date, datetime.date],
    week: tuple[datetime.date, datetime.date],
) -> None:
    assert (get_year_start(date), get_year_end(date)) == year
    assert (get_year_half_start(date), get_year_half_end(date)) == half
    assert (get_quarter_start(date), get_quarter_end(date)) == quarter
    assert (get_month_start(date), get_month_end(date)) == month
    assert (get_week_start(date), get_week_end(date)) == week
    assert get_period_starts(date) == {
        "year_start": year[0],
        "half_start": half[0],
        "quarter_start": quarter[0],
        "month_start": month[0],
        "week_start": week[0],
        "yesterday": date - datetime.timedelta(days=1),
    }
    assert list(get_period_starts(date)) == [
        "year_start",
        "half_start",
        "quarter_start",
        "month_start",
        "week_start",
        "yesterday",
    ]


def test_quarter_end_stream() -> None:
    ## The stream is infinite, descending and starts from the last quarter end before the quarter of the date:
    assert list(islice(get_quarter_end_stream(datetime.date(2020, 3, 31)), 6)) == [
        datetime.date(2019, 12, 31),
        datetime.date(2019, 9, 30),
        datetime.date(2019, 6, 30),
        datetime.date(2019, 3, 31),
        datetime.date(2018, 12, 31),
        datetime.date(2018, 9, 30),
    ]


def test_ensure_date_and_datetime() -> None:
    assert ensure_date(datetime.date(2015, 10, 10)) == datetime.date(2015, 10, 10)
    assert ensure_date(datetime.datetime(2015, 10, 10, 23, 59, 59)) == datetime.date(2015, 10, 10)
    assert ensure_date("2015-10-10T23:59:59") == datetime.date(2015, 10, 10)
    assert type(ensure_date(datetime.datetime(2015, 10, 10))) is datetime.date
    assert ensure_date("2015-10-10", day=11) == datetime.date(2015, 10, 11)

    assert ensure_datetime(datetime.date(2015, 10, 10)) == datetime.datetime(2015, 10, 10)
    assert ensure_datetime("2015-10-10T23:59:59") == datetime.datetime(2015, 10, 10, 23, 59, 59)


@pytest.mark.parametrize("func", [ensure_date, ensure_datetime])
def test_ensure_date_and_datetime_errors(func: object) -> None:
    assert callable(func)

    ## Unparsable strings raise a value error while handling the parser error:
    with pytest.raises(ValueError, match=r"^Can not parse value into a date/time object: A$") as excinfo:
        func("A")
    assert type(excinfo.value) is ValueError
    assert isinstance(excinfo.value.__context__, ParserError)

    ## Values of other types raise a value error, not a type error:
    with pytest.raises(ValueError, match=r"^Don't know how to convert value to date/time object: 1$") as excinfo:
        func(1)
    assert type(excinfo.value) is ValueError


def test_date_range_is_a_frozen_hashable_value() -> None:
    range1 = DateRange(datetime.date(2019, 1, 1), datetime.date(2019, 1, 3))
    range2 = DateRange(datetime.date(2019, 1, 1), datetime.date(2019, 1, 3))
    range3 = DateRange(datetime.date(2019, 1, 1), datetime.date(2019, 1, 4))

    assert range1 == range2
    assert range1 != range3
    assert hash(range1) == hash(range2)
    assert len({range1, range2, range3}) == 2

    with pytest.raises(dataclasses.FrozenInstanceError):
        range1.since = datetime.date(2018, 1, 1)  # type: ignore[misc]

    assert (range1.since, range1.until) == range1.endpoints == (datetime.date(2019, 1, 1), datetime.date(2019, 1, 3))
    assert list(range1) == [datetime.date(2019, 1, 1), datetime.date(2019, 1, 2), datetime.date(2019, 1, 3)]
    assert list(range1) == list(range1)


def test_date_range_refuses_inconsistent_endpoints() -> None:
    ## NOTE: The consistency of endpoints is checked with an assertion as of v0.1.1. Therefore, the error raised is
    ## an assertion error, and there is no check at all if Python runs with assertions disabled.
    with pytest.raises(AssertionError):
        DateRange(datetime.date(2019, 1, 2), datetime.date(2019, 1, 1))

    ## Smart constructors do not raise:
    assert DateRange.of(datetime.date(2019, 1, 2), datetime.date(2019, 1, 1)) is None
    assert DateRange.ordered(datetime.date(2019, 1, 2), datetime.date(2019, 1, 1)) == DateRange(
        datetime.date(2019, 1, 1), datetime.date(2019, 1, 2)
    )


def test_date_range_constructors() -> None:
    date = datetime.date(2020, 2, 29)
    assert DateRange.dtd(date).endpoints == (date, date)
    assert DateRange.mtd(date).endpoints == (datetime.date(2020, 2, 1), date)
    assert DateRange.ytd(date).endpoints == (datetime.date(2020, 1, 1), date)
    assert DateRange.year(PositiveInteger(2020)).endpoints == (datetime.date(2020, 1, 1), datetime.date(2020, 12, 31))
    assert DateRange.pivotal(date, NaturalNumber(1), NaturalNumber(1)).endpoints == (
        datetime.date(2019, 2, 28),
        datetime.date(2021, 2, 28),
    )
    assert DateRange.cover(DateRange.dtd(date), DateRange.year(PositiveInteger(2018))).endpoints == (
        datetime.date(2018, 1, 1),
        date,
    )
    assert DateRange.dtd(date).since_prev_year_end().endpoints == (datetime.date(2019, 12, 31), date)
    assert DateRange.dtd(date).since_prev_year_end(PositiveInteger(3), weekday=True).endpoints == (
        datetime.date(2017, 12, 29),
        date,
    )


def test_financial_periods() -> None:
    periods = make_financial_periods(datetime.date(2020, 2, 29), PositiveInteger(2))
    assert list(periods) == ["DTD", "MTD", "YTD", "2019", "2018"]
    assert {label: period.endpoints for label, period in periods.items()} == {
        "DTD": (datetime.date(2020, 2, 29), datetime.date(2020, 2, 29)),
        "MTD": (datetime.date(2020, 2, 1), datetime.date(2020, 2, 29)),
        "YTD": (datetime.date(2020, 1, 1), datetime.date(2020, 2, 29)),
        "2019": (datetime.date(2019, 1, 1), datetime.date(2019, 12, 31)),
        "2018": (datetime.date(2018, 1, 1), datetime.date(2018, 12, 31)),
    }


def test_open_date_range() -> None:
    start, end = datetime.date(2018, 1, 1), datetime.date(2018, 1, 3)

    both = OpenDateRange(start, end)
    assert (both.start, both.end) == both.endpoints == (start, end)
    assert (both.is_finite, both.has_start, both.has_end) == (True, True, True)
    assert list(both.range) == [start, datetime.date(2018, 1, 2), end]

    since = OpenDateRange(start)
    assert since.endpoints == (start, None)
    assert (since.is_finite, since.has_start, since.has_end) == (False, True, False)
    assert list(since.range) == []

    until = OpenDateRange(end=end)
    assert until.endpoints == (None, end)
    assert (until.is_finite, until.has_start, until.has_end) == (False, False, True)
    assert list(until.range) == []

    ## The range is empty if the start is later than the end, the order is not checked:
    assert list(OpenDateRange(end, start).range) == []

    ## Open date ranges are plain, mutable objects compared by identity:
    assert OpenDateRange(start, end) != OpenDateRange(start, end)
    mutable = OpenDateRange(start, end)
    mutable.start = None
    assert mutable.has_start is False
