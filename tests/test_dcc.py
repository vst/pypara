"""Pins the behaviour of day count conventions.

These tests are characterization tests: expected values have been produced by running :py:mod:`pypara.dcc` as of
pypara v0.1.1 over the cases defined in this module. They state what the library does, not necessarily what the
respective market convention prescribes. Known deviations are marked as such.

A change in any of the expected values means a change in accrued amounts computed by the consumers of this library.
Therefore, expected values must only be changed deliberately, along with a note in the changelog.
"""

import datetime
import hashlib
from decimal import Decimal

import pytest

from pypara.commons.numbers import ZERO
from pypara.currencies import Currencies
from pypara.dcc import DCC, DCCRegistry, DCCRegistryMachinery
from pypara.monetary import Money

#: Defines the type of a day count fraction calculation case: start, asof, end and frequency.
Case = tuple[datetime.date, datetime.date, datetime.date, Decimal | None]

#: Defines names of all day count conventions in the order of registration.
NAMES = [
    "Act/Act",
    "Act/Act (ICMA)",
    "Act/360",
    "Act/365F",
    "Act/365A",
    "Act/365L",
    "NL/365",
    "30/360 ISDA",
    "30E/360",
    "30E+/360",
    "30/360 German",
    "30/360 US",
]

#: Defines curated cases, each of which is of interest for at least one day count convention.
CASES: list[Case] = [
    (datetime.date(2007, 12, 28), datetime.date(2008, 2, 28), datetime.date(2008, 2, 28), None),  # into a leap year
    (datetime.date(2007, 12, 28), datetime.date(2008, 2, 29), datetime.date(2008, 2, 29), None),  # until a leap day
    (datetime.date(2007, 10, 31), datetime.date(2008, 11, 30), datetime.date(2008, 11, 30), None),  # from a 31st
    (datetime.date(2008, 2, 1), datetime.date(2009, 5, 31), datetime.date(2009, 5, 31), None),  # until a 31st
    (datetime.date(2011, 1, 31), datetime.date(2011, 2, 28), datetime.date(2011, 2, 28), None),  # 31st to end of Feb
    (datetime.date(2012, 1, 31), datetime.date(2012, 2, 29), datetime.date(2012, 2, 29), None),  # ditto, leap year
    (datetime.date(2011, 2, 28), datetime.date(2011, 3, 31), datetime.date(2011, 3, 31), None),  # end of Feb to 31st
    (datetime.date(2015, 8, 30), datetime.date(2015, 8, 31), datetime.date(2015, 8, 31), None),  # 30th to 31st
    (datetime.date(2019, 3, 2), datetime.date(2019, 9, 10), datetime.date(2020, 3, 2), None),  # asof before end
    (datetime.date(2019, 3, 2), datetime.date(2019, 9, 10), datetime.date(2020, 3, 2), Decimal(2)),  # with frequency
    (datetime.date(2020, 1, 1), datetime.date(2020, 1, 1), datetime.date(2020, 12, 31), None),  # nothing accrued yet
    (datetime.date(2016, 2, 29), datetime.date(2020, 2, 29), datetime.date(2020, 2, 29), None),  # leap day to leap day
]

