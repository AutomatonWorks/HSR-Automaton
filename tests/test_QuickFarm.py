"""Quick Farm uses the coupons above the reserve, never the Reserved Trailblaze Power, and locks the week at the reserve."""

from types import SimpleNamespace

import numpy as np
import pytest

from automaton_commons.remote import RemoteSchema
from automaton_commons.remote.RemoteRuns import RemoteRuns
from automaton_commons.screen.capture import LibScreen
from automaton_commons.utils.login.AccountSettings import AccountSettings
from automaton_commons.utils.login.LastCounts import LastCounts
from automaton_commons.utils.macros.DryRun import DryRun
from hsr_automaton.battle.modes import QuickFarm as QuickFarmModule
from hsr_automaton.battle.modes.QuickFarm import QuickFarm
from hsr_automaton.gui import StageSelectLogic
from hsr_automaton.gui.ConfigPayload import LOCK_LIMITS
from hsr_automaton.gui.StageSelectLogic import StageSelectHooks
from hsr_automaton.stage_select import StageLoadout as StageLoadoutModule
from hsr_automaton.stage_select import StageSelect as StageSelectModule
from hsr_automaton.stage_select.StageSelect import StageSelect
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.config.IniGenerator import ACCOUNTS
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.power import CouponPlan as CouponPlanModule
from hsr_automaton.utils.power.CouponPlan import CouponPlan
from hsr_automaton.utils.reporting.Report import GlobalReport, Report

BUTTON = [2331, 772]


class _Game:
    """The Quick Farm window over the guide, with the account's coupons and power."""

    def __init__(self, stageDB, typeID, coupons, power):
        self.powerStep = stageDB.GetEnergyStepByType(typeID)
        self.couponStep = stageDB.GetCouponStepByType(typeID)
        self.coupons = coupons
        self.power = power
        self.window = "guide"
        self.count = 1
        self.farms = []
        self.opened = 0
        self.costText = None

    def Click(self, target, delay=0):
        if target == BUTTON:
            assert self.window == "guide"
            self.window = "setup"
            self.opened += 1
            self.count = 1
        elif target is QuickFarm.CONFIRM:
            assert self.window == "setup"
            self.farms.append(self.count)
            self.power -= self.count * self.powerStep
            self.coupons -= self.count * self.couponStep
            self.window = "finished"

    def ClickWhile(self, target, marker, delay, retryMs=0):
        assert (target, marker) in ((QuickFarm.CLOSE, QuickFarm.RESULT_SCREEN), (QuickFarm.CANCEL, QuickFarm.COST_BAND))
        assert self.window == ("finished" if (target is QuickFarm.CLOSE) else "setup")
        self.window = "guide"

    def SetCount(self, typeID, attempts):
        self.count = attempts

    def Cost(self, *args):
        text = f"Consume {self.count * self.powerStep} {self.count * self.couponStep}"
        return SimpleNamespace(text=self.costText or text)


