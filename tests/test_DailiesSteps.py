"""Notices and achievements can be left out of the dailies, per account."""

import pytest
from test_PhoneVisit import SUPPORT_MARKS, WINDOWS, _Report, phone  # noqa: F401

from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.storage.FileHelper import FileHelper
from hsr_automaton.dailies.Achievements import Achievements
from hsr_automaton.dailies.Notices import Notice
from hsr_automaton.gui import ConfigPayload
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.ui_navigation.Game import Game


def _SaveAccount(**settings) -> None:
    lines = "".join(f"{key}={value}\n" for key, value in settings.items())
    with open(FileHelper.GetAccountFileLocation(), "w", encoding="utf-8") as file:
        file.write("[Account0]\n" + lines)
    SettingsCache.Invalidate()


@pytest.mark.parametrize(("notices", "achievements"), [(1, 1), (0, 1), (1, 0), (0, 0)])
def test_OnlyTheEnabledPartsRunAndThePhoneIsClosed(phone, notices, achievements):  # noqa: F811
    _SaveAccount(NoticesInDailies=notices, AchievementsInDailies=achievements)
    phone.marks = set(WINDOWS) | set(SUPPORT_MARKS)
    MacroSuites._ClaimPhoneAndTraining()
    assert (Notice.NOTICES_TAB in phone.claimed) is bool(notices)
    assert (Achievements.CLAIM_ALL in phone.claimed) is bool(achievements)
    names = [name for name, _status, _detail in _Report()]
    assert ("Notices" in names) is bool(notices)
    assert ("Achievements" in names) is bool(achievements)
    assert phone.opened == 1
    assert phone.screen is Game.UI.CHARA_ICON


def test_AnAccountThatNeverChoseRunsNeither(phone):  # noqa: F811
    _SaveAccount()
    phone.marks = set(WINDOWS) | set(SUPPORT_MARKS)
    MacroSuites._ClaimPhoneAndTraining()
    assert not {"Notices", "Achievements"} & {name for name, _status, _detail in _Report()}


def test_TheSingleMacrosRunAnyway(phone):  # noqa: F811
    _SaveAccount(NoticesInDailies=0, AchievementsInDailies=0)
    phone.marks = {Game.Phone.NOTICE_EX, Game.Phone.ACHIEVEMENTS_EX}
    Achievements.ClaimAchievements()
    Notice.ResolveNotices()
    assert phone.claimed == [Achievements.CLAIM_ALL, Notice.NOTICES_TAB, Notice.NEWS_TAB]


def test_TheMacroMenuGetsBothPartsSwitchedOff(host):
    assert ConfigPayload._DailiesParts() == [
        {"key": "NoticesInDailies", "label": "Notices", "default": 0},
        {"key": "AchievementsInDailies", "label": "Achievements", "default": 0},
    ]
