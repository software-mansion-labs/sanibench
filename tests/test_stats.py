"""The statistics of docs/METRICS.md against hand-worked values, scipy and R's survey package. Ten
records in five clusters of two (a document in Polish and in English): each pair alike."""

import math
import re
from fractions import Fraction

import pytest

from sanibench.measures import stats
from tests.helpers import cases, doc

PAIRS = {f"{lang}-{i}": f"doc-{i}" for i in range(5) for lang in ("pl", "en")}
CALLS = {
    "korn_graubard": lambda c: dict(
        zip(("ci95", "effective"), stats.korn_graubard(c["units"]), strict=True)
    ),
    "ratio": lambda c: stats.ratio(_records(c["units"]), c.get("clusters", True)),
    "linearised_f2": lambda c: {"ci95": stats.linearised(stats.f_units(c["units"], 2))},
    "f2": lambda c: stats.f_measure(c["units"], 2),
}


def _records(spec: dict) -> dict[str, list]:
    """A case's records: a key "name*n" stands for n records, name0 to name<n-1>."""
    parts = [(key.partition("*"), unit) for key, unit in spec.items()]
    return {f"{n}{i}" if k else n: u for (n, _, k), u in parts for i in range(int(k or 1))}


def test_docs_metrics_md_paired_difference_example_holds_as_written():
    def _shown(value: float) -> str:
        return f"{100 * value:.1f}".replace("-", "−")

    text = " ".join(doc("METRICS.md").split())
    rows = re.findall(r"\| (\d+) (\w+) \| (\d+) of (\d+) each \| (\d+) of \4 each \|", text)
    first, second = ({f"{row[1]}{i}": [int(row[at]), int(row[3])] for row in rows for i in
                      range(int(row[0]))} for at in (2, 4))  # fmt: skip
    a, b, result = stats.ratio(first), stats.ratio(second), stats.paired(first, second)
    deltas = [first[r][0] - second[r][0] for r in first]
    swaps = 2 ** len(deltas)
    shown = [f"{_shown(r['rate'])}% ({'–'.join(map(_shown, r['ci95']))})" for r in (a, b)]
    for written in (
        f"| Together, separate 95% intervals | {shown[0]} | {shown[1]} |",
        f"A is better on every one of the {result['first_lower']} records",
        f"Here p = {result['p']:.4f}.",
        f"A − B = {_shown(result['difference'])} points, from "
        f"{' to '.join(map(_shown, result['ci95']))}.",
    ):
        assert written in text
    assert a["ci95"][1] > b["ci95"][0] and len(set(deltas)) == 1
    assert abs(result["p"] - 2 / swaps) <= 4 * math.sqrt(2 / swaps / stats.PERMUTATIONS)


@pytest.mark.parametrize("case", cases("stats-paired"), ids=lambda case: case["id"])
def test_two_tools_are_compared_on_the_records_they_share(case):
    first, second = _records(case["first"]), _records(case.get("second", case["first"]))
    cluster = {r: re.sub(r"\D", "", r) or r for r in first} if case.get("pairs") else None
    result = stats.paired(first, second, cluster, case.get("beta"))
    for key, value in case.get("expect", {}).items():
        assert result[key] == pytest.approx(value, abs=1e-6)
    assert [result[key] for key in case.get("none", [])] == [None] * len(case.get("none", []))
    if "p_exact" in case:
        exact = float(Fraction(case["p_exact"]))
        assert abs(result["p"] - exact) <= 4 * math.sqrt(exact * (1 - exact) / stats.PERMUTATIONS)
        assert (result["p"] < stats.ALPHA) == (exact < stats.ALPHA)


@pytest.mark.parametrize("case", cases("stats-intervals"), ids=lambda case: case["id"])
def test_an_interval_holds_its_reference_values(case):
    found = CALLS[case["call"]](case)
    for key, value in case.get("expect", {}).items():
        assert found[key] == pytest.approx(value, abs=case.get("tolerance", {}).get(key, 1e-9))
    assert [found[key] for key in case.get("none", [])] == [None] * len(case.get("none", []))
    low, high = found["ci95"]
    inner, outer = case.get("within", [-math.inf, math.inf])
    reach_low, reach_high = case.get("covers", [math.inf, -math.inf])
    assert inner <= low <= reach_low and reach_high <= high <= outer


def _shares(units: dict, of: int) -> dict:
    """Precision (`of` 1: tp over tp + fp) or recall (2: over tp + fn) as a share of tokens."""
    return stats.ratio({key: [unit[0], unit[0] + unit[of]] for key, unit in units.items()})