#: Defines expected day count fractions and daily day count fractions for curated cases by day count convention.
EXPECTED: dict[str, list[tuple[str, str]]] = {
    "Act/Act": [
        ("0.1694288494647802979264915039", "0.0027322404371584699453551913"),
        ("0.1721610899019387678718466952", "0.0027322404371584699453551913"),
        ("1.082431319709559098734935250", "0.002732240437158469945355192"),
        ("1.326259450557676472789879482", "0.002739726027397260273972603"),
        ("0.07671232876712328767123287671", "0.00273972602739726027397260274"),
        ("0.07923497267759562841530054645", "0.00273224043715846994535519126"),
        ("0.08493150684931506849315068493", "0.00273972602739726027397260274"),
        ("0.002739726027397260273972602740", "0.002739726027397260273972602740"),
        ("0.5260273972602739726027397260", "0.0027397260273972602739726027"),
        ("0.5260273972602739726027397260", "0.0027397260273972602739726027"),
        ("0", "0"),
        ("4", "0.002732240437158469945355191"),
    ],
    "Act/Act (ICMA)": [
        ("1", "0.0161290322580645161290322581"),
        ("1", "0.0158730158730158730158730159"),
        ("1", "0.0025252525252525252525252525"),
        ("1", "0.0020618556701030927835051546"),
        ("1", "0.0357142857142857142857142857"),
        ("1", "0.0344827586206896551724137931"),
        ("1", "0.0322580645161290322580645161"),
        ("1", "1"),
        ("0.5245901639344262295081967213", "0.0027322404371584699453551912"),
        ("0.2622950819672131147540983606", "0.0013661202185792349726775956"),
        ("0", "0"),
        ("1", "0.0006844626967830253251197810"),
    ],
    "Act/360": [
        ("0.1722222222222222222222222222", "0.0027777777777777777777777778"),
        ("0.175", "0.0027777777777777777777777778"),
        ("1.1", "0.002777777777777777777777778"),
        ("1.347222222222222222222222222", "0.002777777777777777777777778"),
        ("0.07777777777777777777777777778", "0.00277777777777777777777777778"),
        ("0.08055555555555555555555555556", "0.00277777777777777777777777778"),
        ("0.08611111111111111111111111111", "0.00277777777777777777777777778"),
        ("0.002777777777777777777777777778", "0.002777777777777777777777777778"),
        ("0.5333333333333333333333333333", "0.0027777777777777777777777777"),
        ("0.5333333333333333333333333333", "0.0027777777777777777777777777"),
        ("0", "0"),
        ("4.058333333333333333333333333", "0.002777777777777777777777777"),
    ],
    "Act/365F": [
        ("0.1698630136986301369863013699", "0.0027397260273972602739726028"),
        ("0.1726027397260273972602739726", "0.0027397260273972602739726027"),
        ("1.084931506849315068493150685", "0.002739726027397260273972603"),
        ("1.328767123287671232876712329", "0.002739726027397260273972603"),
        ("0.07671232876712328767123287671", "0.00273972602739726027397260274"),
        ("0.07945205479452054794520547945", "0.00273972602739726027397260274"),
        ("0.08493150684931506849315068493", "0.00273972602739726027397260274"),
        ("0.002739726027397260273972602740", "0.002739726027397260273972602740"),
        ("0.5260273972602739726027397260", "0.0027397260273972602739726027"),
        ("0.5260273972602739726027397260", "0.0027397260273972602739726027"),
        ("0", "0"),
        ("4.002739726027397260273972603", "0.002739726027397260273972603"),
    ],
    "Act/365A": [
        ("0.1698630136986301369863013699", "0.0027397260273972602739726028"),
        ("0.1721311475409836065573770492", "0.0022681338423534695710756793"),
        ("1.081967213114754098360655738", "0.002732240437158469945355192"),
        ("1.325136612021857923497267760", "0.002732240437158469945355192"),
        ("0.07671232876712328767123287671", "0.00273972602739726027397260274"),
        ("0.07923497267759562841530054645", "0.00252264391047234074406766974"),
        ("0.08493150684931506849315068493", "0.00273972602739726027397260274"),
        ("0.002739726027397260273972602740", "0.002739726027397260273972602740"),
        ("0.5260273972602739726027397260", "0.0027397260273972602739726027"),
        ("0.5260273972602739726027397260", "0.0027397260273972602739726027"),
        ("0", "0"),
        ("3.991803278688524590163934426", "0.002732240437158469945355191"),
    ],
    "Act/365L": [
        ("0.1693989071038251366120218579", "0.0027322404371584699453551912"),
        ("0.1721311475409836065573770492", "0.0027322404371584699453551913"),
        ("1.081967213114754098360655738", "0.002732240437158469945355192"),
        ("1.328767123287671232876712329", "0.002739726027397260273972603"),
        ("0.07671232876712328767123287671", "0.00273972602739726027397260274"),
        ("0.07923497267759562841530054645", "0.00273224043715846994535519126"),
        ("0.08493150684931506849315068493", "0.00273972602739726027397260274"),
        ("0.002739726027397260273972602740", "0.002739726027397260273972602740"),
        ("0.5260273972602739726027397260", "0.0027397260273972602739726027"),
        ("0.5260273972602739726027397260", "0.0027397260273972602739726027"),
        ("0", "0"),
        ("3.991803278688524590163934426", "0.002732240437158469945355191"),
    ],
    "NL/365": [
        ("0.1698630136986301369863013699", "0.0027397260273972602739726028"),
        ("0.1698630136986301369863013699", "0E-28"),
        ("1.082191780821917808219178082", "0.002739726027397260273972603"),
        ("1.326027397260273972602739726", "0.002739726027397260273972603"),
        ("0.07671232876712328767123287671", "0.00273972602739726027397260274"),
        ("0.07671232876712328767123287671", "0E-29"),
        ("0.08493150684931506849315068493", "0.00273972602739726027397260274"),
        ("0.002739726027397260273972602740", "0.002739726027397260273972602740"),
        ("0.5260273972602739726027397260", "0.0027397260273972602739726027"),
        ("0.5260273972602739726027397260", "0.0027397260273972602739726027"),
        ("0", "0"),
        ("4", "0.002739726027397260273972603"),
    ],
    "30/360 ISDA": [
        ("0.1666666666666666666666666667", "0.0027777777777777777777777778"),
        ("0.1694444444444444444444444444", "0.0027777777777777777777777777"),
        ("1.083333333333333333333333333", "0.002777777777777777777777777"),
        ("1.333333333333333333333333333", "0.002777777777777777777777777"),
        ("0.07777777777777777777777777778", "0.00277777777777777777777777778"),
        ("0.08055555555555555555555555556", "0.00277777777777777777777777778"),
        ("0.09166666666666666666666666667", "0.00277777777777777777777777778"),
        ("0", "0"),
        ("0.5222222222222222222222222222", "0.0027777777777777777777777778"),
        ("0.5222222222222222222222222222", "0.0027777777777777777777777778"),
        ("0", "0"),
        ("4", "0.002777777777777777777777778"),
    ],
    "30E/360": [
        ("0.1666666666666666666666666667", "0.0027777777777777777777777778"),
        ("0.1694444444444444444444444444", "0.0027777777777777777777777777"),
        ("1.083333333333333333333333333", "0.002777777777777777777777777"),
        ("1.330555555555555555555555556", "0E-27"),
        ("0.07777777777777777777777777778", "0.00277777777777777777777777778"),
        ("0.08055555555555555555555555556", "0.00277777777777777777777777778"),
        ("0.08888888888888888888888888889", "0E-29"),
        ("0", "0"),
        ("0.5222222222222222222222222222", "0.0027777777777777777777777778"),
        ("0.5222222222222222222222222222", "0.0027777777777777777777777778"),
        ("0", "0"),
        ("4", "0.002777777777777777777777778"),
    ],
    "30E+/360": [
        ("0.1666666666666666666666666667", "0.0027777777777777777777777778"),
        ("0.1694444444444444444444444444", "0.0027777777777777777777777777"),
        ("1.083333333333333333333333333", "0.002777777777777777777777777"),
        ("1.333333333333333333333333333", "0.002777777777777777777777777"),
        ("0.07777777777777777777777777778", "0.00277777777777777777777777778"),
        ("0.08055555555555555555555555556", "0.00277777777777777777777777778"),
        ("0.09166666666666666666666666667", "0.00277777777777777777777777778"),
        ("0.002777777777777777777777777778", "0.002777777777777777777777777778"),
        ("0.5222222222222222222222222222", "0.0027777777777777777777777778"),
        ("0.5222222222222222222222222222", "0.0027777777777777777777777778"),
        ("0", "0"),
        ("4", "0.002777777777777777777777778"),
    ],
    "30/360 German": [
        ("0.1666666666666666666666666667", "0.0027777777777777777777777778"),
        ("0.1694444444444444444444444444", "0.0027777777777777777777777777"),
        ("1.083333333333333333333333333", "0.002777777777777777777777777"),
        ("1.330555555555555555555555556", "0E-27"),
        ("0.07777777777777777777777777778", "0.00277777777777777777777777778"),
        ("0.08055555555555555555555555556", "0.00277777777777777777777777778"),
        ("0.08333333333333333333333333333", "0E-29"),
        ("0", "0"),
        ("0.5222222222222222222222222222", "0.0027777777777777777777777778"),
        ("0.5222222222222222222222222222", "0.0027777777777777777777777778"),
        ("0", "0"),
        ("3.997222222222222222222222222", "0.002777777777777777777777778"),
    ],
    "30/360 US": [
        ("0.1666666666666666666666666667", "0.0027777777777777777777777778"),
        ("0.1694444444444444444444444444", "0.0027777777777777777777777777"),
        ("1.083333333333333333333333333", "0.002777777777777777777777777"),
        ("1.333333333333333333333333333", "0.002777777777777777777777777"),
        ("0.08333333333333333333333333333", "0.00833333333333333333333333333"),
        ("0.08333333333333333333333333333", "0.00555555555555555555555555555"),
        ("0.08333333333333333333333333333", "0E-29"),
        ("0", "0"),
        ("0.5222222222222222222222222222", "0.0027777777777777777777777778"),
        ("0.5222222222222222222222222222", "0.0027777777777777777777777778"),
        ("0", "0"),
        ("4", "0.005555555555555555555555556"),
    ],
}

