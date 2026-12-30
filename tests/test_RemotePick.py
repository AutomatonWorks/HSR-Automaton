"""The manager's stage pick runs "Do dailies and Trailblaze Power" without asking anyone at the PC."""

import pytest

from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.menus import StageSelectCore
from automaton_commons.i18n.Locale import Locale
from automaton_commons.remote.RemoteRuns import RemoteRuns, RunStart
from automaton_commons.utils.config import IniValidator as IniValidatorModule
from hsr_automaton.Constants import GuideTab
from hsr_automaton.gui import StageSelectLogic
from hsr_automaton.gui.MacroMenu import MacroMenu
from hsr_automaton.gui.StageSelectLogic import StageSelectHooks
from hsr_automaton.stage_select import StageSelect as StageSelectModule
from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.power.Replenish import Replenish
from hsr_automaton.utils.reporting.Report import GlobalReport

MACRO = "do_dailies_energy"
PICK = {"typeId": StageType.CALYX_GOLD, "stageId": 3, "amount": 255}
POWER_READ = [("tab", GuideTab.SURVIVAL_INDEX), "ReadPowerBar"]


@pytest.fixture
def dialogs(stageDB, monkeypatch):
    """Every window that would wait for a person; empty after a clean remote run."""
    shown = []
    monkeypatch.setattr(GuiBridge, "IsConnected", classmethod(lambda cls: True))
    monkeypatch.setattr(GuiBridge, "RequestWhileShown", classmethod(lambda cls, kind, payload: shown.append(kind) or ""))
    monkeypatch.setattr(StageSelectLogic.Reminder, "ShowReminders", lambda: shown.append("reminders"))
    monkeypatch.setattr(StageSelectHooks, "remotePick", None)
    monkeypatch.setattr(StageSelectLogic, "ActivateGame", lambda: None)
    monkeypatch.setattr(StageSelectLogic, "SaveState", lambda: None)
    monkeypatch.setattr(StageSelectCore, "LoadState", lambda: None)
    monkeypatch.setattr(StageSelectCore, "StageSelectPayload", dict)
    monkeypatch.setattr(StageSelectCore, "StageSelectHooks", StageSelectHooks)
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(IniValidatorModule, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(IniValidatorModule, "StageDatabase", StageDatabase)
    monkeypatch.setattr(RemoteRuns, "_userMacro", staticmethod(lambda: False))
    RemoteRuns.Reset()
    GlobalReport.Clear()
    yield shown
    RemoteRuns.Reset()
    GlobalReport.Clear()


@pytest.fixture
def macroRun(dialogs, monkeypatch):
    """What the whole macro did, with the game navigation replaced."""
    done = []
    for owner, name in ((MacroSuitesModule.Assignments, "ClaimMarked"),
                        (MacroSuitesModule.Assignments, "ClaimAfterDailies"),
                        (MacroSuitesModule.Mail, "ClaimAllMail"), (MacroSuitesModule.Notice, "ResolveNotices"),
                        (MacroSuitesModule.BattlePass, "Claim"),
                        (MacroSuitesModule.SupportCharacter, "ClaimRewards"),
                        (MacroSuitesModule.Achievements, "ClaimAchievements"),
                        (MacroSuitesModule, "LeaveMenus"),
                        (MacroSuitesModule.BuildingTarget, "Deselect"),
                        (MacroSuitesModule.BuildingTarget, "Restore")):
        monkeypatch.setattr(owner, name, lambda *args, step=name: done.append(step))
    monkeypatch.setattr(MacroSuitesModule.Dailies, "DoDailies",
                        lambda *args: done.append("DoDailies") or (False, False))
    monkeypatch.setattr(MacroSuitesModule.PowerCheck, "ReadPowerBar",
                        lambda: done.append("ReadPowerBar") or (None, None))
    monkeypatch.setattr(MacroSuitesModule.Guide, "ReadImmersifiers", lambda: None)
    monkeypatch.setattr(Replenish, "ReadFuel", lambda reserved: done.append("ReadFuel"))
    monkeypatch.setattr(MacroSuitesModule.Guide, "OpenOnTab", lambda tab: done.append(("tab", tab)))
    monkeypatch.setattr(StageSelectModule.StageSelect, "SelectStage",
                        classmethod(lambda cls, typeID, stageID: done.append((typeID, stageID)) or True))
    monkeypatch.setattr(StageSelectModule.StageSelect, "RunQuickFarm", classmethod(lambda cls, *args: (0, False)))
    monkeypatch.setattr(StageSelectModule.StageSelect, "RunFights",
                        classmethod(lambda cls, typeID, perRun, wanted=None: done.append(("fights", perRun, wanted))))
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: None)
    monkeypatch.setattr(MacroSuitesModule.Game, "EndScreen",
                        lambda status="completed": done.append(GlobalReport.EndStatus(status)))
    monkeypatch.setattr(GlobalReport, "EndReport", lambda: done.append(GlobalReport.Dump()))
    return done