@pytest.fixture
def openGame(stageDB, monkeypatch):
    monkeypatch.setattr(LibScreen, "_GameWinTitle", lambda: "ahk_pid 1")
    monkeypatch.setattr(LibScreen, "WinGetClientPos", lambda title: (0, 0, 3440, 1440))
    monkeypatch.setattr(QuickFarmModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(QuickFarmModule.StatusOverlay, "Step", lambda *args: None)
    monkeypatch.setattr(DryRun, "active", False)
    GlobalReport.Clear()

    def Open(typeID, coupons, power):
        game = _Game(stageDB, typeID, coupons, power)
        monkeypatch.setattr(QuickFarmModule, "Click", game.Click)
        monkeypatch.setattr(QuickFarmModule, "ClickWhile", game.ClickWhile)
        monkeypatch.setattr(QuickFarm, "SelectAttempts", game.SetCount)
        monkeypatch.setattr(QuickFarmModule.LibOCR, "Scan", game.Cost)
        monkeypatch.setattr(QuickFarm.COST_BAND, "Wait", lambda ms: game.window == "setup")
        monkeypatch.setattr(QuickFarm.RESULT_SCREEN, "Wait", lambda ms: game.window == "finished")
        monkeypatch.setattr(QuickFarmModule.PowerCheck, "ReadCoupons", lambda power: game.coupons)
        monkeypatch.setattr(QuickFarmModule.PowerCheck, "ReadPower", lambda: game.power)
        return game

    yield Open
    GlobalReport.Clear()


@pytest.mark.parametrize(("typeID", "coupons", "power", "wanted", "isInUse", "farms", "result", "after"), [
    # above 900 the week starts: all the power goes, a second window past the 24 attempts of one
    (StageType.CALYX_CRIMSON, 950, 300, None, False, [24, 6], (30, True), "in use"),
    (StageType.STAGNANT_SHADOW, 901, 299, None, False, [8, 1], (9, True), "in use"),
    # up to 900 it waits for the next week
    (StageType.CALYX_GOLD, 900, 300, None, False, [], (0, False), "locked"),
    (StageType.CALYX_GOLD, 850, 300, None, False, [], (0, False), "locked"),
    (StageType.CALYX_GOLD, 219, 0, None, False, [], (0, False), "locked"),
    # a week that has started goes on below 900
    (StageType.CALYX_GOLD, 850, 300, None, True, [24, 6], (30, True), "in use"),
    # down to the reserve, the rest of the power is left to fight
    (StageType.CALYX_GOLD, 710, 300, None, True, [10], (10, False), "locked"),
    (StageType.CALYX_GOLD, 700, 300, None, True, [], (0, False), "locked"),
    # an excess smaller than one attempt counts as the reserve
    (StageType.STAGNANT_SHADOW, 705, 300, None, True, [1], (1, False), "locked"),
    # no power today: nothing farmed, but the week has started
    (StageType.CALYX_GOLD, 1000, 9, None, False, [], (0, False), "in use"),
    # not more than was picked
    (StageType.CALYX_GOLD, 1000, 300, 5, False, [5], (5, True), "in use"),
    (StageType.CALYX_GOLD, 703, 300, 5, True, [3], (3, False), "locked"),
])
def test_AWeekStartsAbove900AndEndsAtTheReserve(openGame, typeID, coupons, power, wanted, isInUse, farms, result, after):
    game = openGame(typeID, coupons, power)
    if isInUse:
        Lock.UpdateLock(Lock.COUPONS_IN_USE)
    assert QuickFarm.DoQuickFarm(typeID, BUTTON, CouponPlan(), wanted) == result
    assert game.farms == farms
    # the result shows what is left, so the window opens again only for another round
    assert game.opened == max(len(farms), 1)
    assert Lock.IsHeld(Lock.COUPONS) == (after == "locked")
    assert Lock.IsHeld(Lock.COUPONS_IN_USE) == (after == "in use")
    assert game.window == "guide"
    assert game.power >= 0


def test_OneFarmTakesNoMoreThanTheAccountsMaxAttempts(openGame, stageDB, monkeypatch):
    monkeypatch.setattr(stageDB, "GetMaxUnitsPerRun", lambda typeID, stageID=0: 5)
    game = openGame(StageType.CALYX_GOLD, 950, 120)
    assert QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan(True), 12) == (12, True)
    assert game.farms == [5, 5, 2]
    assert LastCounts.Of(0)["coupons"]["count"] == game.coupons == 938


def test_ARunThatIgnoresTheLocksStillGoesOnMidWeek(openGame, monkeypatch):
    game = openGame(StageType.CALYX_GOLD, 850, 100)
    Lock.UpdateLock(Lock.COUPONS_IN_USE)
    monkeypatch.setattr(RemoteRuns, "IgnoresLocks", lambda: True)
    assert QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan()) == (10, True)
    assert game.farms == [10]


@pytest.mark.parametrize(("coupons", "farms", "report"), [
    (850, [5], "5 attempts, 5 coupons, 845 left"), (702, [5], "5 attempts, 5 coupons, 697 left"),
    (3, [3], "3 attempts, 3 coupons, 0 left"), (0, [], "no coupons used, 0 left")])
