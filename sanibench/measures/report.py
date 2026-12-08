"""The report of a run folder, from its evidence (docs/METRICS.md, "The report")."""

from collections import Counter
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from itertools import combinations, pairwise
from pathlib import Path

from sanibench.dataset.profiles import Profile, default_profile
from sanibench.measures import aggregate
from sanibench.measures.aggregate import F_BETA, Scored
from sanibench.measures.stats import (
    ALPHA,
    FEW_DEGREES,
    FEW_EFFECTIVE,
    NARROW,
    PERMUTATIONS,
    RELATIVE,
    WIDE,
    holm,
    paired,
)
from sanibench.tools.setup import Setup, resolve

TIER_TITLES = {
    "task": "the tools' own switches set from the official profile",
    "default": "the tools as shipped",
}
INTERNAL = "internal, not for publication"
COLUMNS = (
    ("f2", "F2"),
    ("f2_record", "F2 by record"),
    ("leak", "Leak"),
    ("persons_leaked", "Persons leaked"),
    ("over_masked", "FPR"),
    ("over_masked_unlabelled", "FPR, unlabelled"),
    ("over_masked_keep", "FPR, `keep`"),
    ("precision", "Precision"),
    ("recall", "Recall"),
    ("leak_direct", "Leak, direct"),
    ("leak_indirect", "Leak, indirect"),
)
PAIRED = (("f2", "F2", "tokens", F_BETA), ("leak", "Leak", "leak", None))
PAIRED_HEADER = [
    "A",
    "B",
    "A − B (95% CI)",
    "p",
    "p, Holm",
    "Records",
    "A lower",
    "B lower",
    "Tied",
]
NO_PAIRS = ["No pairs: it takes two published tools.", ""]
INDICATIVE = (
    "† indicative only, after the NCHS standards for proportions: an effective sample under "
    f"{FEW_EFFECTIVE}, an interval {WIDE * 100:.0f} points wide or more, an interval over "
    f"{NARROW * 100:.0f} points wide and over {RELATIVE * 100:.0f}% of the rate, or fewer than "
    f"{FEW_DEGREES + 1} records or clusters"
)


@dataclass
class Tool:
    """A tool's results: its `scored` evidence and `found`, its measures on every record."""

    summary: dict
    setup: Setup
    scored: Scored
    found: dict

    @property
    def name(self) -> str:
        return self.summary["tool"]

    @property
    def internal(self) -> bool:
        return not self.setup.publish

    @property
    def shown(self) -> str:
        return f"{self.name} ({INTERNAL})" if self.internal else self.name

    @property
    def kind(self) -> str:
        return self.setup.kind or "—"


def write_report(
    directory: Path,
    records: dict[str, dict],
    sections: list[tuple[dict, list[dict]]],
    left: dict[str, str],
    fingerprint: str,
    commit: str,
    dirty: bool,
    profile: Profile,
) -> Path:
    """summary.md: the notes, a main table per tier, the reference rows and the paired tests of
    `sections` (each a tool's summary and evidence); `left` says why each tool left out is."""
    records = aggregate.scoped(records, profile)
    tools = []
    for summary, evidence in sections:
        scored = Scored(records, evidence, profile)
        setup = resolve(summary["tool"], summary["tool_config"])
        tools.append(Tool(summary, setup, scored, scored.measures()))
    lines = [
        "# SaniBench results",
        "",
        _about(records, tools, profile, fingerprint, commit, dirty),
        "",
        *_notes(tools, left),
        *_tables(tools, profile),
    ]
    summary = directory / "summary.md"
    summary.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return summary


def _about(
    records: dict[str, dict],
    tools: list[Tool],
    profile: Profile,
    fingerprint: str,
    commit: str,
    dirty: bool,
) -> str:
    """The dataset, the profile, the code and the days of the run in one paragraph."""
    if not tools:
        return f"Dataset `{fingerprint}`: no tool has been scored on it in this folder."
    lang = Counter(record["lang"] for record in records.values())
    form = Counter(record["form"] for record in records.values())
    days = sorted({t.summary["started"][:10] for t in tools})
    when = days[0] if len(days) == 1 else f"{days[0]} to {days[-1]}"
    counts = aggregate.policy_counts(records, profile)
    under = f"the profile `{profile.name}` (`{profile.digest}`)"
    if profile.digest != default_profile().digest:
        under += ", not the official results (`default` on every record)"
    on = f", counted on {profile.counted.title}" if profile.documents else ""
    note = " (with uncommitted changes)" if dirty else ""
    return (
        f"Dataset `{fingerprint}`{on}: {len(records)} records, {lang['pl']} Polish and "
        f"{lang['en']} English; {form['message']} messages and {form['document']} documents. "
        f"Results under {under}: {counts['must']} `must`, {counts['keep']} `keep` and "
        f"{counts['ignore']} ignored mentions. "
        f"SaniBench `{commit}`{note}. "
        f"Run {when}."
    )


