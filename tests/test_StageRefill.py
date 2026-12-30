"""The game's quick refill spends only what the refill window planned, and only after the game shows exactly that."""

import numpy as np
import pytest

from automaton_commons.screen.capture import LibScreen
from hsr_automaton.battle.Battle import Battle
from hsr_automaton.battle.OrnamentSetup import OrnamentPanel
from hsr_automaton.battle.PostBattle import PostBattle
from hsr_automaton.stage_select import StageLoadout as StageLoadoutModule
from hsr_automaton.stage_select import StageRefill as StageRefillModule
from hsr_automaton.stage_select import StageSelect as StageSelectModule
from hsr_automaton.stage_select.StageSelect import StageSelect
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.utils.power import Replenish as ReplenishModule
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from hsr_automaton.utils.power.RefillPlan import RefillBudget
from hsr_automaton.utils.power.Replenish import Replenish
from hsr_automaton.utils.reporting.Report import GlobalReport, Report

RAISE = 58


def _Line(*counts):
    return len(counts), "".join(map(str, counts))


class _Game:
    """The stage screen with its refill switch and cost line, and what a fight takes. Clicks count only where the control
    stands at that moment."""

    def __init__(self, power, reserved, step, maxAttempts):
        self.power = power
        self.reserved = reserved
        self.fuelUsed = 0
        self.step = step
        self.maxAttempts = maxAttempts
        self.count = 1
        self.isOn = False
        self.costLine = None
        self.steps = []

    def Takes(self):
        return RefillBudget.GameTakes(max(0, (self.count * self.step) - self.power), self.reserved)

    def RaisedBy(self):
        return RAISE if (self.isOn and ((self.count * self.step) > self.power)) else 0

    def Shown(self):
        if self.costLine is not None:
            return self.costLine
        if self.RaisedBy() == 0:
            return None
        return _Line(*(count for count in (self.power, *self.Takes()) if (count > 0)))

    def Click(self, target, delay=0):
        x, y = target if isinstance(target, list) else target.Require().GetCoords()
        y += self.RaisedBy()
        if y == 1091:
            self.isOn = not self.isOn
        elif (x == 3308) and (y == 1188):
            self.count = min(self.count + 1, self.maxAttempts)
        elif (x == 2203) and (y == 1184):
            self.count = max(self.count - 1, 1)
        elif y == 1184:
            self.count = 1 + round((x - 2330) * (self.maxAttempts - 1) / (3206 - 2330))

    def Challenge(self):
        reserved, fuel = self.Takes()
        assert self.isOn or ((reserved == 0) and (fuel == 0))
        self.steps.append((self.count, self.power, reserved, fuel))
        self.power += reserved + (fuel * 60) - (self.count * self.step)
        self.reserved -= reserved
        self.fuelUsed += fuel