@pytest.mark.parametrize("isLocked", [True, False])
def test_SwitchedOnItIgnoresTheReserveAndTheLock(openGame, isLocked, coupons, farms, report):
    game = openGame(StageType.CALYX_GOLD, coupons, 300)
    if isLocked:
        Lock.UpdateLock(Lock.COUPONS)
    QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan(True), 5)
    assert game.farms == farms
    assert Lock.IsHeld(Lock.COUPONS) == isLocked
    assert not Lock.IsHeld(Lock.COUPONS_IN_USE)
    assert report in GlobalReport.Dump()


@pytest.mark.parametrize("unread", ["ReadCoupons", "ReadPower"])
def test_AnUnreadAmountSpendsNothingAndIsReported(openGame, monkeypatch, unread):
    game = openGame(StageType.CALYX_GOLD, 950, 300)
    monkeypatch.setattr(QuickFarmModule.PowerCheck, unread, lambda *args: None)
    assert QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan()) == (0, False)
    assert game.farms == []
    assert game.window == "guide"
    assert Lock.IsUnlocked(Lock.COUPONS)
    assert "could not be read" in GlobalReport.Dump()


# 201 was read as 2201 in the game, and 12 attempts too many were farmed
@pytest.mark.parametrize("second", [999, None])
def test_ACountThatDoesNotFollowTheFarmingStops(openGame, monkeypatch, second):
    game = openGame(StageType.CALYX_CRIMSON, 703, 151)
    Lock.UpdateLock(Lock.COUPONS_IN_USE)
    counts = [703] + ([second] * QuickFarm.READS)
    monkeypatch.setattr(QuickFarmModule.PowerCheck, "ReadCoupons", lambda power: counts.pop(0))
    assert QuickFarm.DoQuickFarm(StageType.CALYX_CRIMSON, BUTTON, CouponPlan()) == (3, False)
    assert game.farms == [3]
    assert Lock.IsUnlocked(Lock.COUPONS)
    assert "could not be read" in GlobalReport.Dump()
    assert "left" not in GlobalReport.Dump()


def test_ALastCountThatIsUnreadDoesNotStartAFightWithoutPower(openGame, monkeypatch):
    openGame(StageType.CALYX_CRIMSON, 950, 121)
    counts = [950] + ([None] * QuickFarm.READS)
    monkeypatch.setattr(QuickFarmModule.PowerCheck, "ReadCoupons", lambda power: counts.pop(0))
    assert QuickFarm.DoQuickFarm(StageType.CALYX_CRIMSON, BUTTON, CouponPlan()) == (12, True)


@pytest.mark.parametrize(("wanted", "power", "result"), [
    (2, 300, (2, True)), (None, 20, (2, True)), (30, 300, (24, False))])
def test_AnUnreadPowerAfterTheFarmingStillCountsWhatWasFarmed(openGame, monkeypatch, wanted, power, result):
    game = openGame(StageType.CALYX_GOLD, 950, power)
    monkeypatch.setattr(QuickFarmModule.PowerCheck, "ReadPower", lambda: None if game.farms else game.power)
    assert QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan(True), wanted) == result
    assert "could not be read" in GlobalReport.Dump()


def test_AnUnreadFirstCountIsReadAgain(openGame, monkeypatch):
    game = openGame(StageType.CALYX_GOLD, 950, 50)
    counts = [None, 950, 945]
    monkeypatch.setattr(QuickFarmModule.PowerCheck, "ReadCoupons", lambda power: counts.pop(0))
    assert QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan()) == (5, True)
    assert game.farms == [5]


def test_TheManagersTimeLimitStopsAfterTheRoundThatRuns(openGame, monkeypatch):
    game = openGame(StageType.CALYX_GOLD, 950, 300)
    monkeypatch.setattr(QuickFarmModule.Uninterruptible, "IsHeld", lambda: True)
    assert QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan()) == (24, True)
    assert game.farms == [24]
    assert game.window == "guide"


def test_AFarmIsReportedAlsoWhenALaterOneFails(openGame, monkeypatch):
    game = openGame(StageType.CALYX_GOLD, 950, 300)
    monkeypatch.setattr(QuickFarm, "SelectAttempts",
                        lambda typeID, attempts: game.SetCount(typeID, attempts if (attempts == 24) else 1))
    with pytest.raises(RuntimeError, match="would cost"):
        QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan())
    assert "24 attempts, 24 coupons, 926 left" in GlobalReport.Dump()


