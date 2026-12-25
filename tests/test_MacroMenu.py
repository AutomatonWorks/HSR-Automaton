"""The macro menu's preset row and what its Trailblaze Power button runs."""

import pytest

from automaton_commons.gui.menus import MacroMenuCore, StageSelectCore
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.storage.FileHelper import FileHelper
from hsr_automaton.dailies.Notices import Notice
from hsr_automaton.gui import MacroMenu as MacroMenuModule
from hsr_automaton.gui.MacroMenu import MacroMenu
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase


class _Suites:
    ran = ""

    @classmethod
    def DoDailiesEnergy(cls):
        cls.ran = "picker"

    @classmethod
    def DoDailiesEnergyPreset(cls):
        cls.ran = "preset"


@pytest.fixture
def suites(stageDB, monkeypatch):
    monkeypatch.setattr(StageSelectCore, "StageDatabase", StageDatabase)
    monkeypatch.setattr(StageSelectCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(MacroMenuModule, "_Suites", lambda: _Suites)
    _Suites.ran = ""
    return _Suites


def _SaveAccount(skip: int, typeID: int, stageID: int) -> None:
    with open(FileHelper.GetAccountFileLocation(), "w", encoding="utf-8") as file:
        file.write(f"[Account0]\nPresetModeSkipSelect={skip}\nPresetModeStageTypeID={typeID}\n"
                   f"PresetModeStageID={stageID}\n")
    SettingsCache.Invalidate()


@pytest.mark.parametrize(("skip", "typeID", "stageID", "expected"), [
    (0, 2, 3, "picker"), (1, 2, 3, "preset"), (1, 0, 0, "picker"),
])
def test_SkipPickerRunsThePresetStageOnceOneIsSet(suites, skip, typeID, stageID, expected):
    _SaveAccount(skip, typeID, stageID)
    MacroMenu._Find("do_dailies_energy")["menuRun"]()
    assert suites.ran == expected


def test_NoticesRunOnTheirOwn(host, monkeypatch):
    ran = []
    monkeypatch.setattr(Notice, "ResolveNotices", classmethod(lambda cls: ran.append(cls)))
    MacroMenu._Find("notices")["run"]()
    assert ran == [Notice]


def test_TheMenuShowsThePresetRowAndTheAccountSwitcher(host, monkeypatch):
    monkeypatch.setattr(MacroMenuCore, "configBlock", dict)
    payload = MacroMenu._Payload()
    assert payload["preset_row"] is True
    assert payload["account_switcher"] is True
