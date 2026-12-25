"""Stage list scrolling in the Interastral Guide and the stage picker's Trailblaze Power handling."""

import numpy as np
import pytest

from automaton_commons.gui.menus import StageSelectCore
from hsr_automaton.gui import StageSelectLogic
from hsr_automaton.gui.StageSelectLogic import StageSelectHooks
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation import Guide as GuideModule
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.reporting.Report import Report

ROW_PX = 134  # one stage row at 1080p


class _Box:
    # the FHD stage list area, 595 px high
    def GetTopLeftCoords(self):
        return [1183, 289]

    def GetBottomRightCoords(self):
        return [1495, 884]


@pytest.fixture
def listArea(stageDB, monkeypatch):
    monkeypatch.setattr(Guide, "NeededAreaBox", classmethod(lambda cls, typeID: _Box()))


@pytest.fixture
def gameState(stageDB, monkeypatch):
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(StageSelectCore, "State", State)
    monkeypatch.setattr(StageSelectLogic, "SaveState", lambda: None)
    return State.GetInstance()


def test_GroupHeadersAboveARowFollowTheListOrder(listArea):
    # Golden Calyx lists its newest world first: the first rows sit under Planarcadia only
    assert Guide.HeadersAbove(StageType.CALYX_GOLD, 1) == 1
    assert Guide.HeadersAbove(StageType.CALYX_GOLD, 4) == 2
    assert Guide.HeadersAbove(StageType.STAGNANT_SHADOW, 5) == 2
    assert Guide.HeadersAbove(StageType.ORNAMENT_EXTRACTION, 10) == 0


def test_ScrollCentresTheRowAndStopsAtTheListEnds(listArea):
    assert Guide.ScrollNotches(StageType.STAGNANT_SHADOW, 1, ROW_PX) == 0
    assert Guide.ScrollNotches(StageType.STAGNANT_SHADOW, 10, ROW_PX) == 28
    # the last rows cannot be centred: the list stops at its end
    assert Guide.ScrollNotches(StageType.STAGNANT_SHADOW, 29, ROW_PX) == 90


@pytest.mark.parametrize("typeID", [StageType.ORNAMENT_EXTRACTION, StageType.CALYX_GOLD, StageType.CALYX_CRIMSON,
                                    StageType.STAGNANT_SHADOW, StageType.CAVERN_OF_CORROSION])
def test_TheFirstRowOfTheListIsSearched(gameScreen, typeID):
    # the middle of the first row's name at 3440x1440, without a Build Target
    gameScreen(np.zeros((1440, 3440, 4), np.uint8))
    assert Guide.NeededAreaBox(typeID).GetTopLeftCoords()[1] < 470 - 25


def test_NotchesAreSentOneByOneWithAPause(monkeypatch):
    done = []
    monkeypatch.setattr(GuideModule, "MouseWheel", lambda wheel, amount: done.append((wheel, amount)))
    monkeypatch.setattr(GuideModule, "Sleep", done.append)
    Guide.ScrollDown(3)
    assert done == [("WheelDown", 1), Guide.NOTCH_DELAY_MS] * 3


def test_ButtonIndexIsTheListPositionForNewestFirstTypes(stageDB):
    newest = stageDB.CountByTypeID(StageType.ORNAMENT_EXTRACTION)
    assert Guide.GetButtonIndex(StageType.ORNAMENT_EXTRACTION, newest) == 1
    assert Guide.GetButtonIndex(StageType.STAGNANT_SHADOW, 7) == 7


def test_APickRoundsThePowerAndSplitsItIntoRuns(gameState, monkeypatch):
    monkeypatch.setattr(StageSelectLogic, "ShowConfirmMsgBox", lambda: True)

    assert StageSelectHooks.ProcessSelection(StageType.CALYX_GOLD, 3, 255)
    assert gameState.GetStageTypeID() == StageType.CALYX_GOLD
    assert gameState.GetStageID() == 3
    assert gameState.GetTrailblazePower() == 250
    assert gameState.GetAttempts() == 25
    assert gameState.GetMaxAttempts() == 24
    assert gameState.GetRuns() == [240, 10]
    assert "Bud of Memories (Outlying Snow Plains)" in gameState.ToString()


def test_ACancelledConfirmStillKeepsThePick(gameState, monkeypatch):
    monkeypatch.setattr(StageSelectLogic, "ShowConfirmMsgBox", lambda: False)

    assert not StageSelectHooks.ProcessSelection(StageType.ECHO_OF_WAR, 2, 90)
    assert gameState.GetRuns() == [90]


def test_TheReportNamesTheSelectedStage(gameState):
    gameState.SetStageTypeID(StageType.STAGNANT_SHADOW)
    gameState.SetStageID(1)
    gameState.SetTrailblazePower(120)

    summary = Report.SelectedCombat()
    assert "Stage Type: Stagnant Shadow" in summary
    assert "Stage: Shape of Deepsheaf" in summary
    assert "Trailblaze Power: 120" in summary