def _RunAs(pick, fn, macro=MACRO) -> list:
    results = []
    RemoteRuns.RunFromCommandLine(RunStart("macro", macro, "run-1", pick), lambda: results.append(fn()))
    return results


@pytest.mark.parametrize("macroId", [MACRO, "do_everything"])
def test_TheManifestOffersTheMacroWithAStagePicker(host, macroId):
    macro = next(entry for entry in MacroMenu.ManifestJson() if entry["id"] == macroId)
    assert macro["needs_gui"] is True
    assert macro["stage_picker"] == "interactive"


def test_ARemotePickIsRoundedAndSplitLikeAHandPickWithoutAnyDialog(dialogs):
    assert _RunAs(PICK, StageSelectCore.RunStageSelect) == [True]
    gameState = State.GetInstance()
    assert (gameState.GetStageTypeID(), gameState.GetStageID()) == (StageType.CALYX_GOLD, 3)
    assert gameState.GetTrailblazePower() == 250
    assert gameState.GetAttempts() == 25
    assert gameState.GetRuns() == [240, 10]
    assert dialogs == []


def test_ThePickIsGoneOnceTheRunUsedIt(dialogs):
    _RunAs(PICK, StageSelectCore.RunStageSelect)
    assert StageSelectHooks.HasRemotePick() is False


def test_ALocalPickStillShowsTheRemindersAndThePicker(dialogs):
    assert StageSelectCore.RunStageSelect() is False
    assert dialogs == ["reminders", "show_stage_select"]


@pytest.mark.parametrize(("pick", "expected"), [
    ({"typeId": 999, "stageId": 999, "amount": 80}, (1, 1, 80)),
    ({"typeId": StageType.CALYX_GOLD, "stageId": -1, "amount": 20}, (StageType.CALYX_GOLD, 1, 20)),
    ({"typeId": StageType.STAGNANT_SHADOW, "stageId": 2, "amount": -5}, (StageType.STAGNANT_SHADOW, 2, 30)),
    ({"typeId": StageType.STAGNANT_SHADOW, "stageId": 2, "amount": 1_000_000}, (StageType.STAGNANT_SHADOW, 2, 30)),
    ({"typeId": StageType.ECHO_OF_WAR, "stageId": 2, "amount": 9999}, (StageType.ECHO_OF_WAR, 2, 90)),
    ({"typeId": StageType.CALYX_GOLD}, (StageType.CALYX_GOLD, 1, 10)),
])
def test_InvalidValuesFallBackToTheValidators(dialogs, pick, expected):
    assert _RunAs(pick, StageSelectCore.RunStageSelect) == [True]
    gameState = State.GetInstance()
    assert (gameState.GetStageTypeID(), gameState.GetStageID(), gameState.GetTrailblazePower()) == expected
    assert dialogs == []


def test_ARemoteRunFightsItsPickAndEndsCompleted(dialogs, macroRun):
    _RunAs(PICK, MacroSuites.DoDailiesEnergy)
    assert macroRun[:-1] == [*POWER_READ, "Deselect", (StageType.CALYX_GOLD, 3), ("fights", 24, 25), "Restore",
                             "ClaimMarked", "ClaimAllMail", "ClaimRewards", "LeaveMenus",
                             "DoDailies", "ClaimAfterDailies", "Claim", "completed"]
    assert dialogs == []


def test_DoEverythingFightsTheRemotePickToo(dialogs, macroRun):
    _RunAs(PICK, MacroMenu._Find("do_everything")["run"], "do_everything")
    assert (("fights", 24, 25) in macroRun) and (macroRun[-2] == "completed")
    assert dialogs == []


