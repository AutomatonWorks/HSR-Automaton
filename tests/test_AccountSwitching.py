"""The account switcher's wiring: all of it follows App.accountSwitching."""

import os

import pytest

import hsr_automaton
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.screen import ImageLoader
from automaton_commons.utils.storage.FileHelper import FileHelper
from automaton_gui.runtime import Game as game_conf
from automaton_gui.screens.settings.schema.ConfCommon import KeybindsEditor
from hsr_automaton import Main
from hsr_automaton.Constants import App
from hsr_automaton.gui.AccountDetails import AccountDetails

SWITCHING_KEYS = {"ExitGameHK", "RelogHK", "AccountSelectorHK", *[f"Account{n}HK" for n in range(10)]}


def _HotkeyDefaults() -> dict:
    return {hotkey["name"]: hotkey["default"] for hotkey in Main.HotkeyDefs()}


@pytest.mark.parametrize("isOn", [False, True])
def test_TheHotkeysAndTheirSettingsFollowTheSwitch(qapp, tmp_path, monkeypatch, isOn):
    monkeypatch.setattr(App, "accountSwitching", isOn)
    editor = KeybindsEditor(tmp_path / "k.conf")
    expected = SWITCHING_KEYS if isOn else set()
    assert SWITCHING_KEYS & set(_HotkeyDefaults()) == expected
    assert {key for key in SWITCHING_KEYS if f"HotkeySettings.{key}" in editor._controls} == expected


def test_TheHotkeyDefaultsMatchTheConf(monkeypatch):
    monkeypatch.setattr(App, "accountSwitching", True)
    defaults = _HotkeyDefaults()
    for key in SWITCHING_KEYS:
        assert defaults[key] == game_conf.CONF.Default("HotkeySettings", key)


def test_TheSelectorShowsEachAccountsPresetStage(stageDB, monkeypatch):
    monkeypatch.setattr(ImageLoader, "IMAGE_DIR", os.path.join(os.path.dirname(hsr_automaton.__file__), ".img"))
    with open(FileHelper.GetAccountFileLocation(), "w", encoding="utf-8") as file:
        file.write("[Account0]\nPresetModeStageTypeID=2\nPresetModeStageID=3\n[Account1]\nmail=a\n"
                   "[Account2]\nPresetModeStageTypeID=2\nPresetModeStageID=999\n")
    SettingsCache.Invalidate()
    details = AccountDetails(0)
    assert details["caption"] == ["Calyx (Golden)", "Bud of Memories (Outlying Snow Plains)"]
    assert os.path.exists(details["image"])
    assert AccountDetails(1) is None
    assert AccountDetails(2) is None
