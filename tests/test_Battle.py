"""The game's auto fights: the macro only keeps auto and x2 on, waits for the result and starts the next run."""

from types import SimpleNamespace

import numpy as np
import pytest

from automaton_commons.utils.macros.DryRun import DryRun, DryRunEnd
from hsr_automaton.battle import Battle as BattleModule
from hsr_automaton.battle import BattleScreen as BattleScreenModule
from hsr_automaton.battle import LibBattle as LibBattleModule
from hsr_automaton.battle import PostBattle as PostBattleModule
from hsr_automaton.battle.Battle import Battle
from hsr_automaton.battle.BattleScreen import BattleScreen
from hsr_automaton.battle.LibBattle import BattleSetting, BattleSettings, LibBattle
from hsr_automaton.battle.PostBattle import PostBattle
from hsr_automaton.battle.TeamSlots import TeamSlots
from hsr_automaton.stage_select import StageSelect as StageSelectModule
from hsr_automaton.stage_select.StageSelect import StageSelect
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.utils.reporting.Report import GlobalReport, Report


class _Clock:
    def __init__(self):
        self.ms = 1000

    def Ticks(self):
        return self.ms

    def Sleep(self, ms):
        self.ms += ms


@pytest.fixture
def clock(host, monkeypatch):
    fake = _Clock()
    for module in (LibBattleModule, BattleModule, BattleScreenModule):
        monkeypatch.setattr(module, "TickCount", fake.Ticks)
    for module in (BattleModule, BattleScreenModule):
        monkeypatch.setattr(module, "Sleep", fake.Sleep)
    monkeypatch.setattr(BattleModule, "KeepGameInFront", lambda: None)
    monkeypatch.setattr(BattleModule.StatusOverlay, "Step", lambda *args: None)
    monkeypatch.setattr(DryRun, "active", False)
    return fake


# =======================================
# The bar
# =======================================


def _Paint(pixels, pixelDef, color, reach=0):
    x, y = pixelDef.Require().GetCoords()
    pixels[y - reach:y + reach + 1, x - reach:x + reach + 1, :3] = [color & 0xFF, (color >> 8) & 0xFF, color >> 16]


@pytest.fixture(params=[(1920, 1080), (3440, 1440)], ids=["FHD", "QHD"])
def bar(request, gameScreen):
    """Draws the bar on a purple fight: what is on, whether the speed is struck through, how far it faded in."""
    width, height = request.param

    def Draw(auto=True, speed="on", pause=0xFFFFFF, background=0x522341):
        pixels = np.zeros((height, width, 4), np.uint8)
        gameScreen(pixels)
        pixels[:, :, :3] = [background & 0xFF, (background >> 8) & 0xFF, background >> 16]
        _Paint(pixels, LibBattle.PAUSE_LEFT, pause)
        _Paint(pixels, LibBattle.PAUSE_RIGHT, pause)
        if auto:
            _Paint(pixels, LibBattle.AUTO_ON, 0xF1D496, 1)
        if speed == "on":
            _Paint(pixels, LibBattle.SPEED_ON, 0xF1D599, 1)
        _Paint(pixels, LibBattle.SPEED_EDGE, 0x5A5A5A if (speed == "locked") else 0xA5899C)
        if speed == "locked":
            _Paint(pixels, LibBattle.SPEED_STROKE, 0x8A8A8A)

    return Draw


@pytest.mark.parametrize(("speed", "isOff"), [("on", False), ("off", True), ("locked", False)])
def test_AStruckThroughSpeedIconIsNotOff(bar, speed, isOff):
    bar(speed=speed)
    assert LibBattle.IsBarShown()
    assert LibBattle.IsSpeedOff() == isOff


@pytest.mark.parametrize("auto", [True, False])
def test_TheMarkTellsWhetherAutoIsOn(bar, auto):
    bar(auto=auto)
    assert LibBattle.IsAutoOff() == (not auto)


def test_ABarThatFadesOrAWhiteFlashIsNoBar(bar):
    bar(pause=0xB0B0B0)
    assert not LibBattle.IsBarShown()
    bar(background=0xFFFFFF)
    assert not LibBattle.IsBarShown()


# =======================================
# Keeping a setting on
# =======================================


@pytest.fixture
def presses(clock, monkeypatch):
    pressed = []
    monkeypatch.setattr(LibBattleModule, "SendKey", pressed.append)
    return pressed


