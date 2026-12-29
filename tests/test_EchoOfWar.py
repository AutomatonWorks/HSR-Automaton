"""Echo of War: the week's attempts are counted, corrected by the game's number, and the third one locks it."""

from types import SimpleNamespace

import numpy as np
import pytest

from automaton_commons.utils.locks import LockCore as LockCoreModule
from hsr_automaton.battle.Battle import Battle
from hsr_automaton.battle.PostBattle import PostBattle
from hsr_automaton.stage_select import EchoAttempts as EchoAttemptsModule
from hsr_automaton.stage_select import StageRefill as StageRefillModule
from hsr_automaton.stage_select import StageSelect as StageSelectModule
from hsr_automaton.stage_select.EchoAttempts import EchoAttempts
from hsr_automaton.stage_select.StageSelect import StageSelect
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation import Guide as GuideModule
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.power.RefillPlan import RefillBudget
from hsr_automaton.utils.reporting.Report import GlobalReport

ECHO = StageType.ECHO_OF_WAR


class _Game:
    """The game's side: what is left of the week, the attempts that are set and the power."""

    def __init__(self):
        self.left = 3
        self.power = 300
        self.attempts = 1
        self.steps = []

    def Select(self, count):
        self.attempts = count
        self.steps.append(("set", count))

    def Win(self):
        self.left -= self.attempts
        self.power -= 30 * self.attempts
        return True