#: Defines the building blocks of the grid of cases: start dates.
GRID_STARTS = [
    datetime.date(2007, 12, 28),
    datetime.date(2008, 2, 29),
    datetime.date(2011, 1, 31),
    datetime.date(2011, 12, 31),
    datetime.date(2012, 2, 28),
    datetime.date(2015, 8, 30),
    datetime.date(2015, 8, 31),
    datetime.date(2019, 3, 2),
    datetime.date(2020, 1, 1),
    datetime.date(2020, 2, 29),
]

#: Defines the building blocks of the grid of cases: number of days from start date to asof date.
GRID_DAYS_ASOF = [0, 1, 28, 29, 30, 31, 59, 181, 365, 366, 730, 1461]

#: Defines the building blocks of the grid of cases: number of days from asof date to end date.
GRID_DAYS_END = [0, 92]

#: Defines the building blocks of the grid of cases: frequencies.
GRID_FREQS = [None, Decimal(2)]

#: Defines the grid of cases.
GRID: list[Case] = [
    (start, start + datetime.timedelta(days=asof), start + datetime.timedelta(days=asof + end), freq)
    for start in GRID_STARTS
    for asof in GRID_DAYS_ASOF
    for end in GRID_DAYS_END
    for freq in GRID_FREQS
]

#: Defines expected digests of results computed over the grid of cases by day count convention.
DIGESTS: dict[str, str] = {
    "Act/Act": "91d441bcf62ebc5d2a1f6ca2114c4066b525706d3d12acb0e8cb3dbebb72a564",
    "Act/Act (ICMA)": "c44bf8a59e107976b1d620c3d1c316549d6d8723220eee810b8b19e4aec4875d",
    "Act/360": "54c042900b15862268bc87eb02a8fe4b986ba297c672031bc1f00b8318412b89",
    "Act/365F": "8b4c821c8ac548ca06231e824963cdca86d5667aa0d30496e3d414a2aecbc322",
    "Act/365A": "3d4a6e87ab4b745bf00b9bab954d5734373e149173e6ff382cb7b866b6cc36c4",
    "Act/365L": "e35118d2d05c5c719af4145cf9026387ce6691f66e7d3b5b1a0096755bd0fc74",
    "NL/365": "a7eaa963da747772170986d855b3acfd44dcdc600f28c4f2630bfa04e7e65ce2",
    "30/360 ISDA": "eabc0565a57d49bbb3c7e1c64bf9609654a0bf6db1f10c2ed722c3430e260c66",
    "30E/360": "36428f16f342a9e36843f0a3356f649cfaede1de4a697e76061acc52eab5cc50",
    "30E+/360": "5df25d0ad6352847395c682db4e0b74814e0404887359f99e4257dccd5ab6401",
    "30/360 German": "5205549bdd4c27ce835be9c4273d1721995864629fa48062e7208f0997a13d19",
    "30/360 US": "232f1bed3d58ccd3d568d542eff2e8d143d2d4bd1ea856a9b34724840da94118",
}


