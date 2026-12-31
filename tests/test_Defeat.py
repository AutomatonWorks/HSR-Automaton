"""A lost fight: told by the red moon, clicked away, fought again up to three times, then given up without an error."""

from types import SimpleNamespace

import numpy as np
import pytest

from automaton_commons.utils.login.LastCounts import LastCounts
from hsr_automaton.battle import PostBattle as PostBattleModule
from hsr_automaton.battle.Battle import Battle
from hsr_automaton.battle.OrnamentArena import OrnamentArena
from hsr_automaton.battle.OrnamentSetup import OrnamentPanel, OrnamentSetup
from hsr_automaton.battle.PostBattle import PostBattle
from hsr_automaton.stage_select import StageSelect as StageSelectModule
from hsr_automaton.stage_select.EchoAttempts import EchoAttempts
from hsr_automaton.stage_select.StageSelect import StageSelect
from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from hsr_automaton.utils.power.RefillPlan import RefillBudget
from hsr_automaton.utils.reporting.Report import GlobalReport, Report

SIZES = [(3440, 1440), (2560, 1440), (2560, 1080), (1920, 1080)]
RED = 0xDA4738
CRIMSON = StageType.CALYX_CRIMSON
ECHO = StageType.ECHO_OF_WAR


# =======================================
# The screen
# =======================================


@pytest.fixture(params=SIZES, ids=lambda size: f"{size[0]}x{size[1]}")
def paint(request, gameScreen):
    width, height = request.param

    def Draw(*marks, background=0x141414):
        pixels = np.zeros((height, width, 4), np.uint8)
        gameScreen(pixels)
        pixels[:, :, :3] = [background & 0xFF, (background >> 8) & 0xFF, background >> 16]
        for mark in marks:
            x, y = mark.Require().GetCoords()
            pixels[y - 1:y + 2, x - 1:x + 2, :3] = [RED & 0xFF, (RED >> 8) & 0xFF, RED >> 16]

    return Draw


def test_TheRedMoonAndItsDotsAreADefeat(paint):
    marks = PostBattle.Defeat
    paint(marks.DOT_LEFT, marks.DOT_RIGHT, marks.MOON)
    assert PostBattle.IsDefeatScreen()


def test_ARedFlashOrAMissingMarkIsNoDefeat(paint):
    marks = PostBattle.Defeat
    paint(background=RED)
    assert not PostBattle.IsDefeatScreen()
    paint(marks.DOT_LEFT, marks.MOON)
    assert not PostBattle.IsDefeatScreen()


def test_MarksThatShowForAMomentAreNoDefeat(paint, monkeypatch):
    marks = PostBattle.Defeat
    clock = SimpleNamespace(ms=0)

    def Pass(ms):
        clock.ms += ms
        if clock.ms >= 500:
            paint()

    monkeypatch.setattr(PostBattleModule, "TickCount", lambda: clock.ms)
    monkeypatch.setattr(PostBattleModule, "Sleep", Pass)
    paint(marks.DOT_LEFT, marks.DOT_RIGHT, marks.MOON)
    assert not PostBattle.IsDefeatScreen()
    assert clock.ms == 500


def test_TheScreenIsLeftWithAClickOnItsBlankArea(monkeypatch):
    clicks = []
    monkeypatch.setattr(PostBattleModule, "ClickWhile", lambda button, shown, *args, **kwargs: clicks.append((button, shown)))
    PostBattle.LeaveDefeat()
    assert clicks == [(PostBattle.Defeat.BLANK, PostBattle.Defeat.DOT_LEFT)]


# =======================================
# The runs
# =======================================


class _Game:
    """Fights that end as told: True is won. A lost one costs nothing."""

    def __init__(self, results, power, step):
        self.results = iter(results)
        self.power = power
        self.reserved = 0
        self.step = step
        self.echoLeft = 3
        self.count = 0
        self.steps = []

    def Fight(self):
        isWon = next(self.results)
        if isWon:
            self.power -= self.count * self.step
        return isWon

    def Select(self, count):
        self.count = count
        self.steps.append(count)


