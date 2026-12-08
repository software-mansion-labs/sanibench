"""The frozen set of an Extra run: loaded with its manifest, and copied into the run folder."""

import shutil
from pathlib import Path

from sanibench.extra.common.answered import digest, read_manifest
from sanibench.extra.common.items import Item, load_items
from sanibench.files import read_json

SET_FILE = "data/test.jsonl"
FROZEN = "MANIFEST.json"
TEST = "test.jsonl"


def load_frozen(folder: Path, dry_run: int | None = None) -> tuple[list[Item], dict]:
    path = folder / SET_FILE
    if dry_run is not None:
        return load_items(path)[:dry_run], {"sha256": digest(path)}
    return load_items(path), {**read_json(folder / FROZEN), "sha256": digest(path)}


def save_set(folder: Path, run: Path) -> None:
    run.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(folder / SET_FILE, run / TEST)


def load_saved(run: Path) -> tuple[list[Item], dict]:
    manifest = read_manifest(run)
    if digest(run / TEST) != manifest["set"]:
        raise ValueError(f"{TEST} is not the set the run was made with")
    return load_items(run / TEST), manifest
