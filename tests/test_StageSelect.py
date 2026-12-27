"""Stage list scrolling in the Interastral Guide and the stage picker's Trailblaze Power handling."""

import numpy as np
import pytest

from automaton_commons.gui.menus import StageSelectCore
from hsr_automaton.gui import StageSelectLogic
from hsr_automaton.gui.StageSelectLogic import StageSelectHooks
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation import Guide as GuideModule
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.reporting.Report import Report

# width, height, middle of the Enter button, middle of the coupon button
SIZES = [(3440, 1440, 2509, 2331), (2560, 1440, 2069, 1891), (2560, 1600, 2069, 1891), (2560, 1080, 1872, 1738),
         (1920, 1080, 1552, 1418), (1920, 1200, 1552, 1418), (3840, 2160, 3104, 2836)]


@pytest.fixture
def gameState(stageDB, monkeypatch):
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(StageSelectCore, "State", State)
    monkeypatch.setattr(StageSelectLogic, "SaveState", lambda: None)
    State.GetInstance().SetOcrTrailblazePower(300)
    return State.GetInstance()


def test_GroupHeadersAboveARowFollowTheListOrder(stageDB):
    # Golden Calyx lists its newest world first: the first rows sit under Planarcadia only
    assert Guide.HeadersAbove(StageType.CALYX_GOLD, 1) == 1
    assert Guide.HeadersAbove(StageType.CALYX_GOLD, 4) == 2
    assert Guide.HeadersAbove(StageType.STAGNANT_SHADOW, 5) == 2
    assert Guide.HeadersAbove(StageType.ORNAMENT_EXTRACTION, 10) == 0


# the list looks the same at every size, so the notches are too
@pytest.mark.parametrize(("width", "height"), [size[:2] for size in SIZES])
def test_ScrollCentresTheRowAndStopsAtTheListEnds(stageDB, gameScreen, width, height):
    gameScreen(np.zeros((height, width, 4), np.uint8))
    rowPx = Offset.GUIDE_STAGE_BTN_Y.Get()
    assert Guide.ScrollNotches(StageType.STAGNANT_SHADOW, 1, rowPx) == 0
    assert Guide.ScrollNotches(StageType.STAGNANT_SHADOW, 10, rowPx) == pytest.approx(35, abs=1)
    # the last rows cannot be centred: the list stops at its end
    assert Guide.ScrollNotches(StageType.STAGNANT_SHADOW, 29, rowPx) == pytest.approx(110, abs=1)


@pytest.mark.parametrize(("width", "height", "enterX", "farmX"), SIZES)
def test_TheStageButtonsAreFoundAtEverySize(stageDB, gameScreen, monkeypatch, width, height, enterX, farmX):
    gameScreen(np.zeros((height, width, 4), np.uint8))
    searched = []
    monkeypatch.setattr(GuideModule.LibOCR, "LocateLine", lambda x, y, w, h, text: searched.append((x, w)))
    Guide.LocateEnterButton(500)
    x, w = searched[0]
    assert (x + (w / 2)) == pytest.approx(enterX, abs=2)
    assert (x + w) < width
    assert Guide.QUICK_FARM_BTN.Require().GetCoords()[0] == pytest.approx(farmX, abs=2)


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