def outcome(dcc: DCC, case: Case) -> tuple[str, str]:
    """Return the day count fraction and the daily day count fraction for the case, or names of errors raised."""
    try:
        fraction = str(dcc.calculate_fraction(*case))
    except ArithmeticError as exc:
        fraction = type(exc).__name__

    try:
        daily = str(dcc.calculate_daily_fraction(*case))
    except ArithmeticError as exc:
        daily = type(exc).__name__

    return fraction, daily


def digest(dcc: DCC) -> str:
    """Return the digest of outcomes for the day count convention computed over the grid of cases."""
    lines = ("|".join((*map(str, case), *outcome(dcc, case))) for case in GRID)
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def find(name: str) -> DCC:
    """Return the day count convention registered under the name."""
    dcc = DCCRegistry.find(name)
    assert dcc is not None
    return dcc


def test_registry_names() -> None:
    assert [dcc.name for dcc in DCCRegistry.registry] == NAMES
    assert set(EXPECTED) == set(NAMES)
    assert set(DIGESTS) == set(NAMES)


def test_registry_alternative_names() -> None:
    assert {dcc.name: sorted(dcc.altnames) for dcc in DCCRegistry.registry} == {
        "Act/Act": ["Actual/Actual", "Actual/Actual (ISDA)"],
        "Act/Act (ICMA)": ["Act/Act (ISMA)", "Actual/Actual (ICMA)", "ISMA-99"],
        "Act/360": ["360", "Actual/360", "French"],
        "Act/365F": ["365", "Actual/365 Fixed", "English"],
        "Act/365A": ["Actual/365 Actual"],
        "Act/365L": ["Actual/365 Leap Year"],
        "NL/365": ["Actual/365 No Leap Year", "NL365"],
        "30/360 ISDA": ["30/360 US Municipal", "Bond Basis"],
        "30E/360": ["30/360 European", "30/360 ISMA", "30S/360 Special German", "Eurobond Basis"],
        "30E+/360": [],
        "30/360 German": ["30E/360 ISDA"],
        "30/360 US": ["30U/360", "30US/360"],
    }