@pytest.fixture
def farm(stageDB, monkeypatch):
    """farm(results, power, perRun, wanted) plays the runs and returns the game."""
    def Setup(results, power, typeID=CRIMSON):
        game = _Game(results, power, stageDB.GetEnergyStepByType(typeID))
        monkeypatch.setattr(StageSelect, "RequireStageScreen", classmethod(lambda cls, typeID: None))
        monkeypatch.setattr(StageSelect, "DisableQuickRefill", classmethod(lambda cls, hasSlider=True: None))
        monkeypatch.setattr(StageSelect, "SelectAttempts", classmethod(lambda cls, typeID, count: game.Select(count)))
        monkeypatch.setattr(StageSelect, "AffordableAttempts",
                            classmethod(lambda cls, typeID, refill=0: (game.power + refill) // game.step))
        monkeypatch.setattr(EchoAttempts, "_WaitForLeft", classmethod(lambda cls, area, raises: game.echoLeft))
        monkeypatch.setattr(Battle, "Start", classmethod(lambda cls: game.steps.append("start")))
        monkeypatch.setattr(Battle, "WaitForResult", classmethod(lambda cls: game.Fight()))
        monkeypatch.setattr(PostBattle, "Exit", classmethod(lambda cls: game.steps.append("exit")))
        monkeypatch.setattr(PostBattle, "OneMoreTime", classmethod(lambda cls: game.steps.append("again")))
        monkeypatch.setattr(PostBattle, "LeaveDefeat", classmethod(lambda cls: game.steps.append("leave")))
        return game

    def Run(results, power, perRun, wanted=None, typeID=CRIMSON):
        game = Setup(results, power, typeID)
        StageSelect.RunFights(typeID, perRun, wanted)
        return game

    monkeypatch.setattr(State, "_instance", None)
    GlobalReport.Clear()
    Run.Setup = Setup
    yield Run
    GlobalReport.Clear()


def _Combat():
    entry = next(entry for entry in GlobalReport.message if entry["name"] == Report.COMBAT)
    return entry["status"], entry["detail"]


# Its fights end in the open world, so the stage is opened again. Every fight starts with the walk to the boss.
def test_OrnamentExtractionOpensItsStageAgain(farm, monkeypatch):
    game = farm.Setup([True, False, True], 480, StageType.ORNAMENT_EXTRACTION)
    monkeypatch.setattr(OrnamentSetup, "Start", classmethod(lambda cls: game.steps.append("start")))
    monkeypatch.setattr(OrnamentArena, "StartFight", classmethod(lambda cls: game.steps.append("walk")))
    monkeypatch.setattr(OrnamentPanel, "IsStageShown", classmethod(lambda cls: False))
    monkeypatch.setattr(StageSelectModule, "IsInScreen", lambda *args: True)
    monkeypatch.setattr(StageSelectModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(OrnamentArena, "Leave", classmethod(lambda cls: game.steps.append("out")))
    monkeypatch.setattr(StageSelect, "SelectStage", classmethod(lambda cls, typeID, stageID: game.steps.append(("open", stageID))))
    State.GetInstance().SetStageID(15)
    StageSelect.RunFights(StageType.ORNAMENT_EXTRACTION, 6, 7)
    assert game.steps == [6, "start", "walk", "exit", "out", ("open", 15), 1, "start", "walk", "leave", "out", ("open", 15), 1,
                          "start", "walk", "exit"]


def test_OrnamentExtractionWalksToTheBossAfterOneMoreTime(farm, monkeypatch):
    game = farm.Setup([True, True], 480, StageType.ORNAMENT_EXTRACTION)
    monkeypatch.setattr(OrnamentSetup, "Start", classmethod(lambda cls: game.steps.append("start")))
    monkeypatch.setattr(OrnamentArena, "StartFight", classmethod(lambda cls: game.steps.append("walk")))
    StageSelect.RunFights(StageType.ORNAMENT_EXTRACTION, 6, 12)
    assert game.steps == [6, "start", "walk", "again", "walk", "exit"]


# 3 Immersifiers and 100 power: they pay first, and a lost fight spends none
@pytest.mark.parametrize(("results", "perRun", "wanted", "detail"), [
    ([True, True], 2, 4, "2 runs, 4 attempts, 3 Immersifiers, 40 Trailblaze Power"),
    ([False, True], 1, 1, "1 run, 1 attempt, 1 Immersifier"),
])
def test_TheReportTellsImmersifiersFromPower(farm, monkeypatch, results, perRun, wanted, detail):
    affordable = StageSelect.AffordableAttempts
    game = farm.Setup(results, 100, StageType.ORNAMENT_EXTRACTION)
    left = [3]

    def Fight(cls):
        isWon = next(game.results)
        if isWon:
            used = min(left[0], game.count)
            left[0] -= used
            game.power -= (game.count - used) * game.step
        return isWon

    monkeypatch.setattr(Battle, "WaitForResult", classmethod(Fight))
    monkeypatch.setattr(StageSelect, "AffordableAttempts", affordable)
    monkeypatch.setattr(StageSelect, "_immersifiers", 0)
    monkeypatch.setattr(PowerCheck, "ReadPower", lambda: game.power)
    monkeypatch.setattr(PowerCheck, "ReadImmersifiers", lambda: left[0])
    monkeypatch.setattr(OrnamentSetup, "Start", classmethod(lambda cls: None))
    monkeypatch.setattr(OrnamentArena, "StartFight", classmethod(lambda cls: None))
    monkeypatch.setattr(StageSelect, "_ReturnToStage", classmethod(lambda cls, typeID: None))
    StageSelect.RunFights(StageType.ORNAMENT_EXTRACTION, perRun, wanted)
    assert _Combat() == ("done", detail)
    # the manager shows what is left, although nothing reads it after the last fight
    assert LastCounts.Of(0)["immersifiers"]["count"] == left[0]


def test_ALostRunIsFoughtAgainWithItsAttempts(farm):
    game = farm([False, True], 60, 24, 6)
    assert game.steps == [6, "start", "leave", 6, "start", "exit"]
    assert _Combat() == ("done", "1 run, 6 attempts, 60 Trailblaze Power")


def test_TheFourthDefeatGivesUpWithoutAnError(farm):
    game = farm([False] * 4, 60, 24, 6)
    assert game.steps == ([6, "start", "leave"] * 4)
    assert _Combat() == ("failed", "gave up on Calyx (Crimson) after 4 defeats")


def test_AWonRunStartsTheRetriesOver(farm):
    game = farm([False, False, False, True, False, False, False, True], 480, 24, 48)
    assert game.steps.count("leave") == 6
    assert _Combat() == ("done", "2 runs, 48 attempts, 480 Trailblaze Power")


def test_RunsWonBeforeTheDefeatKeepWhatTheySpent(farm):
    farm([True] + ([False] * 4), 480, 24, 48)
    assert _Combat() == ("failed", "1 run, 24 attempts, 240 Trailblaze Power, gave up on Calyx (Crimson) after 4 defeats")


def test_TheManagersTimeLimitAllowsNoRetry(farm, monkeypatch):
    monkeypatch.setattr(StageSelectModule, "IsHeld", lambda: True)
    game = farm([False], 60, 24, 6)
    assert game.steps == [6, "start", "leave"]
    assert _Combat() == ("failed", "gave up on Calyx (Crimson) after 1 defeat")


def test_ARetryWithoutPowerSaysSoAndNotThatItGaveUp(farm, monkeypatch):
    game = farm.Setup([False], 60)

    def Leave(cls):
        game.power = 0

    monkeypatch.setattr(PostBattle, "LeaveDefeat", classmethod(Leave))
    StageSelect.RunFights(CRIMSON, 24, 6)
    assert _Combat()[1] == Report.NOT_ENOUGH_POWER


def test_ALostEchoOfWarUsesNoAttempt(farm, monkeypatch):
    used = []
    monkeypatch.setattr(EchoAttempts, "AddUsed", classmethod(lambda cls, attempts: used.append(attempts)))
    farm([False] * 4, 90, 3, 3, ECHO)
    assert used == []
    assert _Combat() == ("failed", "gave up on Echo of War after 4 defeats")


def test_ALostEchoOfWarStaysInTheReportOfTheSavedStage(farm):
    farm([False] * 4, 90, 3, 3, ECHO)
    farm([True], 90, 24)
    assert _Combat() == ("failed", "1 run, 9 attempts, 90 Trailblaze Power, gave up on Echo of War after 4 defeats")


@pytest.mark.parametrize(("reserveAfter", "powerAfter", "left"), [(500, 20, 40), (460, 60, 0)],
                         ids=["the refill is given back", "the refill became power"])
def test_TheRefillOfALostFightIsPaidOnce(farm, monkeypatch, reserveAfter, powerAfter, left):
    game = farm.Setup([False, True], 20)
    game.reserved = 500
    budget = RefillBudget(40)
    State.GetInstance().SetRefillBudget(budget)
    monkeypatch.setattr(PowerCheck, "ReadPowerBar", lambda: (game.power, game.reserved))
    monkeypatch.setattr(StageSelect, "EnableQuickRefill", classmethod(lambda cls, *args: None))
    monkeypatch.setattr(StageSelect, "ReadCostLine", classmethod(lambda cls, *args: (2, f"{game.power}40")))
    monkeypatch.setattr(StageSelect, "_LeaveQuickRefillOff", classmethod(lambda cls, typeID: None))
    budgets = []

    def Leave(cls):
        game.reserved, game.power = reserveAfter, powerAfter

    prepare = StageSelect.PrepareRun

    def Prepare(cls, *args):
        budgets.append(budget.reserved)
        return prepare(*args)

    monkeypatch.setattr(PostBattle, "LeaveDefeat", classmethod(Leave))
    monkeypatch.setattr(StageSelect, "PrepareRun", classmethod(Prepare))
    StageSelect.RunFights(CRIMSON, 24, 6)
    # what the second fight may still take
    assert budgets == [40, left]
    assert budget.reserved == 0
    assert _Combat() == ("done", "1 run, 6 attempts, 60 Trailblaze Power, 40 of it from the reserve")


def test_TheBuildingTargetAndTheClaimsFollowADefeat(farm, monkeypatch):
    game = farm.Setup([False] * 4, 60)
    steps = []
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: None)
    monkeypatch.setattr(MacroSuitesModule.BuildingTarget, "Deselect", lambda: steps.append("deselect"))
    monkeypatch.setattr(MacroSuitesModule.BuildingTarget, "Restore", lambda: steps.append("restore"))
    monkeypatch.setattr(MacroSuites, "_ClaimPhoneAndTraining", staticmethod(lambda *args: steps.append("claims")))
    monkeypatch.setattr(MacroSuitesModule.BattlePass, "Claim", lambda: steps.append("battle pass"))
    MacroSuites._FightThenClaim(lambda: StageSelect.RunFights(CRIMSON, 24, 6))
    assert game.steps.count("leave") == 4
    assert steps == ["deselect", "restore", "claims", "battle pass"]
    assert not any(entry["status"] == "error" for entry in GlobalReport.message)
