"""The macro menu's "Do everything" button and which Trailblaze Power run it chains."""

import pytest

from automaton_commons.gui.menus import StageSelectCore
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.storage.FileHelper import FileHelper
from hsr_automaton.gui.MacroMenu import MacroMenu
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase


@pytest.fixture
def ran(stageDB, monkeypatch):
    calls = []
    monkeypatch.setattr(StageSelectCore, "StageDatabase", StageDatabase)
    monkeypatch.setattr(StageSelectCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(MacroSuites, "DoDailiesEnergy", lambda: calls.append("picker"))
    monkeypatch.setattr(MacroSuites, "DoDailiesEnergyPreset", lambda: calls.append("preset"))
    return calls


def _SaveAccount(skip: int, typeID: int, stageID: int) -> None:
    with open(FileHelper.GetAccountFileLocation(), "w", encoding="utf-8") as file:
        file.write(f"[Account0]\nPresetModeSkipSelect={skip}\nPresetModeStageTypeID={typeID}\n"
                   f"PresetModeStageID={stageID}\n")
    SettingsCache.Invalidate()


@pytest.mark.parametrize(("skip", "typeID", "stageID", "expected"), [
    (0, 2, 3, "picker"), (1, 2, 3, "preset"), (1, 0, 0, "picker"),
])
def test_SkipPickerRunsThePresetStageOnceOneIsSet(ran, skip, typeID, stageID, expected):
    _SaveAccount(skip, typeID, stageID)
    MacroMenu._Find("do_everything")["menuRun"]()
    assert ran == [expected]


def test_ARemoteRunKeepsThePickerWhateverTheSkipBoxSays(ran):
    _SaveAccount(1, 2, 3)
    MacroMenu._Find("do_everything")["run"]()
    assert ran == ["picker"]
