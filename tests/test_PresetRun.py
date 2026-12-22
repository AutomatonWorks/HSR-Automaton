"""The preset run travels to the account's stage after the dailies and always ends back in the game."""

import pytest

from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.ui_navigation import Guide as GuideModule
from hsr_automaton.ui_navigation.Guide import Guide


@pytest.fixture
def steps(stageDB, monkeypatch):
    """What the run does, in order, with the game navigation replaced."""
    done = []
    monkeypatch.setattr(MacroSuitesModule, "PresetStageIDs", lambda: [StageType.CALYX_GOLD, 3])
    monkeypatch.setattr(MacroSuites, "DoDailies", staticmethod(lambda: done.append("dailies")))
    monkeypatch.setattr(Guide, "DeselectBuildingTarget", classmethod(lambda cls: done.append("deselect target")))
    monkeypatch.setattr(MacroSuitesModule.StageSelect, "SelectStage",
                        classmethod(lambda cls, typeID, stageID: done.append((typeID, stageID))))
    monkeypatch.setattr(MacroSuitesModule.GlobalReport, "AlertOrError", lambda message: done.append("alert"))
    monkeypatch.setattr(MacroSuitesModule, "_BackToGame", lambda: done.append("back to game"))
    return done


def test_ThePresetRunTravelsToItsStageAfterTheDailies(steps):
    assert MacroSuites.DoDailiesEnergyPreset()
    assert steps == ["dailies", "deselect target", (StageType.CALYX_GOLD, 3), "alert", "back to game"]


def test_AStageThatCannotBeReachedStillGoesBackToTheGame(steps, monkeypatch):
    def Fail(cls, typeID, stageID):
        raise RuntimeError("not found")

    monkeypatch.setattr(MacroSuitesModule.StageSelect, "SelectStage", classmethod(Fail))
    with pytest.raises(RuntimeError, match="not found"):
        MacroSuites.DoDailiesEnergyPreset()
    assert steps == ["dailies", "deselect target", "back to game"]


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