@pytest.fixture
def game(stageDB, monkeypatch):
    shown = _Game()
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(EchoAttempts, "_WaitForLeft", classmethod(lambda cls, area, raises: shown.left))
    monkeypatch.setattr(StageSelect, "_OpenStageList", classmethod(lambda cls, typeID: shown.steps.append("list")))
    monkeypatch.setattr(StageSelectModule.Guide, "ClickOnStage", lambda *ids: shown.steps.append("enter"))
    monkeypatch.setattr(StageSelect, "RequireStageScreen", classmethod(lambda cls, typeID: None))
    monkeypatch.setattr(StageSelect, "DisableQuickRefill",
                        classmethod(lambda cls, hasSlider=True: shown.steps.append("refill off, no slider") if (not hasSlider) else None))
    monkeypatch.setattr(StageSelect, "SelectAttempts", classmethod(lambda cls, typeID, count: shown.Select(count)))
    monkeypatch.setattr(StageSelect, "AffordableAttempts",
                        classmethod(lambda cls, typeID, refill=0: (shown.power + refill) // 30))
    monkeypatch.setattr(Battle, "Start", classmethod(lambda cls: shown.steps.append("start")))
    monkeypatch.setattr(Battle, "WaitForResult", classmethod(lambda cls: shown.Win()))
    monkeypatch.setattr(PostBattle, "Exit", classmethod(lambda cls: shown.steps.append("exit")))
    monkeypatch.setattr(PostBattle, "OneMoreTime", classmethod(lambda cls: shown.steps.append("again")))
    GlobalReport.Clear()
    yield shown
    GlobalReport.Clear()


def _Pick(attempts, perRun=3):
    gameState = State.GetInstance()
    gameState.SetStageTypeID(ECHO)
    gameState.SetStageID(10)
    gameState.SetAttempts(attempts)
    gameState.SetRuns([30 * min(attempts, perRun)])
    gameState.SetMaxAttempts(perRun)
    StageSelect.Orchestrator()


def test_OnlyTheThirdAttemptLocksTheWeek(host):
    for used, isLocked in ((1, False), (2, False), (3, True)):
        EchoAttempts.AddUsed(1)
        assert Lock.count(Lock.ECHO_OF_WAR) == used
        assert Lock.IsLocked(Lock.ECHO_OF_WAR) is isLocked


def test_TheWeeklyResetStartsAtZeroAgain(host, monkeypatch):
    EchoAttempts.AddUsed(3)
    nextWeek = LockCoreModule.DateAdd(LockCoreModule.ANow(), 8, "Days")
    monkeypatch.setattr(LockCoreModule, "ANow", lambda: nextWeek)
    assert Lock.IsUnlocked(Lock.ECHO_OF_WAR)
    assert EchoAttempts.Left() == 3


@pytest.mark.parametrize("left", [3, 2])
def test_ThePickIsLoweredToWhatIsLeftInTheGame(game, left):
    game.left = left
    _Pick(3)
    assert game.steps == ["list", "enter", ("set", left), "start", "exit"]
    assert Lock.IsLocked(Lock.ECHO_OF_WAR)


def test_TheLastAttemptHasNoSliderToSet(game):
    game.left = 1
    _Pick(3)
    assert game.steps == ["list", "enter", "refill off, no slider", "start", "exit"]
    assert Lock.IsLocked(Lock.ECHO_OF_WAR)


def test_TheLastAttemptStillNeedsPower(game):
    game.left = 1
    game.power = 29
    _Pick(1)
    assert "start" not in game.steps
    assert "not enough Trailblaze Power" in GlobalReport.Dump()
    assert not GlobalReport.HasError()
    assert Lock.IsUnlocked(Lock.ECHO_OF_WAR)


def test_TheLastAttemptCanBeRefilled(game, monkeypatch):
    game.left = 1
    game.power = 14
    for name in ("EnableQuickRefill", "TakeRefill"):
        monkeypatch.setattr(StageSelect, name, classmethod(lambda cls, *args, step=name: game.steps.append((step, *args))))
    monkeypatch.setattr(StageRefillModule.PowerCheck, "ReadPowerBar", lambda: (14, 0))
    State.GetInstance().SetRefillBudget(RefillBudget(0, 1))
    disabled = []
    monkeypatch.setattr(StageSelect, "DisableQuickRefill", classmethod(lambda cls, hasSlider=True: disabled.append(hasSlider)))
    monkeypatch.setattr(StageSelectModule, "BackToScreen", lambda *args: game.steps.append("game"))
    _Pick(1)
    # with nothing left the stage has no switch, so another stage is opened for it
    assert game.steps == ["list", "enter", ("EnableQuickRefill", ECHO, False), ("TakeRefill", ECHO, 1, False), "start", "exit",
                          "game", "list", "enter"]
    assert disabled == [True]


@pytest.mark.parametrize(("left", "hasSlider"), [(3, True), (2, False)])
def test_TheRefillGoesOffOnTheEchoStageWhileAttemptsAreLeft(game, monkeypatch, left, hasSlider):
    game.left = left
    game.power = 14
    disabled = []
    for name in ("EnableQuickRefill", "TakeRefill"):
        monkeypatch.setattr(StageSelect, name, classmethod(lambda cls, *args: None))
    monkeypatch.setattr(StageSelect, "DisableQuickRefill", classmethod(lambda cls, hasSlider=True: disabled.append(hasSlider)))
    monkeypatch.setattr(StageRefillModule.PowerCheck, "ReadPowerBar", lambda: (14, 0))
    State.GetInstance().SetRefillBudget(RefillBudget(0, 1))
    _Pick(1)
    assert game.steps == ["list", "enter", ("set", 1), "start", "exit"]
    assert disabled == [hasSlider]


def test_WithNothingLeftTheStageIsNotEntered(game):
    game.left = 0
    _Pick(3)
    assert game.steps == ["list"]
    assert "No Echo of War attempts are left" in GlobalReport.Dump()
    assert Lock.IsLocked(Lock.ECHO_OF_WAR)


def test_EveryRunChecksTheGameAgain(game):
    _Pick(3, perRun=1)
    assert game.steps == ["list", "enter", *[("set", 1), "start", "exit"] * 2, "refill off, no slider", "start", "exit"]
    assert Lock.count(Lock.ECHO_OF_WAR) == 3


def test_APartOfTheWeekLeavesItOpen(game):
    _Pick(1)
    assert Lock.count(Lock.ECHO_OF_WAR) == 1
    assert Lock.IsUnlocked(Lock.ECHO_OF_WAR)


def test_TheGameCorrectsOurCountBothWays(game):
    Lock.SetCount(Lock.ECHO_OF_WAR, 3)
    game.left = 2
    assert EchoAttempts.CheckList() == 2
    assert Lock.count(Lock.ECHO_OF_WAR) == 1
    assert Lock.IsUnlocked(Lock.ECHO_OF_WAR)
    game.left = 0
    EchoAttempts.CheckStage()
    assert Lock.IsLocked(Lock.ECHO_OF_WAR)


def test_AnUnreadNumberKeepsOurCount(game):
    Lock.SetCount(Lock.ECHO_OF_WAR, 1)
    game.left = None
    assert EchoAttempts.CheckStage() == 2
    assert Lock.count(Lock.ECHO_OF_WAR) == 1


@pytest.mark.parametrize(("text", "left"), [
    ("This week's reward claims: 3/3", 3), ("Remaining Echo of War attempts this week: 1/3", 1), ("0 / 3", 0),
    ("4/3", None), ("2/30", None), ("13/3", None), ("Echo of War attempt limit", None),
])
def test_OnlyANumberOfThreeCounts(gameScreen, monkeypatch, text, left):
    gameScreen(np.zeros((1440, 3440, 4), np.uint8))
    monkeypatch.setattr(EchoAttemptsModule.LibOCR, "Scan", lambda *args: SimpleNamespace(text=text))
    assert EchoAttempts._ReadLeft(EchoAttempts.STAGE_AREA, 0) == left


@pytest.mark.parametrize(("text", "isRed", "left"), [
    ("This week's reward claims:", True, 0), ("This weekjs reward claims:", True, 0),
    ("This week's reward claims:", False, None), ("Path of Destruction", True, None),
])
def test_TheRedZeroOfTheListIsToldByItsColour(gameScreen, monkeypatch, text, isRed, left):
    picture = np.zeros((1440, 3440, 4), np.uint8)
    if isRed:
        picture[480:520, 1640:1645, :3] = (0x4D, 0x4D, 0xEB)
    gameScreen(picture)
    monkeypatch.setattr(EchoAttemptsModule.LibOCR, "Scan", lambda *args: SimpleNamespace(text=text))
    assert EchoAttempts._ReadLeft(EchoAttempts.LIST_AREA, 0) == left


def test_ThePickerOffersWhatIsLeft(stageDB):
    Lock.SetCount(Lock.ECHO_OF_WAR, 1)
    sent = stageDB.EnergyTypeJson(ECHO)
    assert (sent["minAmount"], sent["maxAmount"], sent["defaultAmount"]) == (30, 60, 60)
    assert (sent["note"], sent["unavailable"]) == ("2 of 3 attempts left this week", "")
    assert stageDB.RoundEnergy(90, ECHO) == 60
    Lock.SetCount(Lock.ECHO_OF_WAR, 3)
    assert stageDB.EnergyTypeJson(ECHO)["unavailable"] == "Weekly Limit Reached"


def test_ThePresetRunNeverFarmsIt(game, monkeypatch):
    shown = []
    monkeypatch.setattr(StageSelectModule.GlobalReport, "AlertOrError", shown.append)
    State.GetInstance().SetStageTypeID(ECHO)
    State.GetInstance().SetStageID(10)
    StageSelect.OrchestratorUntilExhausted()
    assert game.steps == []
    assert "can't be an Echo of War" in shown[0]
    assert not StageTypeDatabase.GetInstance().PresetAllowed(ECHO)


def test_TheListIsScrolledOnTheBossPictureNotOnTheRewards(stageDB, gameScreen, monkeypatch):
    gameScreen(np.zeros((1440, 3440, 4), np.uint8))
    spots = []
    line = SimpleNamespace(x=0, y=600, w=1, h=1)
    monkeypatch.setattr(GuideModule, "MouseMove", lambda x, y, speed: spots.append(x))
    monkeypatch.setattr(GuideModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(GuideModule, "MouseWheel", lambda *args: None)
    monkeypatch.setattr(Guide, "LocateStageListLine", classmethod(lambda cls, *args: line))
    monkeypatch.setattr(Guide, "LocateEnterButton", classmethod(lambda cls, y: line))
    Guide.LocateStageButtons(ECHO, 1)
    # the pictures end and the rewards start at 1590 and 1631
    assert spots[0] < 1590