def test_AShortOffIsIgnored(clock, presses):
    readings = iter([True, True, False, True, True, False])
    setting = BattleSetting("x2 speed", lambda: next(readings), lambda: "b")
    for _ in range(6):
        assert setting.KeepOn()
        clock.ms += 200
    assert presses == []


def test_AHiddenBarStartsTheTimeAgain(clock, presses):
    setting = BattleSetting("x2 speed", lambda: True, lambda: "b")
    setting.KeepOn()
    clock.ms += 400
    setting.Unseen()
    setting.KeepOn()
    clock.ms += 400
    setting.KeepOn()
    assert presses == []


def test_ASettingThatIsOffIsSwitchedOnOnce(clock, presses):
    setting = BattleSetting("Auto", lambda: presses == [], lambda: "v")
    for _ in range(20):
        assert setting.KeepOn()
        clock.ms += 200
    assert presses == ["v"]


def _Settings(monkeypatch, autoOff, speedOff):
    monkeypatch.setattr(LibBattle, "IsBarShown", classmethod(lambda cls: True))
    monkeypatch.setattr(LibBattle, "IsAutoOff", classmethod(lambda cls: autoOff))
    monkeypatch.setattr(LibBattle, "IsSpeedOff", classmethod(lambda cls: speedOff))
    return BattleSettings()


def test_AutoThatStaysOffEndsTheRun(clock, presses, monkeypatch):
    settings = _Settings(monkeypatch, True, False)
    with pytest.raises(RuntimeError, match="Auto-battle could not be turned on"):
        for _ in range(100):
            settings.KeepOn()
            clock.ms += 200
    assert presses == ["v"] * BattleSetting.MAX_PRESSES


def test_SpeedThatStaysOffDoesNot(clock, presses, monkeypatch):
    settings = _Settings(monkeypatch, False, True)
    for _ in range(100):
        assert settings.KeepOn()
        clock.ms += 200
    assert presses == ["b"] * BattleSetting.MAX_PRESSES


# =======================================
# One fight
# =======================================


@pytest.fixture
def fight(clock, monkeypatch):
    """A fight with its bar and its result at the times the test says."""
    def Set(isBarAt, resultAt):
        monkeypatch.setattr(BattleSettings, "KeepOn", lambda self: isBarAt(clock.ms))
        monkeypatch.setattr(PostBattle, "IsResultScreen", classmethod(lambda cls: clock.ms >= resultAt))
        monkeypatch.setattr(PostBattle, "IsDefeatScreen", classmethod(lambda cls: False))
        monkeypatch.setattr(BattleScreenModule, "KeepPicture", lambda name: "picture.png")

    return Set


def test_AHiddenBarDoesNotEndTheFight(fight, clock):
    fight(lambda ms: (ms % 60000) < 1000, 290000)
    assert Battle.WaitForResult()
    assert clock.ms == pytest.approx(290000, abs=500)


def test_ADefeatEndsTheFightAsLost(fight, clock, monkeypatch):
    fight(lambda ms: ms < 20000, 10**9)
    monkeypatch.setattr(PostBattle, "IsDefeatScreen", classmethod(lambda cls: clock.ms >= 21000))
    pictures = []
    monkeypatch.setattr(BattleModule, "KeepPicture", lambda name: pictures.append(name) or name)
    assert not Battle.WaitForResult()
    assert pictures == ["combat_lost.png"]
    assert clock.ms == pytest.approx(21000, abs=500)


def test_AFightWithoutAnEndIsLeftAfterHalfAnHour(fight, clock, monkeypatch):
    steps = []
    fight(lambda ms: True, 10**9)
    monkeypatch.setattr(BattleScreenModule, "KeepPicture", lambda name: steps.append("picture") or "picture.png")
    monkeypatch.setattr(BattleModule.PauseMenu, "Retreat", classmethod(lambda cls: steps.append("retreat")))
    with pytest.raises(RuntimeError, match="within 30 minutes, see picture.png"):
        Battle.WaitForResult()
    assert clock.ms == pytest.approx(30 * 60000, abs=2000)
    assert steps == ["picture", "retreat"]


def test_AnUnknownScreenEndsTheRunWithAPicture(fight, clock):
    fight(lambda ms: ms < 20000, 10**9)
    with pytest.raises(RuntimeError, match="unknown screen, see picture.png"):
        Battle.WaitForResult()
    assert clock.ms == pytest.approx(20000 + Battle.LOST_MS, abs=1000)