def test_TheReportHasOneItemThatGrows(host):
    report = Report()
    report.SetCouponsLeft(901)
    assert report.message == []
    report.AddQuickFarm(1, 1)
    assert report.message == [{"status": "done", "name": "Quick Farm", "detail": "1 attempt, 1 coupon"}]
    report.AddQuickFarm(2, 2)
    report.SetCouponsLeft(898)
    assert report.message == [{"status": "done", "name": "Quick Farm", "detail": "3 attempts, 3 coupons, 898 left"}]
    report.Clear()
    assert report.quickFarmEntry is None


@pytest.mark.parametrize(("choice", "shown"), [(True, True), (False, False), (None, False)])
def test_TheConfirmAndTheHeaderNameTheChoice(stageDB, monkeypatch, choice, shown):
    asked = []
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr("automaton_commons.utils.screen.ImageLoader.ImageLoader.Get", lambda name: "")
    monkeypatch.setattr(StageSelectLogic.GuiBridge, "Confirm", lambda *args: asked.append(args[4]["rows"]) or True)
    gameState = State.GetInstance()
    gameState.SetStageTypeID(StageType.CALYX_GOLD)
    gameState.SetStageID(3)
    gameState.SetRuns([50])
    gameState.SetQuickFarm(choice)
    StageSelectLogic.ShowConfirmMsgBox()
    row = {"label": "Quick Farm", "value": "Enabled"}
    assert (row in asked[0]) == shown
    assert (row in Report.CombatHeader()["rows"]) == shown
    assert ("Quick Farm: Enabled" in Report.SelectedCombat()) == shown


@pytest.mark.parametrize(("typeID", "team"), [(StageType.CALYX_GOLD, 3), (StageType.ORNAMENT_EXTRACTION, 5)])
def test_TheConfirmNamesTheTeamOfTheStageType(stageDB, monkeypatch, typeID, team):
    asked = []
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr("automaton_commons.utils.screen.ImageLoader.ImageLoader.Get", lambda name: "")
    monkeypatch.setattr(StageSelectLogic.GuiBridge, "Confirm", lambda *args: asked.append(args[4]["rows"]) or True)
    AccountSettings.Write(3, "DefaultTeam")
    AccountSettings.Write(5, "OrnamentTeam")
    gameState = State.GetInstance()
    gameState.SetStageTypeID(typeID)
    gameState.SetStageID(1)
    gameState.SetRuns([40])
    StageSelectLogic.ShowConfirmMsgBox()
    assert [row["value"] for row in asked[0] if row["label"] == "Team"] == [str(team)]


def test_AResultThatStillShowsTheOldCountIsReadAgain(openGame, monkeypatch):
    game = openGame(StageType.CALYX_CRIMSON, 950, 121)
    counts = [950, 950, 938]
    monkeypatch.setattr(QuickFarmModule.PowerCheck, "ReadCoupons", lambda power: counts.pop(0))
    assert QuickFarm.DoQuickFarm(StageType.CALYX_CRIMSON, BUTTON, CouponPlan()) == (12, True)
    assert game.window == "guide"
    assert "could not be read" not in GlobalReport.Dump()


# "150 90 24" is the game filling up with 90 of the reserve, seen with 150 power left
@pytest.mark.parametrize("cost", ["Consume 150 90 24", ";ume 150 90", "Consume 240", "Consume 240 2"])
def test_AnUnexpectedCostIsNeverConfirmed(openGame, cost):
    game = openGame(StageType.CALYX_GOLD, 950, 240)
    game.costText = cost
    with pytest.raises(RuntimeError, match="would cost"):
        QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan())
    assert game.farms == []


def test_ADryRunStopsBeforeTheConfirm(openGame, monkeypatch):
    game = openGame(StageType.CALYX_GOLD, 950, 300)
    monkeypatch.setattr(DryRun, "active", True)
    monkeypatch.setattr(DryRun, "skipped", [])
    assert QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan()) == (0, False)
    assert game.farms == []
    assert game.window == "guide"


