"""The attempts of an opened stage are set to what the power covers, and read back before a run may start."""

import pytest

from automaton_commons.screen.capture import LibScreen
from hsr_automaton.stage_select import StageLoadout as StageLoadoutModule
from hsr_automaton.stage_select.EchoAttempts import EchoAttempts
from hsr_automaton.stage_select.StageSelect import StageSelect
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.utils.reporting.Report import GlobalReport


class _Stage:
    """The game's attempts control: a slider with - and +, the refill switch and the readouts."""

    def __init__(self, typeID, maxAttempts):
        self.typeID = typeID
        self.maxAttempts = maxAttempts
        self.count = 1
        self.sliderError = 0
        self.power = 300
        self.immersifiers = 0
        self.refillOn = True
        self.clicks = []

    def Click(self, target, delay=0):
        if isinstance(target, list):
            points = [StageSelect.SliderPoint(self.typeID, count)[0] for count in range(1, self.maxAttempts + 1)]
            nearest = min(range(len(points)), key=lambda index: abs(points[index] - target[0]))
            self.count = nearest + 1 + self.sliderError
            self.clicks.append("slider")
            return
        change = 1 if (target is StageSelect.Attempts.PLUS) else -1
        self.count = min(max(self.count + change, 1), self.maxAttempts)
        self.clicks.append("+" if (change > 0) else "-")


