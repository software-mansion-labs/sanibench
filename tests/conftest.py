import sys

import pytest

from sanibench.config import Config
from sanibench.measures import stats
from tests.helpers import FIXTURES


@pytest.fixture(autouse=True)
def _no_vendor(monkeypatch):
    """No real tool runs, whatever the shell or the venv hold."""
    monkeypatch.delenv("VELONOS_REPO", raising=False)
    monkeypatch.delenv("VELONOS_BRIDGE", raising=False)
    monkeypatch.setitem(sys.modules, "presidio_analyzer", None)


@pytest.fixture
def few_draws(monkeypatch):
    """For tests that need the statistics to run, not to be precise."""
    monkeypatch.setattr(stats, "PERMUTATIONS", 99)


@pytest.fixture
def config(tmp_path) -> Config:
    return Config(root=tmp_path, data_dir=FIXTURES, results_dir=tmp_path / "results")
