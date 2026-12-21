"""Pytest bootstrap for the HSR tests: Qt headless, game registered."""

import os

# Qt needs no display this way
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

import hsr_automaton  # noqa: E402,F401
from automaton_gui.preview.Testing import destroyLeftoverWindows, fakeDpapiOffWindows, pytest_sessionfinish, qapp


@pytest.fixture
def host(tmp_path, monkeypatch):
    """The HSR constants assigned like Main.AssignHosts does, the data folder in tmp_path and the log silenced."""
    from automaton_commons import LibCommon
    from automaton_commons.i18n import Locale as LocaleModule
    from automaton_commons.utils.config import IniValidator as IniValidatorModule
    from automaton_commons.utils.config.SettingsCache import SettingsCache
    from automaton_commons.utils.diagnostics import DevMode
    from automaton_commons.utils.diagnostics.Logger import Logger
    from automaton_commons.utils.storage import FileHelper as FileHelperModule
    from automaton_commons.utils.storage.FileHelper import FileHelper
    from hsr_automaton import Constants
    from hsr_automaton.i18n.Lang_en import Lang_en
    from hsr_automaton.utils.calendar.ResetRules import ResetRules

    monkeypatch.setattr(LocaleModule, "Lang_en", Lang_en)
    monkeypatch.setattr(FileHelperModule, "App", Constants.App)
    monkeypatch.setattr(FileHelperModule, "Ini", Constants.Ini)
    monkeypatch.setattr(LibCommon, "ResetRules", ResetRules)
    monkeypatch.setattr(IniValidatorModule, "ResetRules", ResetRules)
    monkeypatch.setattr(FileHelper, "dataDir", str(tmp_path))
    monkeypatch.setattr(FileHelper, "logDir", str(tmp_path / ".logs"))
    monkeypatch.setattr(DevMode, "CONF_FILE", FileHelper.GetConfFileLocation())
    monkeypatch.setattr(Logger, "Log", classmethod(lambda cls, message, level=None: None))
    SettingsCache.Invalidate()
    yield tmp_path
    SettingsCache.Invalidate()


@pytest.fixture
def stageDB(host, monkeypatch):
    """A fresh StageDatabase wired to the HSR stage types, reading the accounts file in tmp_path."""
    from automaton_commons.types import StageDatabaseCore
    from hsr_automaton.types.StageDatabase import StageDatabase
    from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase

    monkeypatch.setattr(StageDatabaseCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(StageDatabase, "_instance", None)
    return StageDatabase.GetInstance()
