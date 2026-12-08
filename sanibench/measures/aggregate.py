"""Stage 2: a profile's results from stage 1's evidence (docs/METRICS.md, "Aggregation")."""

from functools import cache
from pathlib import Path

from sanibench.dataset.classes import classes
from sanibench.dataset.profiles import Profile, default_profile
from sanibench.files import read_json, read_lines
from sanibench.measures.stats import DIGITS, f_measure, f_score, mean, ratio, summed
from sanibench.provenance import STAGE2, scoring_code
from sanibench.tools.setup import belongs, resolve

Units = dict[str, dict[str, list[int]]]
View = tuple[str, str]
Mentions = tuple[str | None, str | None, set[str] | None]

MEASURES = (
    "f2",
    "f2_record",
    "leak",
    "precision",
    "recall",
    "leak_direct",
    "leak_indirect",
    "persons_leaked",
    "over_masked",
    "over_masked_unlabelled",
    "over_masked_keep",
    "keep_masked",
    "recall_category",
    "failed",
)
MENTION_ONLY = ("recall_category",)
PROFILE_ONLY = (
    "f2",
    "f2_record",
    "precision",
    "recall",
    "over_masked",
    "over_masked_unlabelled",
    "over_masked_keep",
    "keep_masked",
    "failed",
)
RECORD_VIEWS = ("lang", "set", "origin", "form", "domain")
MENTION_VIEWS = ("holder", "identifier", "class")
VIEWS = (*MENTION_VIEWS, *RECORD_VIEWS)
HOLDER_KINDS = {"person": "person", "organization": "organization", "public_body": "organization"}
KINDS = {"indirect_reference": "indirect", "indirect_attribute": "indirect"}
F_BETA = 2
THIN_MENTIONS, THIN_CLUSTERS = 30, 10
FEW_CLUSTERS = 100
TABLE = "dataset/classes.toml"


def aggregate(folder: Path, profile: Profile | None, tools: list[str] | None = None) -> dict:
    """Every tool's results in an evidence folder for a profile (None: the official one)."""
    manifest = read_json(folder / "manifest.json")
    changed = stale(manifest["scoring"])
    if TABLE in changed:
        raise ValueError(f"the evidence was written under another {TABLE}: write it again")
    profile = profile or default_profile()
    records = scoped({row["id"]: row for row in read_lines(folder / "records.jsonl")}, profile)
    out = {
        "profile": {"name": profile.name, "digest": profile.digest},
        **(
            {"documents": {"title": profile.counted.title, "records": len(records)}}
            if profile.documents
            else {}
        ),
        "dataset": manifest["dataset"],
        "scoring": manifest["scoring"],
        "stale": changed,
        "mentions": policy_counts(records, profile),
        "not_set_up": [],
        "tools": {},
    }
    views = view_values(records)
    for name in tools or list(manifest["tools"]):
        if name not in manifest["tools"]:
            raise ValueError(f"{name}: not in the evidence manifest (left out of the report)")
        config = manifest["tools"][name]["tool_config"]
        if not belongs(resolve(name, config), profile):
            out["not_set_up"].append(name)
            continue
        scored = Scored(records, read_lines(folder / name / "evidence.jsonl"), profile)
        out["tools"][name] = {
            "records": len(scored.evidence),
            "measures": scored.measures(),
            "views": {"=".join(view): scored.measures(view) for view in views},
        }
    return out


class Scored:
    """A tool's evidence under a profile."""

    def __init__(self, records: dict[str, dict], evidence: list[dict], profile: Profile):
        self.records = records
        self.cluster = clusters_of(records)
        self.policies = policies_of(records, profile)
        self.evidence = evidence_in(records, evidence)
        self.units = units_with(records, self.evidence, self.policies)
        self.few = few_clusters(profile)

    def measures(self, view: View | None = None) -> dict[str, dict]:
        units = self.units if view is None else self._units_in(*view)
        return measures(units, self.cluster, _profile_level(view), self.few)

    def _units_in(self, field: str, value: str) -> Units:
        """The units of the records of a view, or of its mentions."""
        if field in RECORD_VIEWS:
            lines = [x for x in self.evidence if str(self.records[x["id"]][field]) == value]
            return units_with(self.records, lines, self.policies)
        mentions = {
            "holder": (value, None, None),
            "identifier": (None, value, None),
            "class": (None, None, {value}),
        }[field]
        return units_with(self.records, self.evidence, self.policies, mentions)


def scoped(records: dict[str, dict], profile: Profile) -> dict[str, dict]:
    """The records a profile counts: all, or those of its documents (an error when none is)."""
    if not profile.documents:
        return records
    found = {key: record for key, record in records.items() if profile.counts(record)}
    if not found:
        raise ValueError(f"no record of the evidence is one of {profile.counted.title!r}")
    return found


