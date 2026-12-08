"""Intervals and paired tests. The interval functions take one [numerator, denominator] per cluster
(F_β: [tp, fp, fn, ...]); `ratio` and `paired` one per record. An interval's t quantile has the
degrees of freedom of the effective number of clusters, minus one; only the Korn–Graubard size is
also scaled by a t quantile on the mentions, minus one. `PERMUTATIONS` is approximate
randomization: its Monte Carlo standard error for a p of 0.025 is about
0.00035, so a p very near a Holm threshold can fall on either side with another seed. A rate is
indicative only by the NCHS standards (Parker et al. 2017), is stored to `DIGITS`, and every
percentage is rounded once more, from the stored value."""

import math
import random
from functools import cache
from itertools import compress

SEED = 0
PERMUTATIONS = 199_999
ALPHA = 0.05
FEW_EFFECTIVE = 30
WIDE = 0.30
NARROW = 0.05
RELATIVE = 1.30
FEW_DEGREES = 8
DIGITS = 6
SLACK = 1e-9
_BITS = bytes.maketrans(b"01", b"\0\1")


def ratio(
    units: dict[str, list[int]],
    clusters: bool = True,
    cluster: dict[str, str] | None = None,
) -> dict:
    """Hits over total, with the Korn–Graubard interval (Clopper–Pearson for a share of records)."""
    values = {key: unit for key, unit in units.items() if unit[1]}
    hits, total = sum(unit[0] for unit in values.values()), sum(u[1] for u in values.values())
    if not total:
        return {"n": 0, "rate": None, "ci95": None}
    pooled = summed(values, cluster)
    if clusters or len(pooled) < len(values):
        ci, effective = korn_graubard(pooled)
    else:
        ci, effective = clopper_pearson(hits, total), float(total)
    rate, ci = hits / total, _rounded(ci)
    width = ci[1] - ci[0]
    result = {
        "n": total,
        "rate": round(rate, DIGITS),
        "ci95": ci,
        "n_eff": round(effective, 1),
        "records": len(values),
        "indicative": effective < FEW_EFFECTIVE
        or width >= WIDE
        or (width > NARROW and width > RELATIVE * rate)
        or len(pooled) - 1 < FEW_DEGREES,
    }
    if len(pooled) < len(values):
        result["units"] = len(pooled)
    return result


def summed(units: dict[str, list[int]], cluster: dict[str, str] | None = None) -> list[list[int]]:
    """The records' counts summed per cluster, in the order the records come."""
    sums: dict[str, list[int]] = {}
    for key, unit in units.items():
        into = sums.setdefault((cluster or {}).get(key, key), [0] * len(unit))
        for i, count in enumerate(unit):
            into[i] += count
    return list(sums.values())


def korn_graubard(units: list[list[int]]) -> tuple[list[float], float]:
    """The Korn–Graubard (1998) interval as R's survey package computes it (`svyciprop`, "beta"),
    with the t quantile of the effective number of clusters. With no variance (every cluster has
    the pooled share, as at 0% or 100%) the plain exact interval over the count."""
    hits, total = _totals(units)
    if _alike(units):
        return clopper_pearson(hits, total), float(total)
    effective = _effective_size(units)
    quantile, clusters = 1 - ALPHA / 2, _effective_clusters([u[1] for u in units])
    degrees = t_quantile(quantile, total - 1) / t_quantile(quantile, clusters - 1)
    shrunk = effective * degrees**2
    return clopper_pearson(shrunk * hits / total, shrunk), effective


def _effective_size(units: list[list[int]]) -> float:
    """p(1 − p) / Taylor variance, at most the count."""
    hits, total = _totals(units)
    p = hits / total
    return min(total, p * (1 - p) / _variance(_influence(units)))


def _effective_clusters(sizes: list[float]) -> float:
    """The effective number of clusters (Σ m)² / Σ m², m a cluster's denominator."""
    return sum(sizes) ** 2 / sum(m * m for m in sizes)


def clopper_pearson(hits: float, n: float) -> list[float]:
    """The exact 95% interval of hits in n; n may be effective."""
    low = 0.0 if hits <= 0 else beta_quantile(ALPHA / 2, hits, n - hits + 1)
    high = 1.0 if hits >= n else beta_quantile(1 - ALPHA / 2, hits + 1, n - hits)
    return [low, high]


