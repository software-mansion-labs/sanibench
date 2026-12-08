"""What a run records of its code (digests of the scoring files, the git commit), how a path is
shown, and the guard on a run folder."""

import hashlib
import os
import subprocess
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent


def _files(pattern: str) -> list[str]:
    return sorted(path.relative_to(PACKAGE).as_posix() for path in PACKAGE.glob(pattern))


SCORING = (
    "scoring/wordlists.py",
    "text.py",
    "scoring/leakage.py",
    "scoring/evidence.py",
    "files.py",
    "tools/answers.py",
    "dataset/classes.py",
    "dataset/classes.toml",
    "dataset/records.py",
    "dataset/profiles/__init__.py",
    "tools/setup.py",
    "dataset/data.py",
    "dataset/identifiers.py",
    "dataset/markup.py",
    "tools/base.py",
    "tools/tool_maps.py",
    "runner.py",
    *_files("scoring/textmatch/*.py"),
    *_files("dataset/profiles/*.toml"),
    *_files("tools/maps/*.toml"),
)
STAGE2 = ("measures/aggregate.py", "measures/stats.py", "measures/report.py")


def scoring_code() -> dict[str, str]:
    """SHA-256 of each file of SCORING and STAGE2, by its path in the package."""
    return {
        name: hashlib.sha256((PACKAGE / name).read_bytes()).hexdigest()
        for name in (*SCORING, *STAGE2)
    }


def git_state(path: Path) -> dict | None:
    """The commit of the repository holding `path` and whether it has uncommitted changes, or None
    when there is no repository."""
    try:
        return {
            "commit": _git(path, "rev-parse", "HEAD"),
            "dirty": bool(_git(path, "status", "--porcelain")),
        }
    except (OSError, subprocess.CalledProcessError):
        return None


def tracked_changes(path: Path) -> bool | None:
    """Whether the repository holding `path` has changes to tracked files (untracked ones do not
    count); None without git."""
    try:
        return bool(_git(path, "status", "--porcelain", "--untracked-files=no"))
    except (OSError, subprocess.CalledProcessError):
        return None


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


def shown(path: Path, root: Path | None = None) -> str:
    """A path relative to `root` or with home as ~, so no user name shows; symlinks not followed."""
    path = Path(os.path.abspath(path))
    bases = [] if root is None else [Path(os.path.abspath(root)), root.resolve()]
    for base in bases:
        if path.is_relative_to(base):
            return path.relative_to(base).as_posix()
    if path.is_relative_to(Path.home()):
        return "~/" + path.relative_to(Path.home()).as_posix()
    return path.as_posix()


def unignored(folder: Path) -> str:
    """Why records may not be written to the folder: a repository that does not ignore it; "" when
    they may, also with no git or repository, as there is nothing to commit the texts into."""
    probe = (folder / "in").resolve()
    place = next(p for p in probe.parents if p.exists())
    try:
        found = subprocess.run(
            ["git", "-C", str(place), "check-ignore", "-q", "--no-index", str(probe)],
            capture_output=True,
        )
    except OSError:
        return ""
    if found.returncode != 1:
        return ""
    return (
        f"{folder} lies in a repository that does not ignore it: put the run under results/ or "
        "outside the repository"
    )