def test_AFightThatStopsStillClaimsTheDailies(dialogs, macroRun, monkeypatch):
    def Fail(cls, *args):
        raise RuntimeError("unknown screen")

    monkeypatch.setattr(StageSelectModule.StageSelect, "RunFights", classmethod(Fail))
    _RunAs(PICK, MacroSuites.DoDailiesEnergy)
    assert "DoDailies" in macroRun
    assert macroRun[-3:-1] == ["Claim", "error"]
    assert "unknown screen" in macroRun[-1]
    assert dialogs == []


def test_ARunByHandFightsItsPickWithoutAnyDialog(dialogs, macroRun, monkeypatch):
    monkeypatch.setattr(MacroSuitesModule, "RunStageSelect", lambda: True)
    State.GetInstance().SetStageTypeID(StageType.CALYX_GOLD)
    State.GetInstance().SetStageID(3)
    State.GetInstance().SetAttempts(25)
    State.GetInstance().SetRuns([240, 10])
    State.GetInstance().SetMaxAttempts(24)
    MacroSuites.DoDailiesEnergy()
    assert dialogs == []
    assert ("fights", 24, 25) in macroRun
    assert macroRun[-2] == "completed"


# Only a closed picker leads back to the game, a picked stage starts from the guide that is still open
@pytest.mark.parametrize("isGuideOpen", [True, False])
@pytest.mark.parametrize(("isPicked", "expected"), [(True, "Deselect"), (False, "back to game")])
def test_APickedStageStartsInTheGuide(dialogs, macroRun, monkeypatch, isPicked, expected, isGuideOpen):
    def Pick():
        macroRun.append("picker")
        return isPicked

    monkeypatch.setattr(MacroSuitesModule, "RunStageSelect", Pick)
    monkeypatch.setattr(MacroSuitesModule.Guide, "KeepOpen", lambda: isGuideOpen)
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: macroRun.append("back to game"))
    State.GetInstance().SetStageTypeID(StageType.CALYX_GOLD)
    State.GetInstance().SetStageID(3)
    State.GetInstance().SetRuns([240])
    MacroSuites.DoDailiesEnergy()
    # a guide that is open already is not closed first
    start = [] if isGuideOpen else ["back to game"]
    assert macroRun[:len(start) + 1] == [*start, ("tab", GuideTab.SURVIVAL_INDEX)]
    assert macroRun[macroRun.index("picker") + 1] == expected
    assert ("Deselect" in macroRun) == isPicked


@pytest.mark.parametrize(("typeID", "changes", "expected"), [
    (StageType.CALYX_GOLD, {"quickFarm": 1}, True),
    (StageType.CALYX_GOLD, {"quickFarm": 0}, None),
    (StageType.CALYX_GOLD, {}, None),
    (StageType.CAVERN_OF_CORROSION, {"quickFarm": 1}, None),
])
def test_QuickFarmIsForcedOnlyWhenThePickAsksForIt(dialogs, typeID, changes, expected):
    StageSelectLogic.RunRemoteStageSelect({"typeId": typeID, "stageId": 1, "amount": 80, **changes})
    assert State.GetInstance().GetQuickFarm() is expected


def test_AStageThatCannotRunIsReportedAndTheRestStillHappens(dialogs, macroRun, monkeypatch):
    monkeypatch.setattr(StageSelectModule.StageSelect, "RunFights", classmethod(
        lambda cls, *args: cls._CannotRun("stage_select.no_echo_attempts")))
    _RunAs({"typeId": StageType.ORNAMENT_EXTRACTION, "stageId": 1, "amount": 80}, MacroSuites.DoDailiesEnergy)
    assert macroRun[-3:-1] == ["Claim", "error"]
    assert Locale.Get("stage_select.no_echo_attempts") in macroRun[-1]
    assert dialogs == []


def test_EchoOfWarOnItsWeeklyLimitEndsAsAnErrorBeforeAnyStep(dialogs, macroRun, monkeypatch):
    monkeypatch.setattr(Lock, "IsLocked", classmethod(lambda cls, id_: id_ == Lock.ECHO_OF_WAR))
    _RunAs({"typeId": StageType.ECHO_OF_WAR, "stageId": 1, "amount": 90}, MacroSuites.DoDailiesEnergy)
    assert macroRun[:-1] == [*POWER_READ, "Restore", "error"]
    assert "Echo of War: Weekly Limit Reached" in macroRun[-1]
    assert dialogs == []