def f_units(units: list[list[int]], beta: float) -> list[list[float]]:
    """[tp, fp, fn, ...] as the two sums of F_β."""
    weight = 1 + beta * beta
    return [[weight * u[0], weight * u[0] + beta * beta * u[2] + u[1]] for u in units]


def f_score(units: list[list[int]], beta: float) -> float | None:
    """F_β of the units' summed [tp, fp, fn, ...]; None with nothing to mask and nothing masked."""
    num, den = _totals(f_units(units, beta))
    return num / den if den else None


def f_measure(units: list[list[int]], beta: float) -> dict:
    """F_β with its linearised interval (`ci95`)."""
    value, scored = f_score(units, beta), f_units(units, beta)
    return {
        "n": sum(unit[0] + unit[1] + unit[2] for unit in units),
        "rate": None if value is None else round(value, DIGITS),
        "ci95": _clipped(linearised(scored)),
    }


def mean(units: list[list[float]]) -> dict:
    """The mean of the records' own values, with the linearised interval of `f_measure`."""
    total, records = _totals(units)
    return {
        "n": records,
        "rate": round(total / records, DIGITS) if records else None,
        "ci95": _clipped(linearised(units)),
    }


def linearised(units: list[list[float]]) -> list[float] | None:
    """The closed-form 95% interval of Σ numerator / Σ denominator over clusters."""
    num, den = _totals(units)
    return _around(num / den, _influence(units), [u[1] for u in units]) if den else None


def _clipped(ci: list[float] | None) -> list[float] | None:
    """Within [0, 1], where an F-score and a mean of them lie; rounded."""
    return _rounded(ci and [max(ci[0], 0.0), min(ci[1], 1.0)])


def compare(first: list[list[float]], second: list[list[float]]) -> dict:
    """Two tools on the same clusters: the difference of their rates, its interval and the
    permutation p, unrounded (the report rounds it once, as it prints)."""
    (num, den), (other, under) = _totals(first), _totals(second)
    if not den or not under:
        return {}
    difference = num / den - other / under
    influence = [a - b for a, b in zip(_influence(first), _influence(second), strict=True)]
    sizes = [a[1] + b[1] for a, b in zip(first, second, strict=True)]
    return {
        "difference": difference,
        "ci95": _around(difference, influence, sizes),
        "p": permutation(first, second),
    }


def permutation(first: list[list[float]], second: list[list[float]]) -> float:
    """Two-sided p over PERMUTATIONS random swaps of the clusters, (hits + 1) / (draws + 1). Bit i
    of a draw swaps the i-th cluster that differs: its counts move between the tools."""
    moving = [(a[0] - b[0], a[1] - b[1]) for a, b in zip(first, second, strict=True) if a != b]
    if not moving:
        return 1.0
    (num, den), (other, under) = _totals(first), _totals(second)
    a, b = _value(num, den), _value(other, under)
    observed = abs(a - b) - SLACK * (abs(a) + abs(b))
    nums, dens = [m[0] for m in moving], [m[1] for m in moving]
    rng = random.Random(SEED)
    at_least = 0
    for _ in range(PERMUTATIONS):
        bits = f"{rng.getrandbits(len(moving)):0{len(moving)}b}"[::-1]
        flags = bits.encode().translate(_BITS)
        n, d = sum(compress(nums, flags)), sum(compress(dens, flags))
        at_least += abs(_value(num - n, den - d) - _value(other + n, under + d)) >= observed
    return (at_least + 1) / (PERMUTATIONS + 1)


def paired(
    first: dict[str, list[int]],
    second: dict[str, list[int]],
    cluster: dict[str, str] | None = None,
    beta: float | None = None,
) -> dict:
    """Two tools record by record, on the records both were scored on (`compare`)."""
    shared = sorted(first.keys() & second.keys())
    if beta is None:
        a, b = ([side[unit][:2] for unit in shared] for side in (first, second))
    else:
        a, b = (f_units([side[unit] for unit in shared], beta) for side in (first, second))
    own = [(_value(*x, empty=1.0), _value(*y, empty=1.0)) for x, y in zip(a, b, strict=True)]
    result = {
        "n": len(shared),
        "difference": None,
        "ci95": None,
        "p": None,
        "first_lower": sum(x < y for x, y in own),
        "second_lower": sum(x > y for x, y in own),
        "tied": sum(x == y for x, y in own),
    }
    together = summed({unit: [*x, *y] for unit, x, y in zip(shared, a, b, strict=True)}, cluster)
    result.update(compare([unit[:2] for unit in together], [unit[2:] for unit in together]))
    if len(together) < len(shared):
        result["units"] = len(together)
    return result