@pytest.mark.parametrize(("start", "reserve", "coupons", "farms", "after"), [
    # above the account's own start, down to its own reserve
    ("500", "495", 501, [6], "locked"), ("500", "495", 500, [], "locked"), ("0", "0", 3, [3], "locked"),
    # the cap as start never uses them
    ("1000", "700", 1000, [], "locked"),
    # invalid numbers are the defaults, never 0
    ("abc", "", 950, [24, 6], "in use"), ("-1", "1001", 900, [], "locked"),
])
def test_TheAccountsNumbersDecide(openGame, monkeypatch, start, reserve, coupons, farms, after):
    saved = {CouponPlan.WEEK_START_KEY: start, CouponPlan.RESERVE_KEY: reserve}
    monkeypatch.setattr(CouponPlanModule.AccountSettings, "Read", lambda key, default="", account="": saved.get(key, default))
    game = openGame(StageType.CALYX_GOLD, coupons, 300)
    QuickFarm.DoQuickFarm(StageType.CALYX_GOLD, BUTTON, CouponPlan())
    assert game.farms == farms
    assert Lock.IsHeld(Lock.COUPONS) == (after == "locked")
    assert Lock.IsHeld(Lock.COUPONS_IN_USE) == (after == "in use")


def test_TheMenuEditsTheNumbersTheRunReads():
    schema = {key.name: key.default for section in ACCOUNTS.sections for key in section.keys}
    for limit in LOCK_LIMITS[Lock.COUPONS]:
        assert int(schema[limit["key"]]) == limit["default"]


def test_TheManagerNamesTheNumbersAndTheirLock(stageDB, monkeypatch):
    monkeypatch.setattr(RemoteSchema, "AccountGroups", lambda strings: [])
    monkeypatch.setattr(RemoteSchema, "StageCatalog", lambda: None)
    monkeypatch.setattr(RemoteSchema, "LockLimits", LOCK_LIMITS)
    group = RemoteSchema.ManifestJson()["groups"][0]
    assert group["title"] == "Quick Farm coupons"
    assert [(f["label"], f["default"]) for f in group["fields"]] == [("Use coupons above", 900), ("Coupons to keep", 700)]
    assert all(f["help"] for f in group["fields"])


def test_TheLockDecidesUnlessThePickerWasAsked(stageDB):
    typeDB = StageTypeDatabase.GetInstance()
    wanted = [stageType.id for stageType in typeDB.GetAll() if typeDB.AllowsQuickFarm(stageType.id)]
    assert wanted == [StageType.CALYX_GOLD, StageType.CALYX_CRIMSON, StageType.STAGNANT_SHADOW]
    assert CouponPlan().isWanted
    assert not CouponPlan().isManual
    assert not CouponPlan(False).isWanted
    assert CouponPlan(True).isManual

    Lock.UpdateLock(Lock.COUPONS)
    assert not CouponPlan().isWanted
    assert not CouponPlan(False).isWanted
    assert CouponPlan(True).isWanted
    assert CouponPlan(True).isManual


def test_ThePickersToggleStartsOff(stageDB):
    typeDB = StageTypeDatabase.GetInstance()
    assert Lock.IsUnlocked(Lock.COUPONS)
    assert typeDB.ExtraJson(typeDB.GetById(StageType.CALYX_GOLD)) == {"quickFarm": 1, "quickFarmOn": 0}
    assert typeDB.ExtraJson(typeDB.GetById(StageType.CAVERN_OF_CORROSION)) == {}


@pytest.mark.parametrize(("reply", "choice"), [({"quickFarm": 1}, True), ({"quickFarm": 0}, False)])
def test_ThePickersToggleReachesTheRun(stageDB, monkeypatch, reply, choice):
    seen = []
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(StageSelect, "RunQuickFarm", classmethod(lambda cls, *args: seen.append(args) or (5, True)))
    gameState = State.GetInstance()
    gameState.SetStageTypeID(StageType.CALYX_GOLD)
    gameState.SetStageID(3)
    gameState.SetAttempts(5)
    gameState.SetRuns([50])
    StageSelectHooks.OnPicked(reply)
    StageSelect.Orchestrator()
    # the saved stage never asks, whatever was picked before
    StageSelect.OrchestratorUntilExhausted()
    assert seen == [(StageType.CALYX_GOLD, 3, 5, choice), (StageType.CALYX_GOLD, 3)]


