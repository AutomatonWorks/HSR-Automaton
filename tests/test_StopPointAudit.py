from pathlib import Path

from automaton_commons.tools.StopPointAudit import Findings

SRC = Path(__file__).resolve().parents[1] / "hsr_automaton"


def test_EveryPollingLoopReachesAStopPoint():
    assert Findings(SRC) == []
