"""What the card before a preset run says, from the account's settings and the calendar."""

import pytest

from automaton_commons.utils.login.AccountSettings import AccountSettings
from hsr_automaton.suites import PresetNotice as PresetNoticeModule
from hsr_automaton.suites.PresetNotice import PresetNotice
from hsr_automaton.types.StageTypeDatabase import StageType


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
