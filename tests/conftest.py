"""Gemeinsame Fixtures: die Mini-Instanz, an der jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from rsk_scenario import Instanz  # noqa: E402


@pytest.fixture
def mini():
    """Beispiel A der App: stark korreliert, n = 8, p = w + 10, c = 136. Handrechnung: Rundung 170, U = 189, Optimum 185, 26 Knoten, 1 096 Zellen."""
    w = (11, 21, 23, 29, 36, 44, 53, 55)
    return Instanz(w, tuple(x + 10 for x in w), 136)
