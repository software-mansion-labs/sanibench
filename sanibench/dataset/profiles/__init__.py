"""Profiles: a policy per class of `classes.toml`; default.toml is official, others presets. The
official profile has no `[policy]`: each class takes its `default`. `organizations` and
`public_bodies` say whether what those holders hold counts."""

import hashlib
import json
import tomllib
from dataclasses import dataclass, field, replace
from functools import cache
from pathlib import Path

from sanibench.dataset.classes import POLICIES, classes

FOLDER = Path(__file__).resolve().parent
DEFAULT = FOLDER / "default.toml"
DOCUMENTS = FOLDER / "documents.toml"
_SCOPES = ("count", "ignore")
SCOPE_OF = {"organization": "organizations", "public_body": "public_bodies"}
_HEADER = ("name", "title", "source", "organizations", "public_bodies")
_OPTIONAL = ("documents",)


@dataclass(frozen=True)
class DocumentSet:
    """The documents a rule counts, as `documents.toml` names them: a record is one when every
    condition given holds (`country`, `sets` and `exclude_sets` are values of its header)."""

    title: str
    country: list[str] | None = None
    sets: list[str] | None = None
    exclude_sets: list[str] = field(default_factory=list)

    def has(self, record: dict) -> bool:
        """Whether a record (an evidence line of `records.jsonl`, or a header) is one of them."""
        return (
            (self.country is None or record.get("country") in self.country)
            and (self.sets is None or record.get("set") in self.sets)
            and record.get("set") not in self.exclude_sets
        )


@dataclass(frozen=True)
class Profile:
    """A profile file's content; one built in code hashes as its file."""

    name: str
    title: str
    source: str
    organizations: str
    public_bodies: str
    policies: dict[str, str]
    documents: str | None = None

    @property
    def digest(self) -> str:
        """The hash of what the profile decides."""
        return profile_hash(self.policies, self.organizations, self.public_bodies, self.documents)

    def on(self, documents: str) -> "Profile":
        """The profile counting only the documents of a set of `documents.toml`."""
        _check_documents(documents)
        return replace(self, documents=documents)

    @property
    def counted(self) -> DocumentSet | None:
        """The set of documents the profile counts, None when it counts all."""
        return document_sets()[self.documents] if self.documents else None

    def counts(self, record: dict) -> bool:
        """Whether a record (an evidence line, or a header) is one of the profile's documents."""
        documents = self.counted
        return documents is None or documents.has(record)

    def policy(self, name: str, holder: str | None) -> str:
        """The class's policy, or ignore if the profile leaves out the holder (`Record.holder`)."""
        scope = SCOPE_OF.get(holder)
        return "ignore" if scope and getattr(self, scope) == "ignore" else self.policies[name]


def profile_hash(
    policies: dict[str, str],
    organizations: str,
    public_bodies: str,
    documents: str | None = None,
) -> str:
    """What a profile decides, hashed: not its file's order, comments, name or source.
    `documents` is left out when none, so earlier digests hold."""
    decided = {"organizations": organizations, "public_bodies": public_bodies, "policies": policies}
    payload = json.dumps(
        decided | ({"documents": documents} if documents else {}),
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def default_profile() -> Profile:
    """The official profile, default.toml."""
    return load_profile(DEFAULT)


def load_profile(path: Path) -> Profile:
    """A profile file, checked against the class table; an error names the file and the fault."""
    with path.open("rb") as file:
        content = tomllib.load(file)
    if unknown := sorted(set(content) - {"profile", "policy"}):
        raise ValueError(f"{path.name}: unknown sections {', '.join(unknown)}")
    header, given = (content.get(key, {}) for key in ("profile", "policy"))
    if not all(isinstance(part, dict) for part in (header, given)):
        raise ValueError(f"{path.name}: profile and policy are tables")
    header = _header(path, header)
    if header["name"] == "default":
        if given:
            raise ValueError(
                f"{path.name}: the official profile takes its policies from the class table"
            )
        given = {one_id: one.default for one_id, one in classes().items()}
    policies = _policies(path.name, given)
    _check_left_out(path.name, header, policies)
    return Profile(**header, policies=policies)


def profile_of(options: dict) -> Profile:
    """The preset a tool section's `rules` names, else the official profile."""
    if "rules" not in options:
        return default_profile()
    found = {name: one for name, one in presets().items() if name != "default"}
    if options["rules"] not in found:
        raise ValueError(f"rules {options['rules']!r} is not one of {', '.join(found)}")
    return found[options["rules"]]


def presets() -> dict[str, Profile]:
    """The profiles shipped with SaniBench, by name, the default one first."""
    paths = sorted(path for path in FOLDER.glob("*.toml") if path not in (DEFAULT, DOCUMENTS))
    return {"default": default_profile()} | {path.stem: load_profile(path) for path in paths}


def counted_records(records: list, profile: Profile) -> list:
    """The records of the profile's documents, all of them when it names none."""
    return [record for record in records if profile.counts(record.meta)]


@cache
def document_sets() -> dict[str, DocumentSet]:
    """The named sets of documents of `documents.toml`."""
    with DOCUMENTS.open("rb") as file:
        return {name: DocumentSet(**given) for name, given in tomllib.load(file).items()}


def _header(path: Path, header: dict) -> dict:
    """The [profile] table, checked."""
    if not set(_HEADER) <= set(header) <= {*_HEADER, *_OPTIONAL}:
        raise ValueError(
            f"{path.name}: [profile] has {', '.join(_HEADER)} and may have {', '.join(_OPTIONAL)}"
        )
    for key in ("organizations", "public_bodies"):
        if header[key] not in _SCOPES:
            raise ValueError(f"{path.name}: {key} is one of {', '.join(_SCOPES)}")
    if "documents" in header:
        _check_documents(header["documents"], f"{path.name}: ")
    return header


def _check_documents(documents: str, where: str = "") -> None:
    """Refuse a name that is not a set of `documents.toml`; `where` starts the message."""
    if documents not in document_sets():
        raise ValueError(
            f"{where}documents {documents!r} is not one of {', '.join(document_sets())} "
            "(documents.toml)"
        )


def _policies(file: str, given: dict) -> dict[str, str]:
    """The policy of every class, checked against the class table."""
    table = classes()
    if unknown := sorted(set(given) - set(table)):
        raise ValueError(f"{file}: unknown classes {', '.join(unknown)}, see docs/CLASSES.md")
    policies = {}
    for one_id, one in table.items():
        policy = given.get(one_id)
        if policy is not None and policy not in POLICIES:
            raise ValueError(f"{file}: {one_id} {policy!r} is not one of {', '.join(POLICIES)}")
        if one.level == "locked":
            if policy not in (None, "must"):
                raise ValueError(f"{file}: {one_id} is locked, its policy is always must")
            policy = "must"
        elif policy is None:
            raise ValueError(f"{file}: {one_id} has no policy")
        policies[one_id] = policy
    return policies


def _check_left_out(file: str, header: dict, policies: dict[str, str]) -> None:
    """A class of a left-out holder must read `ignore`, so profiles that score alike hash alike."""
    if header["organizations"] == "ignore" and header["public_bodies"] != "ignore":
        raise ValueError(
            f"{file}: organizations = ignore leaves out public bodies (courts, authorities, "
            "central bodies) too: public_bodies is ignore"
        )
    for one_id, one in classes().items():
        scope = SCOPE_OF.get(one.holder)
        if scope and header[scope] == "ignore" and policies[one_id] != "ignore":
            raise ValueError(
                f"{file}: {one_id} is held by {scope.replace('_', ' ')}, which this profile "
                "leaves out: its policy is ignore"
            )
