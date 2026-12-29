"""A team with an empty slot starts no fight, and the rest of the run goes on."""

import numpy as np
import pytest

from automaton_commons.utils.login.AccountSettings import AccountSettings
from automaton_commons.utils.macros.DryRun import DryRun
from hsr_automaton.battle import Battle as BattleModule
from hsr_automaton.battle import TeamSlots as TeamSlotsModule
from hsr_automaton.battle.Battle import Battle
from hsr_automaton.battle.TeamSetup import TeamSetup
from hsr_automaton.battle.TeamSlots import TeamIncomplete, TeamSlots
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.reporting.Report import Report

SIZES = [(3440, 1440), (2560, 1440), (2560, 1080), (1920, 1080)]
SKY = (70, 40, 35)
GREY = (185, 184, 183)


@pytest.fixture(params=SIZES, ids=lambda size: f"{size[0]}x{size[1]}")
def team(request, gameScreen):
    """Draws the sky with a plus in the empty slots."""
    width, height = request.param

    def Draw(empty=(), sky=SKY, plus=GREY):
        pixels = np.zeros((height, width, 4), np.uint8)
        pixels[:, :, :3] = sky
        gameScreen(pixels)
        arm = Offset.TEAM_PLUS_ARM.Get()
        for index in empty:
            x, y = TeamSlots.SLOTS[index].Require().GetCoords()
            for side in (-1, 1):
                start, end = sorted((side * (arm // 2), side * (arm * 3 // 2)))
                pixels[y - 3:y + 4, x + start:x + end, :3] = plus
                pixels[y + start:y + end, x - 3:x + 4, :3] = plus

    return Draw


@pytest.mark.parametrize("empty", [(), (3,), (0, 2), (0, 1, 2, 3)])
def test_EveryPlusIsAnEmptySlot(team, empty):
    team(empty)
    assert TeamSlots.CountEmpty() == len(empty)


# A white dress, the clouds, or a coloured weapon in the same place
@pytest.mark.parametrize(("sky", "plus"), [(GREY, GREY), ((250, 250, 250), (250, 250, 250)), (SKY, (60, 60, 200)),
                                           (SKY, (255, 255, 255))])
def test_ACharacterIsNoPlus(team, sky, plus):
    team((0, 1, 2, 3), sky, plus)
    assert TeamSlots.CountEmpty() == 0


def _Counts(monkeypatch, counts):
    left = list(counts)
    monkeypatch.setattr(TeamSlots, "CountEmpty", classmethod(lambda cls: left.pop(0) if (len(left) > 1) else left[0]))
    monkeypatch.setattr(TeamSlotsModule, "Sleep", lambda ms: None)


def test_SlotsAreCountedOnceTheTeamStandsStill(host, monkeypatch):
    _Counts(monkeypatch, [4, 2, 0, 0])
    assert TeamSlots.WaitForCount() == 0


@pytest.fixture
def start(host, monkeypatch):
    """start(slots, afterPick, mode) runs Battle.Start and returns what it did."""
    def Run(slots, afterPick=None, mode=BattleModule.SupportSetup.NUMBER):
        steps = []
        counts = iter([slots, slots if (afterPick is None) else afterPick])
        monkeypatch.setattr(BattleModule, "Click", lambda button: None)
        monkeypatch.setattr(BattleModule, "Sleep", lambda ms: None)
        monkeypatch.setattr(BattleModule.StatusOverlay, "Step", lambda *args: None)
        monkeypatch.setattr(BattleModule.BattleScreen, "MouseAway", classmethod(lambda cls: None))
        monkeypatch.setattr(BattleModule.BattleScreen, "Press", classmethod(lambda cls, button: steps.append("fight")))
        monkeypatch.setattr(BattleModule.SupportSetup, "Pick", classmethod(lambda cls, isTeamSetup, isTeamFull: steps.append("support")))
        monkeypatch.setattr(Battle, "_WaitForTeamSetup", classmethod(lambda cls: True))
        monkeypatch.setattr(TeamSetup, "Select", classmethod(lambda cls: None))
        monkeypatch.setattr(TeamSlots, "WaitForCount", classmethod(lambda cls: next(counts)))
        monkeypatch.setattr(DryRun, "active", False)
        AccountSettings.Write(8, TeamSetup.KEY)
        AccountSettings.Write(mode, BattleModule.SupportSetup.MODE_KEY)
        problem = ""
        try:
            Battle.Start()
        except TeamIncomplete as incomplete:
            problem = str(incomplete)
        return steps, problem

    return Run


def test_AFullTeamFights(start):
    assert start(0) == (["support", "fight"], "")


def test_WithoutASupportOnlyAFullTeamFights(start):
    assert start(0, mode=0) == (["fight"], "")
    assert start(1, mode=0) == ([], "no fight started, team 8 lacks 1 character")


# A swap icon that was not seen: the last slot is emptied and the support takes another one
def test_AFullTeamThatLostACharacterToThePickDoesNotFight(start):
    assert start(0, 1) == (["support"], "no fight started, team 8 lacks 1 character")


def test_ASupportFillsTheOnlyEmptySlot(start):
    assert start(1, 0) == (["support", "fight"], "")


def test_ATeamThatStaysIncompleteDoesNotFight(start):
    assert start(1, 1) == (["support"], "no fight started, team 8 lacks 1 character")


@pytest.mark.parametrize("slots", [2, 4])
def test_MoreThanOneEmptySlotNeedsNoSupport(start, slots):
    assert start(slots) == ([], f"no fight started, team 8 lacks {slots} characters")


# No Start Challenge there, but it is the team setup: the wanted team may be another one
def test_AnEmptyTeamIsATeamSetup(host, monkeypatch):
    monkeypatch.setattr(type(Battle.START_CHALLENGE_BTN), "Wait", lambda *args: True)
    monkeypatch.setattr(type(Battle.START_CHALLENGE_TEXT), "IsOnScreen", lambda self: False)
    _Counts(monkeypatch, [4])
    assert Battle._WaitForTeamSetup()


def test_AnUnreadTeamIsNamedWithoutItsNumber():
    assert Report.TeamLacks(None, 2) == "no fight started, the team lacks 2 characters"


def test_FightsBeforeItStayInTheReport():
    report = Report()
    report.AddCombatRun(24, 240)
    report.SkipCombat("no fight started, team 8 lacks 1 character")
    assert (report.combatEntry["status"], report.combatEntry["detail"]) == (
        "failed", "1 run, 24 attempts, 240 Trailblaze Power, no fight started, team 8 lacks 1 character")