def test_TheSliderMatchesTheCaptures(openGame, monkeypatch):
    openGame(StageType.CALYX_CRIMSON, 219, 300)
    assert QuickFarm.SliderPoint(StageType.CALYX_CRIMSON, 23)[0] == pytest.approx(2059, abs=3)
    assert QuickFarm.SliderPoint(StageType.CALYX_CRIMSON, 10)[0] == pytest.approx(1578, abs=3)
    assert QuickFarm.SliderPoint(StageType.STAGNANT_SHADOW, 8) == [2097, 785]
    monkeypatch.setattr(StageLoadoutModule.LibOCR, "Scan", lambda *args: SimpleNamespace(text="Farming Attempts 24"))
    assert QuickFarm.ReadAttempts(StageType.CALYX_CRIMSON) == 24


@pytest.fixture
def run(stageDB, monkeypatch):
    """The steps of a combat run after the coupons, which leave what the test says."""
    done = []
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(StageSelect, "SelectStage", classmethod(lambda cls, *ids: done.append("travel") or True))
    monkeypatch.setattr(StageSelect, "RunFights",
                        classmethod(lambda cls, typeID, perRun, wanted=None: done.append((perRun, wanted))))
    gameState = State.GetInstance()
    gameState.SetStageTypeID(StageType.CALYX_GOLD)
    gameState.SetStageID(3)
    gameState.SetAttempts(25)
    gameState.SetRuns([240, 10])
    gameState.SetMaxAttempts(24)

    def Coupons(farmed, isDone):
        monkeypatch.setattr(StageSelect, "RunQuickFarm", classmethod(lambda cls, *args: (farmed, isDone)))
        return done

    return Coupons


@pytest.mark.parametrize(("farmed", "isDone", "steps"), [
    (0, False, ["travel", (24, 25)]),
    (10, False, ["travel", (24, 15)]),
    (25, True, []),
])
def test_APickedRunFightsOnlyWhatTheCouponsLeft(run, farmed, isDone, steps):
    done = run(farmed, isDone)
    StageSelect.Orchestrator()
    assert done == steps


def test_ASavedStageDoneWithCouponsIsNotFought(run):
    done = run(30, True)
    StageSelect.OrchestratorUntilExhausted()
    assert done == []


def test_TheCouponsAreUsedFromTheStagesRowAndTheGuideIsLeft(stageDB, gameScreen, monkeypatch):
    gameScreen(np.zeros((1440, 3440, 4), np.uint8))
    done = []
    monkeypatch.setattr(StageSelect, "_OpenStageList", classmethod(lambda cls, typeID: done.append(("list", typeID))))
    monkeypatch.setattr(Guide, "LocateStageButtons", classmethod(lambda cls, typeID, stageID: 700 + stageID))
    monkeypatch.setattr(QuickFarm, "DoQuickFarm", classmethod(
        lambda cls, typeID, button, plan, wanted: done.append((typeID, button, wanted, plan.isManual)) or (2, False)))
    monkeypatch.setattr(StageSelectModule, "BackToScreen", lambda *args: done.append("back to game"))

    assert StageSelect.RunQuickFarm(StageType.CALYX_CRIMSON, 3, 7) == (2, False)
    assert done == [("list", StageType.CALYX_CRIMSON), (StageType.CALYX_CRIMSON, [2331, 703], 7, False), "back to game"]
    done.clear()
    assert StageSelect.RunQuickFarm(StageType.CAVERN_OF_CORROSION, 1, 7, True) == (0, False)
    assert done == []
    # switched on in the picker, or off
    StageSelect.RunQuickFarm(StageType.CALYX_CRIMSON, 3, 7, True)
    assert StageSelect.RunQuickFarm(StageType.CALYX_CRIMSON, 3, 7, False) == (0, False)
    assert [step[3] for step in done if (len(step) == 4)] == [True]