def test_registry_currencies() -> None:
    currencies = {dcc.name: sorted(ccy.code for ccy in dcc.currencies) for dcc in DCCRegistry.registry}
    assert {name: codes for name, codes in currencies.items() if codes} == {
        "Act/360": ["AUD", "CAD", "CHF", "CZK", "DKK", "EUR", "HUF", "IDR", "JPY", "NOK", "NZD", "SEK", "THB", "USD"],
        "Act/365F": ["GBP", "HKD", "INR", "MYR", "PLN", "SGD", "ZAR"],
    }


def test_registry_table() -> None:
    table = DCCRegistry.table

    ## The table is keyed by both names and alternative names:
    assert len(table) == len(NAMES) + sum(len(dcc.altnames) for dcc in DCCRegistry.registry)
    assert all(table[dcc.name] is dcc for dcc in DCCRegistry.registry)
    assert all(table[name] is dcc for dcc in DCCRegistry.registry for name in dcc.altnames)

    ## The table is a new dictionary each time, changing it does not change the registry:
    table.clear()
    assert len(DCCRegistry.table) > 0


def test_registry_find() -> None:
    dcc = find("Act/Act")
    assert dcc.name == "Act/Act"

    ## Alternative names resolve to the same day count convention:
    assert DCCRegistry.find("Actual/Actual") is dcc
    assert DCCRegistry.find("Actual/Actual (ISDA)") is dcc

    ## Names are looked up as they are first, then stripped and uppercased:
    assert DCCRegistry.find("ISMA-99") is find("Act/Act (ICMA)")
    assert DCCRegistry.find("  isma-99  ") is find("Act/Act (ICMA)")
    assert DCCRegistry.find("nl365") is find("NL/365")

    ## Mixed case names can not be found unless given exactly, because they are not registered in uppercase:
    assert DCCRegistry.find("act/act") is None
    assert DCCRegistry.find(" Act/Act ") is None

    ## Unknown names:
    assert DCCRegistry.find("") is None
    assert DCCRegistry.find("Unknown") is None


