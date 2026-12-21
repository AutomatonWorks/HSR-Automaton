"""The x2/x3 badges and the bounty reminder texts, both built from the downloaded event calendar."""

import json
import time

import pytest

from automaton_commons.i18n import Locale as LocaleModule
from automaton_commons.utils.calendar import Reminder as ReminderModule
from automaton_commons.utils.calendar.Reminder import Reminder
from automaton_commons.utils.storage.FileHelper import FileHelper
from hsr_automaton.i18n.Lang_en import Lang_en
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.utils.calendar.Bounty import Bounty

HOUR = 3600
DAY = 86400


def Event(eventID, startOffset, endOffset, multiplier=2):
    now = int(time.time())
    return {"id": eventID, "title": "Ignored title", "post_id": "1", "multiplier": multiplier,
            "start": {"utc": now + startOffset}, "end": {"utc": now + endOffset}}


def WriteCalendar(bounties):
    now = int(time.time())
    root = {"schema": 2, "game": "hsr", "version": "4.7", "revision": 1,
            "patch": {"start": now - (10 * DAY), "end": now + (30 * DAY)}, "upcoming": None,
            "events": [], "banners": [], "store": [], "bounties": bounties, "battlepass": []}
    with open(FileHelper.GetCalendarFileLocation(), "w", encoding="utf-8") as file:
        json.dump(root, file)


@pytest.fixture
def reminders(host, monkeypatch):
    """The reminder hosts assigned like Main.AssignHosts does."""
    monkeypatch.setattr(ReminderModule, "CONF_FILE", FileHelper.GetConfFileLocation())
    monkeypatch.setattr(ReminderModule, "BOUNTY_IDS", list(Bounty.RULES))
    monkeypatch.setattr(LocaleModule, "Lang_en", Lang_en)
    return host


def test_NoCalendarMeansNoBadges(host):
    assert Bounty.ActiveMultipliers() == {}


def test_LiveBountiesGiveTheirMultiplier(host):
    WriteCalendar([
        Event("GardenOfPlenty", -HOUR, HOUR, multiplier=3),
        Event("PlanarFissure", -(2 * HOUR), -HOUR),
        Event("AdvancedBounty", -HOUR, HOUR),
    ])
    assert Bounty.ActiveMultipliers() == {"GardenOfPlenty": 3}


def test_GardenOfPlentyBadgesBothCalyxTypesAndTheirStages(stageDB):
    WriteCalendar([Event("GardenOfPlenty", -HOUR, HOUR)])
    badges = Bounty.BadgesJson(Bounty.ActiveMultipliers())
    assert badges["types"] == {str(StageType.CALYX_GOLD): "x2", str(StageType.CALYX_CRIMSON): "x2"}
    assert all(key.split(":")[0] in badges["types"] for key in badges["stages"])
    assert f"{StageType.CALYX_GOLD}:1" in badges["stages"]


def test_ReminderListsLiveBountiesWithTheirOwnTexts(reminders):
    WriteCalendar([Event("RealmOfTheStrange", -HOUR, HOUR), Event("PlanarFissure", -HOUR, HOUR)])
    text = Reminder.CheckReminders()
    assert "Planar Fissure" in text
    assert "Realm of the Strange" in text
    assert "Ignored title" not in text