def _notes(tools: list[Tool], left: dict[str, str]) -> list[str]:
    """What a reader of the tables needs to know: a changed setting, failures, tools left out."""
    notes = [
        f"{t.name} runs with a setting changed from the shipped app: {changed}."
        for t in tools
        if (changed := t.summary["tool_info"].get("changed_from_app"))
    ]
    for tool in tools:
        if failed := _rate(tool.found, "failed"):
            notes.append(
                f"{tool.name} failed on {percent(failed)} of records, scored as left whole; the "
                f"first error: {tool.summary.get('first_error', '')}"
            )
    if left:
        notes.append(
            "Left out: " + ", ".join(f"{name} ({why})" for name, why in sorted(left.items())) + "."
        )
    return [*(f"- {note}" for note in notes), ""] if notes else []


def _tables(tools: list[Tool], profile: Profile) -> list[str]:
    """The main table of each tier, the reference rows and the pairs."""
    own = [t for t in tools if not t.setup.reference]
    tiers = [tier for tier in TIER_TITLES if any(t.setup.tier == tier for t in own)]
    orders = {tier: _ordered([t for t in own if t.setup.tier == tier]) for tier in tiers}
    pairs = {tier: _pairs(order) for tier, order in orders.items()}
    lines = []
    for tier in tiers:
        first = tier == tiers[0]
        title = f"Main results: `{tier}`" if first else f"Tier `{tier}`"
        lines += [f"## {title} ({TIER_TITLES[tier]})", ""]
        if first:
            lines += [_legend(aggregate.few_clusters(profile)), ""]
        lines += [*_main(orders[tier]), _neighbours(orders[tier], pairs[tier]["f2"]), ""]
    lines += _references(_ordered([t for t in tools if t.setup.reference]))
    if tiers:
        lines += _paired_section(tiers, pairs)
    return lines


def _ordered(tools: list[Tool]) -> list[Tool]:
    """Tools in order of F2, highest first (a tie to the lower leak, then the name)."""
    return sorted(tools, key=lambda t: _place(t.found, t.name))


def _place(found: dict, name: str) -> tuple:
    """A tool's place in an order: F2 highest first (none last), then the lower leak, the name."""
    f2, leak = _rate(found, "f2"), _rate(found, "leak")
    return (f2 is None, -(f2 or 0.0), leak is None, leak or 0.0, name)


def _pairs(order: list[Tool]) -> dict[str, list[dict]]:
    """Paired tests of every two published tools, A the higher in `order`; Holm per measure."""
    found = {}
    for measure, _, counts, beta in PAIRED:
        rows = []
        for a, b in combinations(_published(order), 2):
            first, second = (t.scored.units.get(counts, {}) for t in (a, b))
            rows.append(
                {"first": a.name, "second": b.name, **paired(first, second, a.scored.cluster, beta)}
            )
        _correct(rows)
        found[measure] = rows
    return found


def _published(order: list[Tool]) -> list[Tool]:
    return [t for t in order if not t.internal]


def _correct(rows: list[dict]) -> None:
    """Holm-corrected p and whether each pair is clear, decided on the unrounded p."""
    ps = [1.0 if row["p"] is None else row["p"] for row in rows]
    for row, adjusted in zip(rows, holm(ps), strict=True):
        row["p_holm"] = adjusted
        row["clear"] = row["p"] is not None and adjusted < ALPHA


def _legend(few: int) -> str:
    """How to read the tables: the † rule, the few-clusters rule and where columns are defined."""
    rule = f"; under this rule, also every result over fewer than {few} clusters" if few else ""
    return (
        f"{INDICATIVE}{rule}. Each column is defined in `docs/METRICS.md` in the SaniBench "
        "repository."
    )