def test_registry_refuses_duplicates() -> None:
    registry = DCCRegistryMachinery()
    registry.register(DCC("A", {"B"}, set(), lambda *_: ZERO))
    assert [dcc.name for dcc in registry.registry] == ["A"]
    assert sorted(registry.table) == ["A", "B"]

    ## Same name:
    with pytest.raises(TypeError, match="Day count convention 'A' is already registered"):
        registry.register(DCC("A", set(), set(), lambda *_: ZERO))

    ## Name clashing with an alternative name:
    with pytest.raises(TypeError, match="Day count convention 'B' is already registered"):
        registry.register(DCC("B", set(), set(), lambda *_: ZERO))

    ## Alternative name clashing with a name:
    with pytest.raises(TypeError, match="Day count convention 'C' is already registered"):
        registry.register(DCC("C", {"A"}, set(), lambda *_: ZERO))

    ## NOTE: The last attempt has left the day count convention registered under its name although it was refused.
    assert [dcc.name for dcc in registry.registry] == ["A", "C"]
    assert sorted(registry.table) == ["A", "B", "C"]


def test_registered_function_carries_convention() -> None:
    for dcc in DCCRegistry.registry:
        assert getattr(dcc.calculate_fraction_method, "__dcc") is dcc  # noqa: B009


@pytest.mark.parametrize("name", NAMES)
def test_curated_cases(name: str) -> None:
    dcc = find(name)
    assert [outcome(dcc, case) for case in CASES] == EXPECTED[name]


@pytest.mark.parametrize("name", NAMES)
def test_grid_of_cases(name: str) -> None:
    assert digest(find(name)) == DIGESTS[name]


@pytest.mark.parametrize("name", NAMES)
def test_fraction_is_zero_unless_dates_are_ordered(name: str) -> None:
    dcc = find(name)
    d1, d2, d3 = datetime.date(2019, 3, 2), datetime.date(2019, 9, 10), datetime.date(2020, 3, 2)

    ## Proper order is start <= asof <= end:
    assert dcc.calculate_fraction(d1, d2, d3) > ZERO

    ## Otherwise:
    assert dcc.calculate_fraction(d2, d1, d3) == ZERO
    assert dcc.calculate_fraction(d1, d3, d2) == ZERO
    assert dcc.calculate_fraction(d3, d2, d1) == ZERO


@pytest.mark.parametrize("name", NAMES)
def test_daily_fraction_keeps_accruing_after_end(name: str) -> None:
    ## NOTE: Unlike the day count fraction, the daily day count fraction is computed without checking the order of
    ## dates. It keeps accruing when the asof date is after the end date. This is the behaviour as of v0.1.1.
    dcc = find(name)
    start, end = datetime.date(2019, 3, 2), datetime.date(2019, 9, 10)
    asof = end + datetime.timedelta(days=10)
    assert dcc.calculate_fraction(start, asof, end) == ZERO
    assert dcc.calculate_daily_fraction(start, asof, end) > ZERO


def test_daily_fraction_on_start_date_is_the_fraction() -> None:
    start, end = datetime.date(2019, 3, 2), datetime.date(2020, 3, 2)
    for dcc in DCCRegistry.registry:
        assert dcc.calculate_daily_fraction(start, start, end) == dcc.calculate_fraction(start, start, end) == ZERO


def test_frequency_only_matters_for_icma() -> None:
    case = (datetime.date(2019, 3, 2), datetime.date(2019, 9, 10), datetime.date(2020, 3, 2))
    for dcc in DCCRegistry.registry:
        plain, halved = dcc.calculate_fraction(*case), dcc.calculate_fraction(*case, Decimal(2))
        assert halved == (plain / 2 if dcc.name == "Act/Act (ICMA)" else plain)