def holm(ps: list[float]) -> list[float]:
    """Holm's adjusted p-values, unrounded so that a decision never rests on a rounded p."""
    order = sorted(range(len(ps)), key=ps.__getitem__)
    adjusted, running = [1.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adjusted[i] = running
    return adjusted


def _totals(units: list[list[float]]) -> tuple[float, float]:
    """The sums of the numerators and of the denominators."""
    return sum(unit[0] for unit in units), sum(unit[1] for unit in units)


def _value(num: float, den: float, empty: float = 0.0) -> float:
    """num / den, `empty` with no denominator."""
    return num / den if den else empty


def _alike(units: list[list[float]]) -> bool:
    """Whether every cluster has the pooled share, within SLACK (float noise leaves a trace)."""
    hits, total = _totals(units)
    return all(math.isclose(u[0] * total, hits * u[1], rel_tol=SLACK) for u in units)


def _influence(units: list[list[float]]) -> list[float]:
    """Each cluster's part in the linearised error of Σ numerator / Σ denominator."""
    num, den = _totals(units)
    value = num / den
    return [(unit[0] - value * unit[1]) / den for unit in units]


def _variance(influence: list[float]) -> float:
    """The variance of the total of the influences over clusters: G / (G − 1) Σ z²."""
    clusters = len(influence)
    return clusters / (clusters - 1) * sum(z * z for z in influence)


def _around(value: float, influence: list[float], sizes: list[float]) -> list[float] | None:
    """The t interval of a value from its influences, with the degrees of freedom of the
    effective number of clusters less one; None with fewer than two clusters."""
    if len(influence) < 2:
        return None
    quantile = t_quantile(1 - ALPHA / 2, _effective_clusters(sizes) - 1)
    half = quantile * math.sqrt(_variance(influence))
    return [value - half, value + half]


def _rounded(ci: list[float] | None) -> list[float] | None:
    """An interval rounded to DIGITS."""
    return None if ci is None else [round(end, DIGITS) for end in ci]


@cache
def t_quantile(q: float, df: float) -> float:
    """The q quantile (q > 0.5) of Student's t. The bisection stops when no float lies between the
    bounds: that is the value more steps would give."""
    low, high = 0.0, 1e7
    for _ in range(300):
        middle = (low + high) / 2
        if middle in (low, high):
            return middle
        tail = 0.5 * beta_cdf(df / (df + middle * middle), df / 2, 0.5)
        low, high = (middle, high) if 1 - tail < q else (low, middle)
    return (low + high) / 2


def beta_quantile(q: float, a: float, b: float) -> float:
    """The q quantile of the beta distribution, by bisection as `t_quantile`."""
    low, high = 0.0, 1.0
    for _ in range(200):
        middle = (low + high) / 2
        if middle in (low, high):
            return middle
        low, high = (middle, high) if beta_cdf(middle, a, b) < q else (low, middle)
    return (low + high) / 2


def beta_cdf(x: float, a: float, b: float) -> float:
    """The regularized incomplete beta function I_x(a, b), by its continued fraction."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    log_front = (
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    )
    if x < (a + 1) / (a + b + 2):
        return math.exp(log_front) * _fraction(x, a, b) / a
    return 1 - math.exp(log_front) * _fraction(1 - x, b, a) / b


def _fraction(x: float, a: float, b: float) -> float:
    """The continued fraction of I_x(a, b), by Lentz's method (Numerical Recipes, betacf)."""
    tiny = 1e-300

    def floor(value: float) -> float:
        return value if abs(value) > tiny else tiny

    c, d = 1.0, 1 / floor(1 - (a + b) * x / (a + 1))
    h = d
    for m in range(1, 1000):
        even = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
        d, c = 1 / floor(1 + even * d), floor(1 + even / c)
        h *= d * c
        odd = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
        d, c = 1 / floor(1 + odd * d), floor(1 + odd / c)
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return h
