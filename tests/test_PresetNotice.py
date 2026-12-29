"""What the card before a preset run says, from the account's settings and the calendar."""

import pytest

from automaton_commons.gui.menus import StageSelectCore
from automaton_commons.utils.config.IniFile import IniApply
from automaton_commons.utils.launch.LauncherCore import LauncherCore
from automaton_commons.utils.login.AccountSettings import AccountSettings
from automaton_commons.utils.storage.FileHelper import FileHelper
from hsr_automaton.suites import LauncherSuites as LauncherSuitesModule
from hsr_automaton.suites import PresetNotice as PresetNoticeModule
from hsr_automaton.suites.LauncherSuites import LauncherSuites
from hsr_automaton.suites.PresetNotice import PresetNotice
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase


@pytest.fixture
def cards(stageDB, monkeypatch):
    shown = []
    settings = {"AccountName": "Main", "end_screen": "1"}
    monkeypatch.setattr(AccountSettings, "Read",
                        staticmethod(lambda key, default="", account="": settings.get(key, default)))
    monkeypatch.setattr(AccountSettings, "GetActive", staticmethod(lambda: 0))
    monkeypatch.setattr(PresetNoticeModule, "StageIcon", lambda name: name)
    monkeypatch.setattr(PresetNoticeModule.Bounty, "ActiveMultipliers", classmethod(lambda cls: {"RealmOfTheStrange": 2}))
    monkeypatch.setattr(PresetNoticeModule.Reminder, "CardEvents", lambda: ())
    monkeypatch.setattr(PresetNoticeModule.RemoteRuns, "IsFollowed", lambda: False)
    monkeypatch.setattr(PresetNoticeModule.OverlayNotice, "ShowCard", shown.append)
    return shown


def test_TheCardNamesTheStageAndTheEndScreen(cards):
    PresetNotice.Show(StageType.CAVERN_OF_CORROSION, 1, True)
    card = cards[0]
    assert (card.name, card.badge, card.image) == ("Path of Gelid Wind", "x2", "Cavern-001")
    assert [(info.label, info.value) for info in card.infos] == [("Account", "Main"), ("End screen", "Events")]
    PresetNotice.Show(StageType.CALYX_GOLD, 1, True)
    assert cards[1].badge == ""


@pytest.mark.parametrize(("withEndScreen", "isFollowed"), [(False, False), (True, True)])
def test_ARunWithoutAnEndScreenDoesNotNameOne(cards, monkeypatch, withEndScreen, isFollowed):
    monkeypatch.setattr(PresetNoticeModule.RemoteRuns, "IsFollowed", lambda: isFollowed)
    PresetNotice.Show(StageType.CAVERN_OF_CORROSION, 1, withEndScreen)
    assert [info.label for info in cards[0].infos] == ["Account"]


def test_TheCardOfTheNextAccountIsReadFromItsOwnSettings(stageDB, monkeypatch):
    shown = []
    monkeypatch.setattr(StageSelectCore, "StageDatabase", type(stageDB))
    monkeypatch.setattr(StageSelectCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(PresetNoticeModule, "StageIcon", lambda name: name)
    monkeypatch.setattr(PresetNoticeModule.Reminder, "CardEvents", lambda: ())
    monkeypatch.setattr(PresetNoticeModule.OverlayNotice, "ShowCard", shown.append)
    accounts = {0: ("Main", StageType.CALYX_GOLD, "0"), 1: ("Alt", StageType.CAVERN_OF_CORROSION, "1")}
    for slot, (name, typeID, endScreen) in accounts.items():
        values = {"AccountName": name, "PresetModeStageTypeID": typeID, "PresetModeStageID": 1, "end_screen": endScreen}
        IniApply(FileHelper.GetAccountFileLocation(), {(f"Account{slot}", key): str(value) for key, value in values.items()})
    assert AccountSettings.GetActive() == 0
    with AccountSettings.ReadingAs(1):
        LauncherSuites.ShowPresetCard()
    assert shown[0].name == "Path of Gelid Wind"
    assert [info.value for info in shown[0].infos] == ["Alt", "Events"]


# An all accounts run has shown it before the login.
@pytest.mark.parametrize(("isAllAccounts", "shown"), [(False, 1), (True, 0)])
def test_ARunOnSeveralAccountsShowsNoSecondCard(stageDB, monkeypatch, isAllAccounts, shown):
    cards = []
    monkeypatch.setattr(LauncherCore, "accountVerified", isAllAccounts)
    monkeypatch.setattr(LauncherSuitesModule, "PresetStageIDs", lambda: [1, 1])
    monkeypatch.setattr(PresetNotice, "Show", lambda *args, **kwargs: cards.append(args))
    monkeypatch.setattr(LauncherSuites, "_Enter", classmethod(lambda cls: False))
    LauncherSuites.PlayGameDailiesEnergyPreset()
    assert len(cards) == shown