def test_30_360_us_end_of_month_rule() -> None:
    ## NOTE: Known deviation. The "30/360 US" convention adjusts dates for the last day of February only. As of
    ## v0.1.1, the implementation adjusts dates for the last day of any month. Hence, 30 days are counted from 31
    ## January to 28 February instead of 28 days.
    dcc = find("30/360 US")
    start, asof = datetime.date(2007, 1, 31), datetime.date(2007, 2, 28)
    assert dcc.calculate_fraction(start, asof, asof) == Decimal(30) / Decimal(360)
    assert dcc.calculate_fraction(start, asof, asof) != Decimal(28) / Decimal(360)


def test_interest() -> None:
    usd = Currencies["USD"]
    principal = Money.of(usd, Decimal(1000000), datetime.date(2008, 2, 28))
    start, asof = datetime.date(2007, 12, 28), datetime.date(2008, 2, 28)
    rate = Decimal("0.01")

    interests = {dcc.name: dcc.interest(principal, rate, start, asof, asof) for dcc in DCCRegistry.registry}
    assert {name: str(interest.qty_or_none()) for name, interest in interests.items()} == {
        "Act/Act": "1694.29",
        "Act/Act (ICMA)": "10000.00",
        "Act/360": "1722.22",
        "Act/365F": "1698.63",
        "Act/365A": "1698.63",
        "Act/365L": "1693.99",
        "NL/365": "1698.63",
        "30/360 ISDA": "1666.67",
        "30E/360": "1666.67",
        "30E+/360": "1666.67",
        "30/360 German": "1666.67",
        "30/360 US": "1666.67",
    }

    ## The interest is in the currency and as of the value date of the principal:
    assert all(interest.ccy_or_none() == usd for interest in interests.values())
    assert all(interest.dov_or_none() == datetime.date(2008, 2, 28) for interest in interests.values())

    ## The end date defaults to the asof date:
    for dcc in DCCRegistry.registry:
        assert dcc.interest(principal, rate, start, asof) == dcc.interest(principal, rate, start, asof, asof)

    ## Nothing accrues unless dates are ordered:
    for dcc in DCCRegistry.registry:
        assert dcc.interest(principal, rate, asof, start, start).qty_or_none() == ZERO


def test_interest_quantizes_intermediate_product() -> None:
    ## NOTE: Money is quantized on each multiplication. The interest is computed as principal times rate times
    ## fraction, in this order, hence the product of principal and rate is quantized before the fraction is applied.
    ## This is the behaviour as of v0.1.1.
    dcc = find("Act/360")
    principal = Money.of(Currencies["USD"], Decimal(100), datetime.date(2020, 1, 1))
    start, asof = datetime.date(2020, 1, 1), datetime.date(2020, 4, 18)
    assert dcc.calculate_fraction(start, asof, asof) == Decimal("0.3")
    assert dcc.interest(principal, Decimal("0.00115"), start, asof).qty_or_none() == Decimal("0.04")
    assert (principal * (Decimal("0.00115") * Decimal("0.3"))).qty_or_none() == Decimal("0.03")


@pytest.mark.parametrize(
    ("name", "freq", "eom", "expected"),
    [
        ("Act/Act", 1, None, "12465.75"),
        ("Act/Act", 2, None, "12465.75"),
        ("Act/Act", 4, 15, "11369.86"),
        ("Act/Act (ICMA)", 1, None, "12431.69"),
        ("Act/Act (ICMA)", 2, None, "12364.13"),
        ("Act/Act (ICMA)", 4, 15, "11277.17"),
        ("Act/360", 2, None, "12638.89"),
        ("Act/365F", 2, None, "12465.75"),
        ("30/360 ISDA", 2, None, "12361.11"),
        ("30/360 ISDA", 4, 31, "9166.67"),
        ("30E/360", 2, None, "12361.11"),
        ("30/360 US", 2, None, "12361.11"),
    ],
)
def test_coupon(name: str, freq: int, eom: int | None, expected: str) -> None:
    principal = Money.of(Currencies["USD"], Decimal(1000000), datetime.date(2015, 10, 6))
    start, asof, end = datetime.date(2008, 7, 7), datetime.date(2015, 10, 6), datetime.date(2018, 7, 7)
    coupon = find(name).coupon(principal, Decimal("0.05"), start, asof, end, freq, eom)
    assert str(coupon.qty_or_none()) == expected