@pytest.fixture
def play(stageDB, monkeypatch):
    """play(power, reserved, budget, wanted) sets up the game; .Prepare() is one stage screen, .Fight() all the runs."""
    monkeypatch.setattr(LibScreen, "_GameWinTitle", lambda: "ahk_pid 1")
    monkeypatch.setattr(LibScreen, "WinGetClientPos", lambda title: (0, 0, 3440, 1440))
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(StageLoadoutModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(StageRefillModule, "Sleep", lambda ms: None)
    GlobalReport.Clear()

    def Setup(power, reserved, budget, typeID=StageType.CAVERN_OF_CORROSION):
        game = _Game(power, reserved, stageDB.GetEnergyStepByType(typeID), stageDB.GetMaxAttemptsByType(typeID))
        game.budget = budget
        State.GetInstance().SetRefillBudget(budget)
        switch = StageSelect.Toggle.QUICK_REFILL
        raised = StageSelect.Toggle.QUICK_REFILL_RAISED
        monkeypatch.setattr(StageLoadoutModule, "Click", game.Click)
        monkeypatch.setattr(StageLoadoutModule, "ClickWhile", lambda button, *args: game.Click(button))
        monkeypatch.setattr(StageSelect, "RequireStageScreen", classmethod(lambda cls, typeID: None))
        monkeypatch.setattr(StageSelect, "_LitRefillSwitch",
                            classmethod(lambda cls, hasSlider: (raised if game.RaisedBy() else switch) if game.isOn else None))
        monkeypatch.setattr(StageSelect, "LocateAttempts", classmethod(lambda cls, typeID: (game.count, game.RaisedBy())))
        monkeypatch.setattr(StageSelect, "ReadCostLine", classmethod(lambda cls, typeID, attempts, hasSlider: game.Shown()))
        monkeypatch.setattr(PowerCheck, "ReadPower", lambda: game.power)
        monkeypatch.setattr(PowerCheck, "ReadPowerBar", lambda: (game.power, game.reserved))
        monkeypatch.setattr(PowerCheck, "ReadImmersifiers", lambda: 0)
        monkeypatch.setattr(StageSelect, "_immersifiers", 0)

        def Again(cls):
            game.isOn = False
            game.Challenge()

        def Exit(cls):
            game.count = 1

        monkeypatch.setattr(Battle, "Start", classmethod(lambda cls: game.Challenge()))
        monkeypatch.setattr(Battle, "WaitForResult", classmethod(lambda cls: True))
        monkeypatch.setattr(PostBattle, "Exit", classmethod(Exit))
        monkeypatch.setattr(PostBattle, "OneMoreTime", classmethod(Again))
        game.Prepare = lambda wanted: StageSelect.PrepareRun(typeID, 6, wanted)
        game.Fight = lambda perRun, wanted: StageSelect.RunFights(typeID, perRun, wanted)
        return game

    yield Setup
    GlobalReport.Clear()


@pytest.mark.parametrize(("missing", "owned", "takes"), [
    # the four amounts the game showed with 65 power and a reserve of 19
    (0, 19, (0, 0)), (15, 19, (15, 0)), (55, 19, (19, 1)), (175, 19, (19, 3)),
    (60, 0, (0, 1)), (61, 0, (0, 2)),
])
def test_TheGameTakesTheReserveBeforeFuel(missing, owned, takes):
    assert RefillBudget.GameTakes(missing, owned) == takes


@pytest.mark.parametrize(("budget", "wanted", "count", "left"), [
    ((15, 0), 2, 2, (0, 0)),
    ((19, 3), 6, 6, (0, 0)),
    ((19, 4), 6, 6, (0, 1)),
    # too little planned: fewer attempts, never more Fuel
    ((19, 1), 6, 3, (0, 0)),
    ((19, 0), 6, 2, (4, 0)),
    ((10, 0), 6, 1, (10, 0)),
    # less reserve planned than the game would take first
    ((0, 3), 6, 1, (0, 3)),
])
def test_OnlyThePlannedRefillIsSet(play, budget, wanted, count, left):
    game = play(65, 19, RefillBudget(*budget))
    assert game.Prepare(wanted) == count
    assert game.count == count
    assert (game.budget.reserved, game.budget.fuel) == left
    assert game.isOn == (count > 1)


@pytest.mark.parametrize("isOn", [False, True])
def test_APowerBelowOneAttemptIsRefilled(play, isOn):
    game = play(10, 300, RefillBudget(230))
    game.isOn = isOn
    assert game.Prepare(6) == 6
    assert (game.count, game.budget.reserved, game.isOn) == (6, 0, True)


@pytest.mark.parametrize("wanted", [1, 6])
def test_WithoutABudgetTheSwitchGoesOff(play, wanted):
    game = play(65, 19, RefillBudget())
    game.isOn = True
    assert game.Prepare(wanted) == 1
    assert not game.isOn


@pytest.mark.parametrize("power", [0, 39])
def test_TooLittlePowerSpendsNothingAndIsNoError(play, power):
    game = play(power, 19, RefillBudget())
    game.Fight(6, None)
    assert game.steps == []
    assert GlobalReport.message == [
        {"status": "nothing", "name": Report.COMBAT, "detail": "nothing spent, not enough Trailblaze Power"}]
    assert GlobalReport.EndStatus("completed") == "completed"


def test_PowerThatRunsOutKeepsTheRunsInTheReport(play):
    game = play(39, 19, RefillBudget())
    GlobalReport.AddCombatRun(6, 240)
    assert game.Prepare(6) == 0
    assert [(item["status"], item["detail"]) for item in GlobalReport.message] == [("done", "1 run, 6 attempts, 240 Trailblaze Power")]


def test_PowerThatIsEnoughNeedsNoRefill(play):
    game = play(240, 19, RefillBudget(19, 3))
    game.isOn = True
    assert game.Prepare(6) == 6
    assert not game.isOn
    assert (game.budget.reserved, game.budget.fuel) == (19, 3)


@pytest.mark.parametrize("shown", [None, _Line(65, 19, 4), _Line(65, 19), _Line(65, 19, 3, 1), _Line(65, 3, 19), _Line(65, 193)])
def test_AnotherCostThanPlannedStopsTheRun(play, shown):
    game = play(65, 19, RefillBudget(19, 3))
    game.Shown = lambda: shown
    with pytest.raises(RuntimeError, match="refill would cost"):
        game.Prepare(6)
    assert (game.budget.reserved, game.budget.fuel) == (19, 3)
    assert not game.isOn


def test_AnUnreadReserveRefillsNothing(play, monkeypatch):
    game = play(65, 19, RefillBudget(19, 3))
    monkeypatch.setattr(PowerCheck, "ReadPowerBar", lambda: (65, None))
    assert game.Prepare(6) == 1
    assert not game.isOn
    assert "nothing was refilled" in GlobalReport.Dump()


def test_EveryRunTakesItsOwnPartOfTheRefill(play):
    game = play(65, 19, RefillBudget(19, 7))
    game.Fight(6, 12)
    # the power left of the Fuel goes into the next run
    assert game.steps == [(6, 65, 19, 3), (6, 24, 0, 4)]
    assert (game.budget.reserved, game.budget.fuel) == (0, 0)
    combat = next(entry for entry in GlobalReport.message if entry["name"] == Report.COMBAT)
    assert combat["detail"] == "2 runs, 12 attempts, 480 Trailblaze Power, 19 of it from the reserve, 7 Fuel"


def test_OnlyTheRunThatNeedsItTakesTheRefill(play):
    game = play(240, 40, RefillBudget(40, 1))
    game.Fight(6, 8)
    assert game.steps == [(4, 240, 0, 0), (4, 80, 40, 1)]
    assert not game.isOn


def test_TheRunsEndWhenTheBudgetDoes(play):
    game = play(65, 1000, RefillBudget(175))
    game.Fight(6, 18)
    assert game.steps == [(6, 65, 175, 0)]
    assert not game.isOn


@pytest.mark.parametrize("wanted", [6, 12])
def test_TheSwitchIsOffAfterTheLastFight(play, wanted):
    game = play(65, 19, RefillBudget(19, 7))
    game.Fight(6, wanted)
    assert len(game.steps) == (wanted // 6)
    assert not game.isOn


@pytest.mark.parametrize(("isTeamSetup", "keys"), [(True, ["Esc"]), (False, [])])
def test_AFightThatDoesNotStartTurnsTheSwitchOffFromTheStageScreen(play, monkeypatch, isTeamSetup, keys):
    sent = []

    def Fail(cls):
        raise RuntimeError("empty slot")

    game = play(65, 19, RefillBudget(19, 7))
    monkeypatch.setattr(Battle, "Start", classmethod(Fail))
    monkeypatch.setattr(Battle, "IsTeamSetup", classmethod(lambda cls: isTeamSetup))
    monkeypatch.setattr(StageSelectModule, "SendKey", sent.append)
    with pytest.raises(RuntimeError, match="empty slot"):
        game.Fight(6, 6)
    assert (sent, game.isOn) == (keys, False)


def test_AFightThatFailsAwayFromTheStageScreenKeepsItsErrorAndClicksNothing(play, monkeypatch):
    def Fail(cls, *_):
        raise RuntimeError("unknown screen")

    def NotThere(cls, typeID):
        raise RuntimeError("no stage screen")

    game = play(65, 19, RefillBudget(19, 7))
    monkeypatch.setattr(Battle, "WaitForResult", classmethod(Fail))
    monkeypatch.setattr(Battle, "IsTeamSetup", classmethod(lambda cls: False))
    start = Battle.Start

    def Start(cls):
        start()
        monkeypatch.setattr(StageSelect, "RequireStageScreen", classmethod(NotThere))

    monkeypatch.setattr(Battle, "Start", classmethod(Start))
    with pytest.raises(RuntimeError, match="unknown screen"):
        game.Fight(6, 6)
    assert game.isOn


# 6 attempts with 3 Immersifiers and 58 power, as the game showed it
@pytest.mark.parametrize(("shown", "isTaken"), [(_Line(3, 58, 62), True), (_Line(58, 62), False), (_Line(4, 58, 22), False)])
def test_TheCostLineNamesTheImmersifiersFirst(play, monkeypatch, shown, isTaken):
    game = play(58, 1735, RefillBudget(62), StageType.ORNAMENT_EXTRACTION)
    monkeypatch.setattr(StageSelect, "_immersifiers", 3)
    game.Shown = lambda: shown
    if isTaken:
        StageSelect.TakeRefill(StageType.ORNAMENT_EXTRACTION, 6)
    else:
        with pytest.raises(RuntimeError, match="refill would cost"):
            StageSelect.TakeRefill(StageType.ORNAMENT_EXTRACTION, 6)
    assert game.budget.reserved == (0 if isTaken else 62)


# Its stage screen has a Start Challenge, which would pass for the team setup and get an Esc
@pytest.mark.parametrize("isPanelOpen", [True, False])
def test_AfterAnErrorOrnamentExtractionStaysOnItsStage(play, monkeypatch, isPanelOpen):
    keys, closed = [], []
    game = play(65, 19, RefillBudget(19, 7), StageType.ORNAMENT_EXTRACTION)
    game.isOn = True
    monkeypatch.setattr(Battle, "IsTeamSetup", classmethod(lambda cls: True))
    monkeypatch.setattr(StageSelectModule, "SendKey", keys.append)
    monkeypatch.setattr(OrnamentPanel, "IsTeamShown", classmethod(lambda cls: isPanelOpen))
    monkeypatch.setattr(OrnamentPanel, "IsSupportShown", classmethod(lambda cls: False))
    monkeypatch.setattr(OrnamentPanel, "Close", classmethod(lambda cls: closed.append(True)))
    StageSelect._RecoverQuickRefill(StageType.ORNAMENT_EXTRACTION)
    assert (keys, len(closed), game.isOn) == ([], int(isPanelOpen), False)


def test_AnEqualRunStartsFromTheResultOnlyWithoutARefill(play):
    game = play(480, 1000, RefillBudget(240))
    game.Fight(6, 18)
    assert game.steps == [(6, 480, 0, 0), (6, 240, 0, 0), (6, 0, 240, 0)]


@pytest.mark.parametrize(("once", "twice", "expected"), [
    ("Attempts: 5 446", "Attempts: 5 446 446", (2, "446")), ("Attempts: 5 44 6", "Attempts: 5446446", (2, "446")),
    ("Attempts: 5 446", "", (2, "446")), ("", "Attempts: 5 446 446", (2, "446")),
    # another count of attempts, no word, no number, two different reads
    ("Attempts: 6 446", "", None), ("446", "446 446", None), ("Attempts: 5", "Attempts: 5", None), ("", "", None),
    ("Attempts: 5 446", "Attempts: 5 440 440", None), ("", "Attempts: 5 446 440", None),
])
def test_TheCostLineIsReadAsOneNumberBehindTheAttempts(stageDB, monkeypatch, once, twice, expected):
    monkeypatch.setattr(LibScreen, "_GameWinTitle", lambda: "ahk_pid 1")
    monkeypatch.setattr(LibScreen, "WinGetClientPos", lambda title: (0, 0, 3440, 1440))
    screen = np.full((1440, 3440, 4), 40, np.uint8)
    # the count stands 58 px higher than without the line
    screen[1128 - 58 + 10:1128 - 58 + 30, 2700:2800] = 230
    screen[1210:1235, 2690:2720] = (200, 60, 200, 255)
    screen[1210:1235, 2727:2739] = screen[1210:1235, 2743:2755] = 220
    screen[1210:1235, 2780:2810] = (60, 200, 200, 255)
    screen[1210:1235, 2817:2829] = 220
    monkeypatch.setattr(StageRefillModule.ScreenSnapshot, "AreaPixels", lambda x, y, w, h: screen[y:y + h, x:x + w])
    given = []
    monkeypatch.setattr(PowerCheck, "_LineReads", lambda pixels: given.append(pixels) or ([twice if (len(given) == 2) else once] * 8))
    assert StageSelect.ReadCostLine(StageType.CALYX_CRIMSON, 5) == expected

    lit = np.flatnonzero((given[0][:, :, 0] > 200).any(axis=0))
    parts = np.split(lit, np.flatnonzero(np.diff(lit) > 1) + 1)
    assert [len(part) for part in parts] == [100, 12, 12, 12]
    assert given[1].shape[1] > given[0].shape[1]


@pytest.fixture
def dialog(stageDB, monkeypatch):
    """dialog(shown, reserved, opensOnClick) reads the Fuel; shown: the numbers at the places of three and of two items."""
    monkeypatch.setattr(ReplenishModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(PowerCheck, "LocateRefillButton", lambda: [3003, 88])
    monkeypatch.setattr(Replenish, "_JoinedCounts", len)

    def Read(shown, reserved, opensOnClick=1):
        clicks = []
        monkeypatch.setattr(ReplenishModule, "Click", clicks.append)
        monkeypatch.setattr(ReplenishModule, "ClickWhile", lambda button, *args, **kwargs: clicks.append(button.name))
        monkeypatch.setattr(Replenish, "_WaitForTitle", lambda: len(clicks) >= opensOnClick)
        monkeypatch.setattr(PowerCheck, "VoteNumbers", shown.get)
        return Replenish.ReadFuel(reserved), clicks

    return Read


@pytest.mark.parametrize(("shown", "reserved", "fuel"), [
    ({3: (19, 226, 4662)}, 19, 226), ({3: (19, 226, 4662)}, None, 226),
    # the reserve is used up, then the Fuel is
    ({2: (222, 32)}, 0, 222), ({3: (2, 32, 7), 2: (222, 32)}, 0, 222), ({2: (19, 32)}, 19, 0),
    # which two are shown stays unknown, another reserve than the guide's, nothing read
    ({2: (222, 32)}, None, None), ({3: (18, 226, 32)}, 19, None), ({2: (222, 32)}, 19, None), ({}, 19, None), ({}, 0, None),
])
def test_TheFuelIsReadAndTheDialogCancelled(dialog, shown, reserved, fuel):
    assert dialog(shown, reserved) == (fuel, [[3003, 88], "Replenish.CANCEL"])


def test_ALostClickOnThePlusIsRepeated(dialog):
    assert dialog({2: (221, 32)}, 0, opensOnClick=2) == (221, [[3003, 88], [3003, 88], "Replenish.CANCEL"])


def test_ADialogThatDoesNotOpenIsNotCancelled(dialog):
    assert dialog({3: (19, 226, 4662)}, 19, opensOnClick=99) == (None, [[3003, 88]] * 3)
