"""Profiles: the loader, the presets, the digest, and the policy of a mention by its holder."""

import subprocess
import sys
from dataclasses import replace
from operator import itemgetter

import pytest

from sanibench.dataset import profiles
from sanibench.dataset.classes import classes
from sanibench.dataset.profiles import DEFAULT, default_profile, load_profile, presets, profile_hash
from tests.helpers import cases

WHY = itemgetter("why")
OPEN = [one for one in classes().values() if one.level != "locked"]
LOCKED = {(one.id, "must") for one in classes().values() if one.level == "locked"}
EVERY_MUST = profile_hash(dict.fromkeys(classes(), "must"), "count", "count")
PINNED = "032be0c856013b36"


@pytest.mark.parametrize("row", cases("profiles-files"), ids=WHY)
def test_a_profile_file_hashes_what_it_decides_or_is_refused_naming_the_fault(tmp_path, row):
    header = {
        "name": "mine",
        "title": "A profile",
        "source": "A source",
        "organizations": "count",
        "public_bodies": "count",
    }
    header |= row.get("profile", {})
    out = row.get("left_out", ())
    policies = {one.id: "ignore" if one.holder in out else "must" for one in OPEN}
    policies |= row.get("policies", {})
    lines = ["[profile]", *(f'{key} = "{value}"' for key, value in header.items()), "[policy]"]
    lines += [f'"{key}" = "{value}"' for key, value in policies.items() if value]
    text = "\n".join(lines) + "\n" + row.get("extra", "")
    for old, new in row.get("replace", []):
        text = text.replace(old, new)
    path = tmp_path / f"{row.get('file', header['name'])}.toml"
    path.write_text(row.get("raw", text), "utf-8")
    if "message" in row:
        with pytest.raises(ValueError, match=row["message"]):
            load_profile(path)
        return
    profile = load_profile(path)
    assert [profile.organizations, profile.public_bodies] == row.get("scopes", ["count", "count"])
    assert (profile.digest == EVERY_MUST) is row["same"]


def test_the_presets_follow_the_rules_their_sources_state_and_differ():
    found = presets()
    assert next(iter(found)) == "default" and len({p.digest for p in found.values()}) == len(found)
    for name, profile in found.items():
        assert profile.source.strip() and profile.title.strip(), name
        assert profile.policies.items() >= LOCKED, name
        assert profile.organizations == "count" or profile.public_bodies == "ignore", name
    assert (found["default"].organizations, found["default"].public_bodies) == ("count", "count")
    assert {found["locked-only"].policies[one.id] for one in OPEN} == {"keep"}
    official, persons = found["default"].policies, found["persons-only"].policies
    left_out = {name for name, one in classes().items() if one.holder == "organization"}
    left_out.add("organization/central")
    assert {name for name in official if persons[name] != official[name]} == left_out
    assert {persons[name] for name in left_out} == {"ignore"}


def test_the_digest_is_order_free_pinned_and_the_same_in_another_interpreter():
    """A change to how a profile is hashed must be seen: published digests would stop matching."""
    for policies in ({"email": "must", "amount": "keep"}, {"amount": "keep", "email": "must"}):
        assert profile_hash(policies, "count", "count") == PINNED
    code = "from sanibench.dataset.profiles import default_profile; print(default_profile().digest)"
    env = {"PYTHONHASHSEED": "12345", "PATH": "", "PYTHONDONTWRITEBYTECODE": "1"}
    other = subprocess.check_output([sys.executable, "-c", code], env=env, cwd=DEFAULT.parents[3])
    assert other.decode().strip() == default_profile().digest


@pytest.fixture
def documents_file(tmp_path, monkeypatch):
    path = tmp_path / "documents.toml"
    monkeypatch.setattr(profiles, "DOCUMENTS", path)
    yield path
    profiles.document_sets.cache_clear()


def test_a_record_must_meet_every_condition_of_a_set_of_documents(documents_file):
    path = documents_file
    path.write_text('[a]\ntitle = "A"\ncountry = ["pl"]\nsets = ["nsa", "core"]\n', "utf-8")
    profiles.document_sets.cache_clear()
    has = profiles.document_sets()["a"].has
    assert has({"country": "pl", "set": "nsa"})
    assert not has({"country": "en-us", "set": "nsa"}) and not has({"country": "pl", "set": None})


@pytest.mark.parametrize("row", cases("profiles-policy"), ids=WHY)
def test_a_mention_takes_its_class_s_policy_unless_the_profile_leaves_out_its_holder(row):
    profile = replace(presets()[row["profile"]], **row.get("scopes", {}))
    assert profile.policy(row["class"], row.get("holder")) == row["policy"]
