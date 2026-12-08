"""A record, its labels and the dataset."""

import hashlib
import json
from dataclasses import asdict, dataclass, field
from functools import cached_property

from sanibench.dataset.classes import classes
from sanibench.dataset.profiles import Profile, default_profile

_ENTITY_HOLDERS = {"p": "person", "o": "organization"}
_PUBLIC_BODIES = frozenset({"organization/court", "organization/authority", "organization/central"})
_SOLE_TRADER = "organization/sole_trader"


def entity_key(entity: str | None, value: str) -> str:
    """Whom a mention names: its `@` entity, else its value, so mentions written alike are one."""
    return entity or "=" + value


@dataclass(frozen=True)
class Span:
    """A label: where it stands, its class (label and subtype) and its entity, but no policy."""

    start: int
    end: int
    label: str
    entity: str | None = None
    subtype: str | None = None

    @property
    def class_id(self) -> str:
        return f"{self.label}/{self.subtype}" if self.subtype else self.label


@dataclass
class Record:
    id: str
    text: str
    spans: list[Span]
    meta: dict = field(default_factory=dict)

    @property
    def lang(self) -> str:
        """The language of its country: `pl` for Poland, else `en`."""
        return "pl" if self.meta.get("country") == "pl" else "en"

    @property
    def origin(self) -> str | None:
        """The origin, a filled-in official form (`source: template`) as "form", not "human"."""
        if self.meta.get("origin") == "human" and self.meta.get("source") == "template":
            return "form"
        return self.meta.get("origin")

    @property
    def cluster(self) -> str:
        """The unit of intervals and tests: its `cluster` header, else its own id."""
        return self.meta.get("cluster", self.id)

    def value(self, span: Span) -> str:
        return self.text[span.start : span.end]

    def holder(self, span: Span) -> str | None:
        """The holder its class fixes, else its entity's (`@pN`, `@oN`, `@aN`), or None."""
        one = classes().get(span.class_id)
        if one is not None and one.holder != "by_entity":
            return None if one.holder == "none" else one.holder
        entity = span.entity or ""
        if entity.startswith("a"):
            entity = self.meta.get("address_of", {}).get(entity, "")
        return self._organizations.get(entity) or _ENTITY_HOLDERS.get(entity[:1])

    def policy(self, span: Span, profile: Profile) -> str:
        return profile.policy(span.class_id, self.holder(span))

    @cached_property
    def _organizations(self) -> dict[str, str]:
        """The `oN` entities whose names make them a public body or a person."""
        classes_of: dict[str, set[str]] = {}
        for span in self.spans:
            if span.label == "organization" and (span.entity or "").startswith("o"):
                classes_of.setdefault(span.entity, set()).add(span.class_id)
        kinds = {}
        for entity, found in classes_of.items():
            if found & _PUBLIC_BODIES:
                kinds[entity] = "public_body"
            elif found == {_SOLE_TRADER}:
                kinds[entity] = "person"
        return kinds


@dataclass
class Dataset:
    """The records of a dataset folder."""

    records: list[Record]

    def fingerprint(self) -> str:
        """A digest of the records, each label with its official-profile policy."""
        profile = default_profile()
        rows = [
            {
                **asdict(record),
                "spans": [
                    {**asdict(span), "policy": record.policy(span, profile)}
                    for span in record.spans
                ],
            }
            for record in self.records
        ]
        payload = json.dumps(rows, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()[:16]