def policy_counts(
    records: dict[str, dict], profile: Profile, mentions: Mentions | None = None
) -> dict[str, int]:
    """The mentions of the records, those the view takes, by the policy the profile gives them."""
    counts = dict.fromkeys(("must", "keep", "ignore"), 0)
    for record in records.values():
        for group in record["groups"]:
            if selects(mentions, group):
                counts[policy_of(group, profile)] += group["mentions"]
    return counts


def view_values(records: dict[str, dict]) -> list[View]:
    """Every view the records have, in the order of VIEWS, values sorted."""
    found: dict[str, set] = {field: set() for field in VIEWS}
    for record in records.values():
        for field in RECORD_VIEWS:
            found[field].add(str(record[field]))
        for group in record["groups"]:
            found["holder"].add(holder_kind(group["holder"]))
            found["class"].add(group["class"])
            if (kind := class_kind(group["class"])) is not None:
                found["identifier"].add(kind)
    return [(field, value) for field in VIEWS for value in sorted(found[field])]


def stale(written: dict[str, str]) -> list[str]:
    """The files of stage 1 whose code differs from the evidence's (its manifest's `scoring`)."""
    now = scoring_code()
    return sorted(
        name
        for name in now.keys() | written.keys()
        if name not in STAGE2 and now.get(name) != written.get(name)
    )


def thin(found: dict | None) -> bool:
    """Whether a share is too thin to show as a rate; it still counts in every total."""
    if not found or not found.get("n"):
        return True
    return found["n"] < THIN_MENTIONS or (found.get("units") or found["records"]) < THIN_CLUSTERS


def clusters_of(records: dict[str, dict]) -> dict[str, str]:
    return {record["id"]: record["cluster"] for record in records.values()}


def policies_of(records: dict[str, dict], profile: Profile) -> dict[str, list[str]]:
    """Each record's policy of each group, worked out once for every view."""
    return {
        key: [policy_of(group, profile) for group in record["groups"]]
        for key, record in records.items()
    }


def evidence_in(records: dict[str, dict], evidence: list[dict]) -> list[dict]:
    return [line for line in evidence if line["id"] in records]


def units_with(
    records: dict[str, dict],
    evidence: list[dict],
    policies: dict[str, list[str]],
    mentions: Mentions | None = None,
) -> Units:
    """Per measure, {record: unit} of every record answered, for the mentions the view takes."""
    out: Units = {}
    for line in evidence:
        for name, unit in record_units(
            records[line["id"]], line, policies[line["id"]], mentions
        ).items():
            out.setdefault(name, {})[line["id"]] = unit
    return out


def few_clusters(profile: Profile) -> int:
    """The fewest clusters a view needs to stand on: none for the whole dataset."""
    return FEW_CLUSTERS if profile.documents else 0


def policy_of(group: dict, profile: Profile) -> str:
    if group["class"] not in profile.policies:
        raise ValueError(f"{group['class']}: no class of this classes.toml (evidence of another)")
    return profile.policy(group["class"], group["holder"])


def record_units(
    record: dict, evidence: dict, policies: list[str], mentions: Mentions | None = None
) -> dict[str, list[int]]:
    """One record's counts per measure: [hits, total], or [tp, fp, fn, tn] for `tokens`."""
    groups, found, status = record["groups"], evidence["groups"], evidence["status"]
    failed = status == "failed"
    chosen = [selects(mentions, group) for group in groups]
    must = [g for g, p in enumerate(policies) if p == "must" and chosen[g]]
    keep = [g for g, p in enumerate(policies) if p == "keep" and chosen[g]]
    kind = [class_kind(group["class"]) for group in groups]

    def share(among: list[int]) -> list[int]:
        return [sum(found[g]["leak_any"] for g in among), sum(groups[g]["mentions"] for g in among)]

    units: dict[str, list[int]] = {}
    if sum(groups[g]["mentions"] for g in must):
        units["leak"] = share(must)
        direct = [g for g in must if kind[g] == "direct"]
        units["leak_direct"] = share(direct)
        units["leak_indirect"] = share([g for g in must if kind[g] == "indirect"])
        persons = {g for g in direct if holder_kind(groups[g]["holder"]) == "person"}
        units["persons_leaked"] = persons_leaked(record["entities"], evidence["entities"], persons)
    units["recall_category"] = [
        sum(found[g]["tok_point_masked"] for g in must),
        sum(groups[g]["tok_point"] for g in must),
    ]
    if keep and not failed:
        units["keep_masked"] = [
            sum(found[g]["masked"] for g in keep),
            sum(groups[g]["mentions"] for g in keep),
        ]
    outside, outside_masked = record["tok_unlabelled"], evidence["tok_unlabelled_masked"]
    tokens = ([g["tok_point"] for g in groups], [g["tok_all"] for g in groups], outside)
    masked = (
        [g["tok_point_masked"] for g in found],
        [g["tok_all_masked"] for g in found],
        outside_masked,
    )
    units["tokens"] = token_counts(policies, tokens, masked)
    tp, fp, fn, tn = units["tokens"]
    shares = {
        "over_masked": [fp, fp + tn],
        "over_masked_unlabelled": [outside_masked, outside],
        "over_masked_keep": [fp - outside_masked, fp + tn - outside],
    }
    units |= {name: [0, 0] if failed else unit for name, unit in shares.items()}
    units["failed"] = [int(failed), 1]
    return units