def test_WaitingForTheUserIsNotAnUnknownScreen(fight, clock, monkeypatch):
    fight(lambda ms: False, 5000000)
    waits = iter([4000000, 990000])
    monkeypatch.setattr(BattleModule, "KeepGameInFront", lambda: clock.Sleep(next(waits, 0)))
    Battle.WaitForResult()


@pytest.fixture
def start(clock, monkeypatch):
    clicks = []
    monkeypatch.setattr(BattleModule, "Click", clicks.append)
    monkeypatch.setattr(BattleScreen, "MouseAway", classmethod(lambda cls: clicks.append("away")))
    monkeypatch.setattr(BattleScreen, "Press", classmethod(lambda cls, button: clicks.append(button)))
    monkeypatch.setattr(BattleScreenModule, "KeepPicture", lambda name: "picture.png")

    def Set(isTeamSetup):
        monkeypatch.setattr(Battle, "_WaitForTeamSetup", classmethod(lambda cls: isTeamSetup))
        monkeypatch.setattr(TeamSlots, "WaitForCount", classmethod(lambda cls: 0))
        return clicks

    return Set


def test_AFightStartsThroughTheTeamSetup(start):
    clicks = start(True)
    Battle.Start()
    assert clicks == [Battle.CHALLENGE_BTN, "away", Battle.START_CHALLENGE_BTN]


def test_AScreenOtherThanTheTeamSetupIsNotClicked(start):
    clicks = start(False)
    with pytest.raises(RuntimeError, match="unknown screen"):
        Battle.Start()
    assert clicks == [Battle.CHALLENGE_BTN, "away"]


def test_ADryRunStopsBeforeThePowerIsSpent(start, monkeypatch):
    clicks = start(True)
    monkeypatch.setattr(DryRun, "active", True)
    monkeypatch.setattr(DryRun, "Skip", classmethod(lambda cls, *args: True))
    with pytest.raises(DryRunEnd):
        Battle.Start()
    assert clicks == [Battle.CHALLENGE_BTN, "away"]


# =======================================
# The buttons turn white under the mouse
# =======================================


class _Button:
    """Grey, white under the mouse, gone after neededClicks clicks."""
    name = "button"

    def __init__(self, neededClicks):
        self.neededClicks = neededClicks
        self.clicks = 0
        self.isUnderMouse = True

    def Wait(self, *args):
        return (not self.isUnderMouse) and (self.clicks < self.neededClicks)

    def Click(self, _):
        self.clicks += 1
        self.isUnderMouse = True

    def MoveAway(self, *args):
        self.isUnderMouse = False


@pytest.fixture
def press(clock, monkeypatch):
    def Run(neededClicks):
        button = _Button(neededClicks)

        def WaitGone(pixels, timeout, variation):
            isShown = bool(pixels.Wait())
            clock.Sleep(timeout if isShown else 0)
            return not isShown

        monkeypatch.setattr(BattleScreenModule, "GetGameCenter", lambda: [100, 100])
        monkeypatch.setattr(BattleScreenModule, "MouseMove", button.MoveAway)
        monkeypatch.setattr(BattleScreenModule, "Click", button.Click)
        monkeypatch.setattr(BattleScreenModule, "WaitGone", WaitGone)
        monkeypatch.setattr(BattleScreenModule, "KeepPicture", lambda name: "picture.png")
        BattleScreen.Press(button)
        return button.clicks

    return Run


@pytest.mark.parametrize("neededClicks", [1, 3])
def test_AButtonIsPressedUntilItIsReallyGone(press, neededClicks):
    assert press(neededClicks) == neededClicks


@pytest.mark.parametrize("neededClicks", [0, 100])
def test_AButtonThatNeverShowsOrNeverLeavesStopsTheRun(press, neededClicks):
    with pytest.raises(RuntimeError, match="unknown screen"):
        press(neededClicks)


@pytest.mark.parametrize("hovered", ["EXIT_BTN", "ONE_MORE_TIME_BTN"])
def test_TheResultShowsWithTheMouseOnAButton(monkeypatch, hovered):
    for name in ("EXIT_BTN", "ONE_MORE_TIME_BTN"):
        monkeypatch.setattr(getattr(PostBattle, name), "Wait", lambda *args, name=name: name != hovered)
    monkeypatch.setattr(PostBattle, "_IsTitleShown", classmethod(lambda cls: True))
    assert PostBattle.IsResultScreen()