@pytest.fixture
def openStage(stageDB, monkeypatch):
    monkeypatch.setattr(LibScreen, "_GameWinTitle", lambda: "ahk_pid 1")
    monkeypatch.setattr(LibScreen, "WinGetClientPos", lambda title: (0, 0, 3440, 1440))
    monkeypatch.setattr(StageLoadoutModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(State, "_instance", None)
    GlobalReport.Clear()

    def Open(typeID):
        stage = _Stage(typeID, stageDB.GetMaxAttemptsByType(typeID))
        monkeypatch.setattr(StageLoadoutModule, "Click", stage.Click)
        monkeypatch.setattr(StageSelect, "LocateAttempts", classmethod(lambda cls, typeID: (stage.count, 0)))
        monkeypatch.setattr(StageSelect, "RequireStageScreen", classmethod(lambda cls, typeID: None))
        monkeypatch.setattr(StageSelect, "DisableQuickRefill",
                            classmethod(lambda cls, hasSlider: setattr(stage, "refillOn", False)))
        monkeypatch.setattr(StageSelect, "_immersifiers", 0)
        monkeypatch.setattr(StageLoadoutModule.PowerCheck, "ReadPower", lambda: stage.power)
        monkeypatch.setattr(StageLoadoutModule.PowerCheck, "ReadImmersifiers", lambda: stage.immersifiers)
        return stage

    yield Open
    GlobalReport.Clear()


@pytest.mark.parametrize("typeID", [StageType.ORNAMENT_EXTRACTION, StageType.CALYX_GOLD, StageType.CALYX_CRIMSON,
                                    StageType.STAGNANT_SHADOW, StageType.CAVERN_OF_CORROSION])
def test_EveryCountOfEveryTypeCanBeSet(openStage, typeID):
    for needed in range(1, openStage(typeID).maxAttempts + 1):
        stage = openStage(typeID)
        StageSelect.SelectAttempts(typeID, needed)
        assert stage.count == needed
        assert len(stage.clicks) <= 2


@pytest.mark.parametrize("typeID", [StageType.ORNAMENT_EXTRACTION, StageType.CALYX_GOLD])
@pytest.mark.parametrize("litButton", ["PLUS", "PLUS_RAISED", "MINUS", "MINUS_RAISED"])
def test_EitherLitButtonShowsThatTheStageIsOpen(monkeypatch, typeID, litButton):
    owner = StageSelect.Attempts if litButton.startswith("PLUS") else StageSelect._Layout(typeID)
    lit = getattr(owner, litButton)
    clock = []
    monkeypatch.setattr(StageLoadoutModule.PixelDef, "Wait", lambda self, *args: self is lit)
    monkeypatch.setattr(StageLoadoutModule, "TickCount", lambda: clock.append(0) or (1000 * len(clock)))
    monkeypatch.setattr(StageSelect, "ReadAttempts", classmethod(lambda cls, typeID: 6))
    StageSelect.RequireStageScreen(typeID)
    assert len(clock) == 2


def test_TheKnobPositionsMatchTheCaptures(openStage):
    openStage(StageType.CALYX_GOLD)
    assert StageSelect.SliderPoint(StageType.CALYX_GOLD, 13) == pytest.approx([2787, 1184], abs=2)
    assert StageSelect.SliderPoint(StageType.ORNAMENT_EXTRACTION, 2) == [3016, 1193]


@pytest.mark.parametrize(("sliderError", "fix"), [(1, "-"), (-2, "+")])
def test_AnImpreciseSliderClickIsCorrected(openStage, sliderError, fix):
    stage = openStage(StageType.CALYX_GOLD)
    stage.sliderError = sliderError
    StageSelect.SelectAttempts(StageType.CALYX_GOLD, 20)
    assert stage.count == 20
    assert stage.clicks == ["slider", *([fix] * abs(sliderError))]


def test_ACountThatDoesNotFollowTheClicksRaises(openStage, monkeypatch):
    openStage(StageType.CALYX_GOLD)
    monkeypatch.setattr(StageLoadoutModule, "Click", lambda *args: None)
    with pytest.raises(RuntimeError, match="1 but should be 12"):
        StageSelect.SelectAttempts(StageType.CALYX_GOLD, 12)


@pytest.mark.parametrize(("typeID", "power", "immersifiers", "wanted", "expected"), [
    (StageType.CALYX_GOLD, 270, 0, 24, 24),
    (StageType.CALYX_GOLD, 95, 0, 24, 9),
    (StageType.STAGNANT_SHADOW, 100, 0, 2, 2),
    (StageType.ORNAMENT_EXTRACTION, 85, 1, 6, 3),
    (StageType.ORNAMENT_EXTRACTION, 0, 4, 6, 4),
])
def test_OnlyWhatThePowerCoversIsSet(openStage, typeID, power, immersifiers, wanted, expected):
    stage = openStage(typeID)
    stage.power = power
    stage.immersifiers = immersifiers
    assert StageSelect.PrepareRun(typeID, 24, wanted)
    assert stage.count == expected
    assert not stage.refillOn


def test_WithoutPowerForOneAttemptTheStageCannotRun(openStage):
    stage = openStage(StageType.CAVERN_OF_CORROSION)
    stage.power = 39
    assert not StageSelect.PrepareRun(StageType.CAVERN_OF_CORROSION, 6, 1)
    assert "not enough Trailblaze Power" in GlobalReport.Dump()
    assert not GlobalReport.HasError()
    assert stage.clicks == []


def test_UnreadImmersifiersStopTheRunInsteadOfCountingAsNone(openStage):
    openStage(StageType.ORNAMENT_EXTRACTION).immersifiers = None
    with pytest.raises(RuntimeError, match="Immersifiers could not be read"):
        StageSelect.PrepareRun(StageType.ORNAMENT_EXTRACTION, 6, 1)


def test_AnUnreadPowerStopsTheRun(openStage):
    openStage(StageType.CALYX_GOLD).power = None
    with pytest.raises(RuntimeError, match="could not be read"):
        StageSelect.PrepareRun(StageType.CALYX_GOLD, 24, 1)


# The panel is narrower at 16:9. Measured on a 1920x1080 capture: the count's text, the weekly line, the - pill and the knob at 1.
def test_NarrowPanelAt16To9(monkeypatch):
    monkeypatch.setattr(LibScreen, "_GameWinTitle", lambda: "ahk_pid 1")
    monkeypatch.setattr(LibScreen, "WinGetClientPos", lambda title: (0, 0, 1920, 1080))
    wide = StageSelect.Attempts.Wide

    count = wide.COUNT_AREA.Require()
    assert (count.GetTopLeftCoords()[0] < 1482) and (count.GetBottomRightCoords()[0] > 1608)
    weekly = EchoAttempts.STAGE_AREA.Require()
    assert (weekly.GetTopLeftCoords()[0] < 1287) and (weekly.GetBottomRightCoords()[0] > 1805)
    assert 1217 < wide.MINUS.Require().GetCoords()[0] < 1240
    assert abs(StageSelect.SliderPoint(StageType.ECHO_OF_WAR, 1)[0] - 1345) <= 2
