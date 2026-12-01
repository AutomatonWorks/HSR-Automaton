from pathlib import Path

from automaton_commons.tools.StopPointAudit import Findings

SRC = Path(__file__).resolve().parents[1] / "src"


def test_EveryPollingLoopReachesAStopPoint():
    assert Findings(SRC) == []