def persons_leaked(held: list[list[int]], left: list[list[int]], among: set[int]) -> list[int]:
    """[left, all] of the entities that have a mention in the groups `among`: those with one of
    them left whole or in part. `held` and `left` list each entity's groups, all and left."""
    found = [e for e, groups in enumerate(held) if among.intersection(groups)]
    return [sum(bool(among.intersection(left[e])) for e in found), len(found)]


def selects(mentions: Mentions | None, group: dict) -> bool:
    """Whether a view of mentions (holder, identifier kind, classes) takes this group; each None
    takes all, and so does a view of None."""
    if mentions is None:
        return True
    holder, kind, among = mentions
    return (
        (holder is None or holder_kind(group["holder"]) == holder)
        and (kind is None or class_kind(group["class"]) == kind)
        and (among is None or group["class"] in among)
    )


def token_counts(
    policies: list[str], tokens: tuple[list, list, int], masked: tuple[list, list, int]
) -> list[int]:
    """A record's [tp, fp, fn, tn]; a group neither `must` nor `keep` counts nowhere."""
    (point, every, outside), (point_masked, every_masked, outside_masked) = tokens, masked
    must = [g for g, policy in enumerate(policies) if policy == "must"]
    keep = [g for g, policy in enumerate(policies) if policy == "keep"]
    tp = sum(point_masked[g] for g in must)
    fp = outside_masked + sum(every_masked[g] for g in keep)
    tn = outside + sum(every[g] for g in keep) - fp
    return [tp, fp, sum(point[g] for g in must) - tp, tn]


def holder_kind(holder: str | None) -> str:
    """A holder as the views know it: a public body counts as an organization."""
    return HOLDER_KINDS.get(holder, "unassigned")


@cache
def class_kind(name: str) -> str | None:
    """A class's identifier type, the two indirect ones as one; None outside the class table."""
    one = classes().get(name)
    return None if one is None else KINDS.get(one.identifier, one.identifier)


def measures(
    units: Units,
    cluster: dict[str, str],
    profile_level: bool = True,
    min_clusters: int = 0,
) -> dict[str, dict]:
    """Each measure's counts, value and 95% interval.

    A view of fewer than `min_clusters` clusters makes every measure indicative."""
    tokens = units.get("tokens", {})
    out: dict[str, dict] = {}
    for name in MEASURES:
        if name in (MENTION_ONLY if profile_level else PROFILE_ONLY):
            out[name] = None
        elif name == "f2":
            out[name] = _f2(tokens, cluster)
        elif name in ("precision", "recall"):
            out[name] = _token_share(name, tokens, cluster)
        elif name == "f2_record":
            out[name] = _by_record(tokens, cluster)
        elif name == "failed":
            out[name] = _failed(units.get(name, {}))
        else:
            out[name] = _share(units.get(name, {}), cluster)
    if len({cluster[key] for key in tokens}) < min_clusters:
        for found in filter(None, out.values()):
            found["indicative"] = True
    return out


def _f2(units: dict[str, list[int]], cluster: dict) -> dict:
    """F2 with the interval of `stats.f_measure`."""
    pooled = summed(units, cluster)
    count = [sum(unit[i] for unit in pooled) for i in range(3)]
    return {"count": count, **f_measure(pooled, F_BETA)}


def _token_share(name: str, units: dict[str, list[int]], cluster: dict) -> dict:
    """Precision or recall as a share of tokens."""
    other = 1 if name == "precision" else 2
    shares = {key: [unit[0], unit[0] + unit[other]] for key, unit in units.items()}
    return _share(shares, cluster)


def _by_record(units: dict[str, list[int]], cluster: dict) -> dict:
    """F2 averaged over the records; one with nothing to mask and nothing masked scores 1."""
    own = {}
    for key, unit in units.items():
        score = f_score([unit], F_BETA)
        own[key] = [1.0 if score is None else score, 1]
    found = mean(summed(own, cluster))
    return {"count": [found["n"]], **found}


def _failed(units: dict[str, list[int]]) -> dict:
    """The records that failed: their count and share."""
    hits, total = (sum(unit[i] for unit in units.values()) for i in (0, 1))
    return {"count": [hits, total], "rate": round(hits / total, DIGITS) if total else None}


def _share(units: dict[str, list[int]], cluster: dict) -> dict:
    """A share of mentions or tokens with the Korn–Graubard interval."""
    count = [sum(unit[i] for unit in units.values()) for i in (0, 1)]
    return {"count": count, **ratio(units, True, cluster)}


def _profile_level(view: View | None) -> bool:
    return view is None or view[0] in RECORD_VIEWS
