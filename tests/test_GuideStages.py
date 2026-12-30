"""Finding a stage's row in the guide and entering it."""

from types import SimpleNamespace

import numpy as np
import pytest

from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.ui_navigation import Guide as GuideModule
from hsr_automaton.ui_navigation.Guide import Guide

NAMED_TYPES = [StageType.ORNAMENT_EXTRACTION, StageType.STAGNANT_SHADOW, StageType.CAVERN_OF_CORROSION,
               StageType.ECHO_OF_WAR]


@pytest.fixture
def stageList(stageDB, gameScreen, monkeypatch):
    """The lines OCR reads in the list; the y of a line is its place in it."""
    gameScreen(np.zeros((1440, 3440, 4), np.uint8))
    shown = SimpleNamespace(lines=[], nudges=0, onNudge=lambda: None)

    def Read(*_args):
        lines = [SimpleNamespace(text=text, boundingRect=SimpleNamespace(x=0, y=index, w=1, h=1))
                 for index, text in enumerate(shown.lines)]
        return SimpleNamespace(text=" ".join(shown.lines), lines=lines)

    def Nudge(_cls, _notches):
        shown.nudges += 1
        shown.onNudge()

    # The fake returns the same text at every scale.
    monkeypatch.setattr(GuideModule, "DEFAULT_SCALES", GuideModule.DEFAULT_SCALES[:1])
    monkeypatch.setattr(GuideModule.OCR, "FromRect", Read)
    monkeypatch.setattr(GuideModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(Guide, "ScrollDown", classmethod(Nudge))
    return shown


def _Names(stageDB, typeID):
    return [Guide.ExpectedRowName(typeID, stageID) for stageID in range(1, stageDB.CountByTypeID(typeID) + 1)]


@pytest.mark.parametrize("typeID", NAMED_TYPES)
def test_AStageThatIsNotShownIsNeverTakenForAnother(stageDB, stageList, typeID):
    names = _Names(stageDB, typeID)
    for name in names:
        stageList.lines = [other for other in names if other != name]
        assert Guide.LocateStageListLine(typeID, name) is False, name


@pytest.mark.parametrize("typeID", NAMED_TYPES)
def test_EveryStageIsFoundAmongAllOfItsType(stageDB, stageList, typeID):
    names = _Names(stageDB, typeID)
    stageList.lines = names
    for index, name in enumerate(names):
        assert Guide.LocateStageListLine(typeID, name).y == index
    assert stageList.nudges == 0


def test_AMisreadNameIsStillFound(stageList):
    stageList.lines = ["Shape of Spike", "Shape of lre", "Shape of Duty"]
    assert Guide.LocateStageListLine(StageType.STAGNANT_SHADOW, "Shape of Ire").y == 1


def test_ALookalikeDoesNotKeepTheListFromBeingScrolledOn(stageList):
    stageList.lines = ["Shape of Spike"]
    stageList.onNudge = lambda: stageList.lines.append("Shape of Ire")
    assert Guide.LocateStageListLine(StageType.STAGNANT_SHADOW, "Shape of Ire").y == 1
    assert stageList.nudges == 1


@pytest.fixture
def enter(gameScreen, monkeypatch):
    """Clicks on Enter; the guide closes with the click number `closesAt`."""
    picture = np.zeros((1440, 3440, 4), np.uint8)
    gameScreen(picture)
    x, y = Guide.IPC_ICON.Get().GetCoords()
    picture[y, x, :3] = (0x6E, 0x9F, 0xB3)
    pageX, pageY = Guide.PAGE.Get().GetCoords()
    picture[pageY, pageX, :3] = 0xE1
    shown = SimpleNamespace(clicks=[], closesAt=1, picture=picture, onClick=lambda: None)

    def Click(*target, **_kwargs):
        shown.clicks.append(target)
        if len(shown.clicks) == shown.closesAt:
            picture[y, x] = 0
        shown.onClick()

    monkeypatch.setattr("automaton_commons.LibCommon.Click", Click)
    monkeypatch.setattr(Guide, "LocateStageButtons", classmethod(lambda cls, typeID, stageID: 700))
    monkeypatch.setattr(Guide, "ENTER_RETRY_MS", 100)
    monkeypatch.setattr(Guide, "ENTER_TIMEOUT_MS", 500)
    return shown


@pytest.mark.parametrize("closesAt", [1, 2])
def test_EnterIsClickedUntilTheGuideIsGone(enter, closesAt):
    enter.closesAt = closesAt
    Guide.ClickOnStage(StageType.STAGNANT_SHADOW, 1)
    assert enter.clicks == [([2509, 700],)] * closesAt


@pytest.mark.parametrize("neededClicks", [0, 1, 2])
def test_TheStoryWarningOfAnEchoIsConfirmed(enter, monkeypatch, neededClicks):
    def PaintWarning():
        isShown = len(enter.clicks) <= neededClicks
        for mark, shade in ((Guide.WARNING_FOOTER, 0x26), (Guide.WARNING_CANCEL, 0xE2)):
            x, y = mark.Get().GetCoords()
            enter.picture[y, x, :3] = shade if isShown else 0

    enter.onClick = PaintWarning
    monkeypatch.setattr(Guide, "WARNING_MS", 100)
    monkeypatch.setattr(Guide, "ENTER_TIMEOUT_MS", 3000)
    Guide.ClickOnStage(StageType.ECHO_OF_WAR, 1)
    assert enter.clicks == [([2509, 700],)] + ([([1997, 896],)] * neededClicks)


def test_AnEnterThatNeverWorksSaysThatTheGuideIsStillOpen(enter):
    enter.closesAt = 0
    with pytest.raises(RuntimeError, match="Guide.PAGE.* still present"):
        Guide.ClickOnStage(StageType.STAGNANT_SHADOW, 1)


@pytest.mark.parametrize(("isUnattended", "alerts"), [(True, 0), (False, 1)])
def test_AStageThatIsNotFoundOnlyAlertsWhenSomeoneIsThere(host, monkeypatch, isUnattended, alerts):
    module = GuideModule
    shown = []
    monkeypatch.setattr(module, "BackToScreen", lambda *args: None)
    monkeypatch.setattr(module.GuiBridge, "Alert", lambda *args: shown.append(args))
    monkeypatch.setattr(module.RemoteRuns, "IsUnattended", lambda: isUnattended)
    with pytest.raises(RuntimeError, match="Some stage"):
        module.Guide.AbortStageSelect("ClickOnStage", "stage_select.abort_row", "Some stage")
    assert len(shown) == alerts