@pytest.mark.parametrize("lines, isResult", [
    (["Challenge Completed", "Clear Time 02m 20s"], True),
    (["Q", "Challenge Completed"], True),
    (["Clear Time 02m 20s"], False),
    ([], False),
])
def test_TheTitleIsFoundInAnyLine(host, monkeypatch, lines, isResult):
    result = SimpleNamespace(lines=[SimpleNamespace(text=line) for line in lines])
    monkeypatch.setattr(PostBattleModule.LibOCR, "FromArea", lambda *args, **kwargs: result)
    monkeypatch.setattr(PostBattle.EXIT_BTN, "Wait", lambda *args: True)
    assert PostBattle.IsResultScreen() is isResult


# =======================================
# The runs of a stage
# =======================================


class _Stage:
    """A stage that spends the power it is fought with."""

    def __init__(self, power):
        self.power = power
        self.steps = []

    def Select(self, count):
        self.steps.append(("set", count))
        self.count = count

    def Win(self):
        self.power -= self.count * 10
        return True


@pytest.fixture
def farm(stageDB, monkeypatch):
    GlobalReport.Clear()

    def Run(power, perRun, wanted=None, isHeld=False):
        stage = _Stage(power)
        monkeypatch.setattr(State, "_instance", None)
        monkeypatch.setattr(StageSelect, "RequireStageScreen", classmethod(lambda cls, typeID: None))
        monkeypatch.setattr(StageSelect, "DisableQuickRefill", classmethod(lambda cls, hasSlider: None))
        monkeypatch.setattr(StageSelect, "SelectAttempts", classmethod(lambda cls, typeID, count: stage.Select(count)))
        monkeypatch.setattr(StageSelect, "AffordableAttempts", classmethod(lambda cls, typeID, refill=0: (stage.power + refill) // 10))
        monkeypatch.setattr(StageSelectModule, "IsHeld", lambda: isHeld)
        monkeypatch.setattr(Battle, "Start", classmethod(lambda cls: stage.steps.append("start")))
        monkeypatch.setattr(Battle, "WaitForResult", classmethod(lambda cls: stage.Win()))
        monkeypatch.setattr(PostBattle, "Exit", classmethod(lambda cls: stage.steps.append("exit")))
        monkeypatch.setattr(PostBattle, "OneMoreTime", classmethod(lambda cls: stage.steps.append("again")))
        StageSelect.RunFights(StageType.CALYX_GOLD, perRun, wanted)
        return stage.steps

    yield Run
    GlobalReport.Clear()


def _Combat():
    return next(entry for entry in GlobalReport.message if entry["name"] == Report.COMBAT)


def test_ASingleRunLeavesTheResult(farm):
    assert farm(180, 18, 18) == [("set", 18), "start", "exit"]
    assert (_Combat()["status"], _Combat()["detail"]) == ("done", "1 run, 18 attempts, 180 Trailblaze Power")


def test_ASmallerLastRunGoesThroughTheStageScreen(farm):
    assert farm(250, 24, 25) == [("set", 24), "start", "exit", ("set", 1), "start", "exit"]
    assert _Combat()["detail"] == "2 runs, 25 attempts, 250 Trailblaze Power"


def test_AnEqualRunIsStartedFromTheResult(farm):
    assert farm(300, 24, 30) == [("set", 15), "start", "again", "exit"]
    assert _Combat()["detail"] == "2 runs, 30 attempts, 300 Trailblaze Power"
    assert farm(500, 24, 50) == [("set", 24), "start", "again", "exit", ("set", 2), "start", "exit"]


def test_TheSavedStageIsFoughtUntilThePowerIsGone(farm):
    assert farm(300, 24) == [("set", 15), "start", "again", "exit"]
    assert farm(310, 24) == [("set", 24), "start", "exit", ("set", 7), "start", "exit"]
    assert farm(245, 24) == [("set", 24), "start", "exit"]


def test_LessPowerThanPlannedEndsTheRuns(farm):
    assert farm(240, 24, 48) == [("set", 24), "start", "exit"]
    # split by what the power covers, not by what was picked: 15 and 5 would be two runs
    assert farm(200, 24, 30) == [("set", 20), "start", "exit"]


def test_TheManagersTimeLimitStopsAfterTheFight(farm):
    assert farm(300, 24, isHeld=True) == [("set", 15), "start", "exit"]


def test_AStageThatCannotRunStartsNoFight(farm):
    assert farm(5, 24) == []
    assert _Combat()["detail"] == Report.NOT_ENOUGH_POWER