def test_precision_recall_and_f2_pool_tokens_over_records_a_miss_weighing_four_needless_masks():
    units = {"a": [8, 2, 0], "b": [0, 0, 10], "c": [5, 0, 5], "d": [6, 1, 1]}
    found = {"precision": _shares(units, 1), "recall": _shares(units, 2)}
    found["f2"] = stats.f_measure(stats.summed(units), 2)
    for name, value, n in (("precision", 19 / 22, 22), ("recall", 19 / 35, 35),
                           ("f2", 95 / 162, 38)):  # fmt: skip
        assert found[name]["rate"] == round(value, 6) and found[name]["n"] == n
        assert found[name]["ci95"][0] < found[name]["rate"] < found[name]["ci95"][1]
    assert stats.f_score([[6, 0, 4]], beta=2) == 30 / 46
    assert stats.f_score([[9, 3, 1]], beta=2) == 45 / 52
    assert stats.f_score([[6, 0, 4]], beta=1) == 12 / 16


def test_precision_is_undefined_until_something_is_masked():
    nothing = {"a": [0, 0, 3], "b": [0, 0, 2]}
    precision, recall = _shares(nothing, 1), _shares(nothing, 2)
    one = _shares({"a": [2, 1, 0], "b": [0, 0, 4], "c": [0, 0, 1]}, 1)
    assert [precision[key] for key in ("n", "rate", "ci95")] == [0, None, None]
    assert recall["rate"] == stats.f_measure(stats.summed(nothing), 2)["rate"] == 0.0
    assert recall["ci95"][1] > 0.5
    assert one["rate"] == round(2 / 3, 6) and one["ci95"] is not None
    assert stats.f_score([[0, 0, 0]], beta=2) is None


def test_one_leak_in_one_record_is_not_more_certain_than_none():
    perfect = {f"r{i}": [0, 17] for i in range(86)}
    assert stats.ratio({**perfect, "r0": [1, 17]})["ci95"][1] >= stats.ratio(perfect)["ci95"][1]


def test_holm_keeps_the_chance_of_any_false_difference_at_alpha():
    """Sorted: 0.01 * 3, max(0.03, 0.02 * 2), max(0.04, 0.04 * 1)."""
    assert stats.holm([0.04, 0.01, 0.02]) == pytest.approx([0.04, 0.03, 0.04])
    assert stats.holm([0.5, 0.9]) == [1.0, 1.0]


def test_a_rate_on_few_records_or_with_an_interval_wide_for_its_size_is_indicative():
    """3 of 80 mentions in 40 records: wide only for its rate (NCHS's relative-width rule)."""
    assert not stats.ratio({str(i): [i % 3 == 0, 10] for i in range(40)})["indicative"]
    assert stats.ratio({str(i): [1, 3] for i in range(5)})["indicative"]
    wide = stats.ratio({str(i): [int(i < 3), 2] for i in range(40)})
    low, high = wide["ci95"]
    assert wide["n_eff"] >= 30 and 1.3 * wide["rate"] < high - low < 0.30 and wide["indicative"]


def test_records_that_share_a_cluster_are_one_unit_of_the_interval_but_not_of_the_rate():
    units = {record: [int(record.endswith(("0", "1"))), 4] for record in PAIRS}
    apart, together = stats.ratio(units), stats.ratio(units, cluster=PAIRS)
    assert apart["rate"] == together["rate"] == 0.1 and apart["n"] == together["n"] == 40
    assert together["ci95"][1] > apart["ci95"][1] and together["n_eff"] < apart["n_eff"]
    assert together["records"] == 10 and together["units"] == 5 and "units" not in apart
    once = {record: [int(record.endswith("0")), 1] for record in PAIRS}
    apart, together = (stats.ratio(once, False, c) for c in (None, PAIRS))
    assert apart["rate"] == together["rate"] == 0.2 and together["indicative"]
    assert together["ci95"] != apart["ci95"] == stats.ratio(once, False, {"pl-0": "pl-0"})["ci95"]


def test_f2_takes_the_clusters_whole_as_its_units():
    units = {record: [i, 1, 10 - i] for i, record in enumerate(PAIRS)}
    apart, together = (stats.f_measure(stats.summed(units, c), 2) for c in (None, PAIRS))
    assert apart["rate"] == together["rate"] and apart["ci95"] != together["ci95"]


def test_a_swap_that_reaches_the_observed_sum_exactly_counts_with_fractions_too():
    """0.1 + 0.2 reaches 0.3 once divided by 10."""
    whole = [1, 2, -3, 1, 2, 2]
    forms = [whole, [d / 10 for d in whole], [d / 3 for d in whole], [d * 1e6 / 7 for d in whole]]
    forms.append([Fraction(d, 7) for d in whole])
    ps = {stats.permutation([[d, 1] for d in form], [[0, 1]] * len(whole)) for form in forms}
    assert len(ps) == 1
