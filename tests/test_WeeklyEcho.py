"""The switch that lets the preset run spend the week's Echo of War attempts before the saved stage."""

import pytest

from automaton_commons.gui import ConfigPayloadCore
from automaton_commons.remote import RemoteSchema
from automaton_commons.utils.locks import LockCore as LockCoreModule
from automaton_commons.utils.login.AccountSettings import AccountSettings
from hsr_automaton.battle.TeamSlots import TeamIncomplete
from hsr_automaton.gui import GameConf
from hsr_automaton.stage_select import StageSelect as StageSelectModule
from hsr_automaton.stage_select.EchoAttempts import EchoAttempts
from hsr_automaton.stage_select.StageSelect import StageSelect
from hsr_automaton.stage_select.WeeklyEcho import WeeklyEcho
from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.reporting.Report import GlobalReport, Report

ECHO = StageType.ECHO_OF_WAR
SAVED_STAGE = [StageType.CALYX_GOLD, 3]


@pytest.fixture
def switchedOn(stageDB, monkeypatch):
    monkeypatch.setattr(State, "_instance", None)
    AccountSettings.Write(1, WeeklyEcho.KEY)
    AccountSettings.Write(4, WeeklyEcho.STAGE_KEY)


@pytest.fixture
def fights(switchedOn, monkeypatch):
    """The bosses and fights of a run, in order; every fight wins what it was asked for."""
    done = []

    def Fight(cls, typeID, perRun, wanted=None):
        done.append(("fights", typeID, wanted))
        GlobalReport.AddCombatRun(wanted or 1, 30)

    monkeypatch.setattr(MacroSuitesModule, "PresetStageIDs", lambda: SAVED_STAGE)
    monkeypatch.setattr(MacroSuitesModule.BuildingTarget, "Deselect", classmethod(lambda cls: None))
    monkeypatch.setattr(MacroSuitesModule, "_RestoreBuildingTarget", lambda: None)
    monkeypatch.setattr(MacroSuitesModule, "BackToGame", lambda: None)
    monkeypatch.setattr(MacroSuites, "_ClaimPhoneAndTraining", staticmethod(lambda: None))
    monkeypatch.setattr(MacroSuitesModule.BattlePass, "Claim", classmethod(lambda cls: None))
    monkeypatch.setattr(StageSelect, "_OpenStageList", classmethod(lambda cls, typeID: None))
    monkeypatch.setattr(StageSelectModule.Guide, "ClickOnStage", lambda *ids: done.append(ids))
    monkeypatch.setattr(EchoAttempts, "CheckList", classmethod(lambda cls: cls.Left()))
    monkeypatch.setattr(StageSelect, "RunFights", classmethod(Fight))
    monkeypatch.setattr(StageSelect, "OrchestratorUntilExhausted", classmethod(lambda cls: done.append("saved stage")))
    monkeypatch.setattr(StageSelect, "Orchestrator", classmethod(lambda cls: done.append("picked stage")))
    GlobalReport.Clear()
    yield done
    GlobalReport.Clear()


def _RunPreset():
    MacroSuites.DoDailiesEnergyPreset(withEndScreen=False)


def test_ItIsOffUntilSwitchedOn(stageDB):
    assert not WeeklyEcho.IsDue()


def test_TheAccountFormOffersTheSwitchWithItsStage(host):
    settings = [s for group in GameConf.AccountSchema([], 0) for row in group.rows for s in row]
    switch = next(s for s in settings if (s.key == WeeklyEcho.KEY))
    assert (switch.default, switch.stageKey, switch.stageType) == (0, WeeklyEcho.STAGE_KEY, ECHO)


def test_TheManagerCanPickTheBossButNotAsThePresetStage(stageDB, monkeypatch):
    monkeypatch.setattr(ConfigPayloadCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(ConfigPayloadCore, "StageDatabase", StageDatabase)
    monkeypatch.setattr(RemoteSchema, "AccountGroups", lambda strings: GameConf.AccountSchema([], 0, strings=strings))
    schema = RemoteSchema.ManifestJson()
    boss = next(f for group in schema["groups"] for f in group["fields"] if (f["key"] == WeeklyEcho.STAGE_KEY))
    assert (boss["enabled_by"], len(boss["choices"])) == (WeeklyEcho.KEY, StageDatabase.GetInstance().CountByTypeID(ECHO) + 1)
    assert [t["id"] for t in schema["stages"]["types"] if (not t.get("preset_allowed", True))] == [ECHO]


def test_AllAttemptsGoToTheChosenBossBeforeTheSavedStage(fights):
    _RunPreset()
    assert fights == [(ECHO, 4), ("fights", ECHO, 3), "saved stage"]
    details = [entry["detail"] for entry in GlobalReport.message if (entry["name"] == Report.ECHO_OF_WAR)]
    assert [detail.split(", ")[1] for detail in details] == ["3 attempts"]


def test_ALaterRunOfTheWeekDoesWhatIsLeft(fights):
    Lock.SetCount(Lock.ECHO_OF_WAR, 1)
    _RunPreset()
    assert ("fights", ECHO, 2) in fights


def test_ItWaitsForTheResetOnceTheWeekIsUsedUp(fights, monkeypatch):
    Lock.SetCount(Lock.ECHO_OF_WAR, 3)
    _RunPreset()
    assert fights == ["saved stage"]
    nextWeek = LockCoreModule.DateAdd(LockCoreModule.ANow(), 8, "Days")
    monkeypatch.setattr(LockCoreModule, "ANow", lambda: nextWeek)
    assert WeeklyEcho.IsDue()


def test_APickedStageIsFoughtAlone(fights):
    MacroSuites._FightThenClaim(StageSelect.Orchestrator)
    assert fights == ["picked stage"]


def test_AttemptsPlayedByHandAreNoError(fights, monkeypatch):
    monkeypatch.setattr(EchoAttempts, "CheckList", classmethod(lambda cls: 0))
    _RunPreset()
    assert fights == ["saved stage"]
    assert not GlobalReport.HasError()


def test_WithoutAChosenBossTheReportSaysSo(fights):
    AccountSettings.Write(0, WeeklyEcho.STAGE_KEY)
    _RunPreset()
    assert fights == ["saved stage"]
    assert "No stage is chosen for the weekly Echo of War" in GlobalReport.Dump()


@pytest.mark.parametrize("problem", [RuntimeError("unknown screen"), TeamIncomplete("team lacks 4 characters")])
def test_AFailedBossDoesNotStopTheSavedStage(fights, monkeypatch, problem):
    def Fail(cls, *args):
        raise problem

    monkeypatch.setattr(StageSelect, "RunFights", classmethod(Fail))
    _RunPreset()
    assert fights[-1] == "saved stage"
    assert str(problem) in GlobalReport.Dump()


@pytest.mark.parametrize("isHeld", [False, True])
def test_TheManagersTimeLimitDuringItStartsNoSavedStage(fights, monkeypatch, isHeld):
    monkeypatch.setattr(MacroSuitesModule, "IsHeld", lambda: isHeld)
    _RunPreset()
    assert ("saved stage" in fights) != isHeld
    assert any(step[0] == "fights" for step in fights)
