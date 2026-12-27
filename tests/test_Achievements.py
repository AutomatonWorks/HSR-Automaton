"""The achievements: opened by their red mark in the phone, claimed through both reward windows."""

import pytest
from test_PhoneVisit import Achievements, _Report, phone  # noqa: F401

from automaton_commons.utils.macros.DryRun import DryRun
from hsr_automaton import Main
from hsr_automaton.gui import GameConf
from hsr_automaton.gui.MacroMenu import MacroMenu
from hsr_automaton.ui_navigation.Game import Game

DONE = [("Achievements", "done", "")]
NOTHING = [("Achievements", "nothing", "nothing to claim")]
NO_REWARDS_SHOWN = [("Achievements", "failed", "its rewards did not show up")]


@pytest.mark.parametrize("leaveMenus", [True, False])
def test_MarkedAchievementsAreClaimed(phone, leaveMenus):  # noqa: F811
    phone.marks = {Game.Phone.ACHIEVEMENTS_EX}
    Achievements.ClaimAchievements(leaveMenus)
    assert phone.claimed == [Achievements.CLAIM_ALL]
    assert phone.closed == [Achievements.CONFIRM, Game.REWARDS_SCREEN]
    assert _Report() == DONE
    assert phone.screen is (Game.UI.CHARA_ICON if leaveMenus else Game.Phone.THREE_POINTS_ICON)


def test_WithoutTheirMarkTheyStayClosed(phone):  # noqa: F811
    Achievements.ClaimAchievements()
    assert phone.claimed == []
    assert _Report() == NOTHING
    assert phone.screen is Game.UI.CHARA_ICON


def test_AnotherWindowIsNotReportedAsAClaim(phone, monkeypatch):  # noqa: F811
    phone.marks = {Game.Phone.ACHIEVEMENTS_EX}
    monkeypatch.setattr(Achievements.REWARD_MARKER, "IsOnScreen", lambda: False)
    Achievements.ClaimAchievements()
    assert phone.closed == []
    assert _Report() == NO_REWARDS_SHOWN
    assert phone.screen is Game.UI.CHARA_ICON


def test_ADryRunClaimsNothing(phone, monkeypatch):  # noqa: F811
    phone.marks = {Game.Phone.ACHIEVEMENTS_EX}
    monkeypatch.setattr(DryRun, "active", True)
    monkeypatch.setattr(DryRun, "skipped", [])
    Achievements.ClaimAchievements()
    assert phone.claimed == []
    assert [record["what"] for record in DryRun.skipped] == ["achievements"]


def test_TheHotkeyAndTheMenuButtonRunIt(host, monkeypatch):
    ran = []
    monkeypatch.setattr(Main.StatusOverlay, "RunMacro", lambda label, fn: fn())
    monkeypatch.setattr(Achievements, "ClaimAchievements", lambda: ran.append("achievements"))
    hotkey = next(entry for entry in Main.HotkeyDefs() if entry["name"] == "AchievementsHK")
    hotkey["func"]()
    MacroMenu._Find("achievements")["run"]()
    assert ran == ["achievements", "achievements"]
    assert hotkey["default"] == GameConf.CONF.Default("HotkeySettings", "AchievementsHK")
