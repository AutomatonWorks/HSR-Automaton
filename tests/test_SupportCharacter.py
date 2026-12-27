"""The support reward: every step on the way to it is gated by its red mark."""

import pytest
from test_PhoneVisit import SUPPORT_MARKS, SupportCharacter, _Report, phone  # noqa: F401

from automaton_commons.utils.macros.DryRun import DryRun
from hsr_automaton import Main
from hsr_automaton.gui import GameConf
from hsr_automaton.gui.MacroMenu import MacroMenu
from hsr_automaton.ui_navigation.Game import Game

DONE = [("Support rewards", "done", "")]
NOTHING = [("Support rewards", "nothing", "nothing to claim")]
NO_REWARDS_SHOWN = [("Support rewards", "failed", "its rewards did not show up")]


@pytest.mark.parametrize("leaveMenus", [True, False])
def test_AMarkedGiftIsClaimed(phone, leaveMenus):  # noqa: F811
    phone.marks = set(SUPPORT_MARKS)
    SupportCharacter.ClaimRewards(leaveMenus)
    assert phone.claimed == [SupportCharacter.GIFT]
    assert _Report() == DONE
    assert phone.screen is (Game.UI.CHARA_ICON if leaveMenus else Game.Phone.THREE_POINTS_ICON)


@pytest.mark.parametrize("missing", list(SUPPORT_MARKS), ids=lambda pixel: pixel.name)
def test_AMissingMarkAnywhereClaimsNothing(phone, missing):  # noqa: F811
    phone.marks = set(SUPPORT_MARKS) - {missing}
    SupportCharacter.ClaimRewards()
    assert phone.claimed == []
    assert _Report() == NOTHING
    assert phone.screen is Game.UI.CHARA_ICON


def test_AnotherWindowIsNotReportedAsAReward(phone, monkeypatch):  # noqa: F811
    phone.marks = set(SUPPORT_MARKS)
    monkeypatch.setattr(SupportCharacter.REWARD_MARKER, "IsOnScreen", lambda: False)
    SupportCharacter.ClaimRewards()
    assert _Report() == NO_REWARDS_SHOWN
    assert phone.screen is Game.UI.CHARA_ICON


def test_ADryRunLeavesTheGift(phone, monkeypatch):  # noqa: F811
    phone.marks = set(SUPPORT_MARKS)
    monkeypatch.setattr(DryRun, "active", True)
    monkeypatch.setattr(DryRun, "skipped", [])
    SupportCharacter.ClaimRewards()
    assert phone.claimed == []
    assert [record["what"] for record in DryRun.skipped] == ["support rewards"]


def test_TheHotkeyAndTheMenuButtonRunIt(host, monkeypatch):
    ran = []
    monkeypatch.setattr(Main.StatusOverlay, "RunMacro", lambda label, fn: fn())
    monkeypatch.setattr(SupportCharacter, "ClaimRewards", lambda: ran.append("support"))
    hotkey = next(entry for entry in Main.HotkeyDefs() if entry["name"] == "SupportCharacterHK")
    hotkey["func"]()
    MacroMenu._Find("support_rewards")["run"]()
    assert ran == ["support", "support"]
    assert hotkey["default"] == GameConf.CONF.Default("HotkeySettings", "SupportCharacterHK")
