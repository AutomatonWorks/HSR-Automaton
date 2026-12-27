"""The preset run travels to the account's stage after the dailies, ends back in the game and reports once."""

import pytest

from hsr_automaton.suites import LauncherSuites as LauncherSuitesModule
from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.suites.LauncherSuites import LauncherSuites
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation import Guide as GuideModule
from hsr_automaton.ui_navigation.building_target.BuildingTarget import BuildingTarget
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.reporting.Report import GlobalReport, Report


@pytest.fixture
def steps(stageDB, monkeypatch):
    """What the run does, in order, with the game navigation replaced."""
    done = []
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(MacroSuitesModule, "PresetStageIDs", lambda: [StageType.CALYX_GOLD, 3])
    monkeypatch.setattr(MacroSuites, "DoDailies", staticmethod(lambda: done.append("dailies")))
    monkeypatch.setattr(BuildingTarget, "Deselect", classmethod(lambda cls: done.append("deselect target")))
    monkeypatch.setattr(BuildingTarget, "Restore", classmethod(lambda cls: done.append("restore target")))
    monkeypatch.setattr(MacroSuitesModule.StageSelect, "SelectStage",
                        classmethod(lambda cls, typeID, stageID: done.append((typeID, stageID))))
    monkeypatch.setattr(MacroSuitesModule.StageSelect, "RunQuickFarm", classmethod(lambda cls, *args: (0, False)))
    monkeypatch.setattr(MacroSuitesModule.StageSelect, "RunFights",
                        classmethod(lambda cls, typeID, perRun, wanted=None: done.append(("fights", perRun, wanted))))
    monkeypatch.setattr(MacroSuitesModule.GlobalReport, "AlertOrError", lambda message: done.append("alert"))
    monkeypatch.setattr(MacroSuitesModule, "_BackToGame", lambda: done.append("back to game"))
    monkeypatch.setattr(MacroSuitesModule.Game, "EndScreen", classmethod(
        lambda cls, status="completed": done.append("end screen: " + GlobalReport.EndStatus(status))))
    monkeypatch.setattr(GlobalReport, "EndReport", lambda: done.append("report"))
    GlobalReport.Clear()
    yield done
    GlobalReport.Clear()


@pytest.fixture
def launcher(steps, monkeypatch):
    """The launcher around the same run, the game entered without playing it."""
    monkeypatch.setattr(LauncherSuitesModule, "PresetStageIDs", lambda: [StageType.CALYX_GOLD, 3])
    monkeypatch.setattr(LauncherSuitesModule.OverlayNotice, "Show", lambda *args: None)
    monkeypatch.setattr(LauncherSuitesModule.Reminder, "CheckReminders", lambda: "")
    monkeypatch.setattr(LauncherSuites, "_Enter", classmethod(lambda cls: True))
    return steps


def FailTravel(monkeypatch):
    def Fail(cls, typeID, stageID):
        raise RuntimeError("not found")

    monkeypatch.setattr(MacroSuitesModule.StageSelect, "SelectStage", classmethod(Fail))


def Items(status):
    return [entry for entry in GlobalReport.message if entry["status"] == status]


BACK = ["back to game", "restore target", "back to game"]
TRAVEL = ["dailies", "deselect target", (StageType.CALYX_GOLD, 3), ("fights", 24, None), *BACK]
FAILED_TRAVEL = ["dailies", "deselect target", *BACK]


def test_ThePresetRunTravelsToItsStageAfterTheDailies(steps):
    assert MacroSuites.DoDailiesEnergyPreset()
    assert steps == [*TRAVEL, "end screen: completed", "report"]
    assert [item["detail"] for item in Items("info")] == [Report.DAILIES_ENERGY_PRESET]


def test_AStageThatCannotBeReachedIsReportedBackInTheGame(steps, monkeypatch):
    FailTravel(monkeypatch)
    assert MacroSuites.DoDailiesEnergyPreset()
    assert steps == [*FAILED_TRAVEL, "end screen: error", "report"]
    assert [item["name"] for item in Items("error")] == ["not found"]


def test_ATargetThatCannotBeRestoredIsReported(steps, monkeypatch):
    def Fail(cls):
        raise RuntimeError("no portrait")

    monkeypatch.setattr(BuildingTarget, "Restore", classmethod(Fail))
    assert MacroSuites.DoDailiesEnergyPreset()
    assert steps[-3:] == ["back to game", "end screen: error", "report"]
    assert [item["name"] for item in Items("error")] == ["no portrait"]


def test_AFightThatStopsIsReportedAndTheTargetComesBack(steps, monkeypatch):
    def Fail(cls, *args):
        raise RuntimeError("unknown screen")

    monkeypatch.setattr(MacroSuitesModule.StageSelect, "RunFights", classmethod(Fail))
    assert MacroSuites.DoDailiesEnergyPreset()
    assert steps[-5:] == [*BACK, "end screen: error", "report"]
    assert [item["name"] for item in Items("error")] == ["unknown screen"]


def test_WithoutEndScreenTheReportIsLeftToTheCaller(steps):
    assert MacroSuites.DoDailiesEnergyPreset(False)
    assert steps == TRAVEL
    assert len(Items("info")) == 1


def test_ANewRunStartsOnAnEmptyReport(steps):
    GlobalReport.AddItem("error", "from the run before")
    MacroSuites.DoDailiesEnergyPreset()
    assert Items("error") == []


@pytest.mark.parametrize("suite", ["PlayGameDailiesEnergyPreset", "PlayGameEverything"])
def test_TheLauncherReportsOnce(launcher, suite):
    getattr(LauncherSuites, suite)()
    assert launcher == [*TRAVEL, "end screen: completed", "report"]
    assert [item["detail"] for item in Items("info")] == [Report.DAILIES_ENERGY_PRESET + Report.ENTER_GAME]


def test_AFailureFromTheLauncherReportsOnce(launcher, monkeypatch):
    FailTravel(monkeypatch)
    LauncherSuites.PlayGameDailiesEnergyPreset()
    assert launcher == [*FAILED_TRAVEL, "end screen: error", "report"]


def test_TheLauncherPassesWithEndScreenOn(launcher):
    assert LauncherSuites.PlayGameDailiesEnergyPreset(False)
    assert launcher == TRAVEL


def test_AGameThatCannotBeEnteredRunsNothing(launcher, monkeypatch):
    monkeypatch.setattr(LauncherSuites, "_Enter", classmethod(lambda cls: False))
    assert not LauncherSuites.PlayGameDailiesEnergyPreset()
    assert launcher == []


def test_WithoutAPresetStageNothingRuns(steps, monkeypatch):
    monkeypatch.setattr(MacroSuitesModule, "PresetStageIDs", lambda: [0, 0])
    assert not MacroSuites.DoDailiesEnergyPreset()
    assert steps == ["alert"]


@pytest.mark.parametrize(("isRemote", "alerts"), [(True, 0), (False, 1)])
def test_AMissingRowOnlyAlertsWhenSomeoneIsThere(host, monkeypatch, isRemote, alerts):
    shown = []
    monkeypatch.setattr(GuideModule.RemoteRuns, "IsRemoteRun", lambda: isRemote)
    monkeypatch.setattr(GuideModule.GuiBridge, "Alert", lambda *args: shown.append(args))
    monkeypatch.setattr(GuideModule, "BackToScreen", lambda *args: None)
    with pytest.raises(RuntimeError, match="Bud of Memories"):
        Guide.AbortStageSelect("ClickOnStage", "stage_select.abort_row", "Bud of Memories")
    assert len(shown) == alerts