def _main(order: list[Tool]) -> list[str]:
    """A main table: COLUMNS, then the failed share."""
    header = ["Tool", "Kind", *(column for _, column in COLUMNS), "Failed"]
    rows = [
        [
            tool.shown,
            tool.kind,
            *(_interval(tool.found[name]) for name, _ in COLUMNS),
            percent(_rate(tool.found, "failed")),
        ]
        for tool in order
    ]
    return _table(header, rows)


def _neighbours(order: list[Tool], pairs: list[dict]) -> str:
    """The neighbours not clearly apart on F2, lest the order read as more certain than it is."""
    published = _published(order)
    if len(published) < 2:
        return "Fewer than two published tools: nothing to compare."
    clear = {(row["first"], row["second"]): row["clear"] for row in pairs}
    close = [
        f"{a.name} and {b.name}" for a, b in pairwise(published) if not clear[(a.name, b.name)]
    ]
    if not close:
        return "Every tool's F2 is clearly apart from its neighbour's (Holm-corrected)."
    return "Not clearly apart on F2 (Holm-corrected): " + "; ".join(close) + "."


def _references(order: list[Tool]) -> list[str]:
    """The reference rows: not tools, outside every order and test."""
    if not order:
        return []
    return [
        "## Reference rows",
        "",
        "Not tools: outside every order and test. `passthrough` returns the text unchanged "
        "(100% leaked, recall 0); `patterns` is a simple rule, a floor for the tools.",
        "",
        *_main(order),
    ]


def _paired_section(tiers: list[str], pairs: dict[str, dict[str, list[dict]]]) -> list[str]:
    """The paired tests of each tier, F2 then leak."""
    lines = [
        "## Paired differences",
        "",
        "Two tools of one tier on the same records, A the one higher in that tier's table, in "
        "percentage points: for F2 above zero A scored higher, for the leak below zero A left "
        "less. p is from a permutation test over the clusters "
        f"({PERMUTATIONS:,} swaps); p, Holm corrects it per measure over the tier's published "
        f"pairs, and * marks p, Holm < {ALPHA}. A lower and B lower count the records on which "
        "each tool's own value is lower.",
        "",
    ]
    for tier in tiers:
        for measure, title, _, _ in PAIRED:
            rows = [_paired_cells(pair) for pair in pairs[tier][measure]]
            lines += [
                f"`{tier}`, {title}:",
                "",
                *(_table(PAIRED_HEADER, rows) if rows else NO_PAIRS),
            ]
    return lines


def _paired_cells(row: dict) -> list:
    return [
        row["first"],
        row["second"],
        _diff(row),
        _p_value(row["p"]),
        _p_value(row["p_holm"]) + ("*" if row["clear"] else ""),
        row["n"],
        row["first_lower"],
        row["second_lower"],
        row["tied"],
    ]


def _diff(row: dict) -> str:
    """A difference in points with its interval."""
    ci = row["ci95"]
    difference = "—" if row["difference"] is None else _points(row["difference"], sign=True)
    if ci:
        difference += f" ({_points(ci[0], sign=True)} to {_points(ci[1], sign=True)})"
    return difference


def _p_value(value: float | None) -> str:
    """A p to four decimals; one that would show as 0.0000 is under 0.0001."""
    return "—" if value is None else f"{value:.4f}" if value >= 0.00005 else "< 0.0001"


def percent(value: float | None) -> str:
    """A rate as a percentage to one decimal, halves rounded up: 31.25% is 31.3%."""
    return "—" if value is None else f"{_points(value)}%"


def _points(value: float, sign: bool = False) -> str:
    """A fraction in percentage points to one decimal, halves rounded up from the stored value."""
    shown = (Decimal(repr(value)) * 100).quantize(Decimal("0.1"), ROUND_HALF_UP)
    return f"{shown:+}" if sign else f"{shown}"


def _interval(found: dict) -> str:
    rate = percent(found["rate"]) + ("†" if found.get("indicative") else "")
    ci = found.get("ci95")
    return f"{rate} ({_points(ci[0])}–{_points(ci[1])})" if ci else rate


def _rate(found: dict, name: str) -> float | None:
    return found[name]["rate"]


def _table(header: list[str], rows: list[list]) -> list[str]:
    return [
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
        *("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows),
        "",
    ]
