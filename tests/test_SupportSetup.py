"""The support character: picked from a list that is read by its rows, as the game showed it at 3440x1440."""

from types import SimpleNamespace

import numpy as np
import pytest

from automaton_commons.utils.login.AccountSettings import AccountSettings
from hsr_automaton.battle import BattleScreen as BattleScreenModule
from hsr_automaton.battle import SupportList as SupportListModule
from hsr_automaton.battle import SupportSetup as SupportSetupModule
from hsr_automaton.battle.BattleScreen import BattleScreen
from hsr_automaton.battle.SupportList import SupportList
from hsr_automaton.battle.SupportSetup import SupportSetup
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.reporting.Report import GlobalReport, Report

TEAM = "team"
LIST = "list"
OWN = ["A", "B", "C", "D"]
FRIENDS = ["E", "B", "F", "G", "D", "H", "I", "J", "K", "L", "M", "N"]


class _Game:
    """The team setup and its support list: `rows` are the friends' characters, `team` the own ones."""

    def __init__(self, show, size, rows=FRIENDS, team=OWN):
        self.show = show
        self.size = size
        self.rows = list(rows)
        self.savedTeam = list(team)
        self.team = list(team)
        self.support = None
        self.screen = TEAM
        self.scroll = 0
        self.log = []
        self.ms = 0
        self.deafClicks = 0
        self.isLockedClosed = False
        self.slideMs = 0
        self.openedAt = 0
        self.Draw()

    # ---- what the macro does ----
    def Click(self, target):
        self.log.append(getattr(target, "name", "row"))
        if self.deafClicks > 0:
            self.deafClicks -= 1
        elif self.screen == TEAM:
            self._ClickOnTeamSetup(target)
        elif target is SupportSetup.CONFIRM_BTN:
            self.screen = TEAM
        elif target is SupportSetup.LAST_SLOT:
            self.team[3] = None
        else:
            self._ClickRow(target)
        self.Draw()

    def _ClickOnTeamSetup(self, target):
        assert target is SupportSetup.SUPPORT_BTN, "this would start the fight or leave"
        if self.support is not None:
            self.support = None
            self.team = list(self.savedTeam)
        elif not self.isLockedClosed:
            self.screen = LIST
            self.scroll = 0
            self.openedAt = self.ms

    def _ClickRow(self, spot):
        index = (spot[1] + Offset.SUPPORT_CLICK.Get() + self.scroll - self._FirstRow()) / Offset.SUPPORT_ROW.Get()
        assert abs(index - round(index)) < 0.1
        name = self.rows[round(index)]
        if name in self.team:
            self.team[self.team.index(name)] = name
        elif None in self.team:
            self.team[self.team.index(None)] = name
        else:
            return
        self.support = name

    def Esc(self, _key):
        assert self.screen == LIST, "Esc would leave the team setup"
        self.log.append("esc")
        self.screen = TEAM
        self.support = None
        self.team = list(self.savedTeam)
        self.Draw()

    def Wheel(self, _wheel, _amount):
        height = SupportList.MENU_STRIP.Require().GetBottomRightCoords()[1] - self._FirstRow()
        end = max(((len(self.rows) - 1) * Offset.SUPPORT_ROW.Get()) + Offset.SUPPORT_MENU.Get() - height, 0)
        self.scroll = min(self.scroll + (Offset.SUPPORT_ROW.Get() * 40 // 184), end)
        self.Draw()

    def Sleep(self, ms):
        self.ms += ms
        if self.slideMs > 0:
            self.Draw()

    # ---- what it sees ----
    def IsTeamSetup(self):
        return self.screen == TEAM

    # How far below its place the list still is while it appears
    def _Slide(self):
        left = max(self.slideMs - (self.ms - self.openedAt), 0)
        return (Offset.SUPPORT_ROW.Get() * left) // (4 * max(self.slideMs, 1))

    @staticmethod
    def _FirstRow():
        return SupportList.FIRST_ROW.Require().GetCoords()[1]

    def Draw(self):
        pixels = np.zeros((self.size[1], self.size[0], 4), np.uint8)
        self.show(pixels)
        if self.screen == TEAM:
            return
        strip = SupportList.MENU_STRIP.Require()
        left, top = strip.GetTopLeftCoords()
        right, bottom = strip.GetBottomRightCoords()
        menu, swap = Offset.SUPPORT_MENU.Get(), Offset.SUPPORT_SWAP_SIZE.Get()
        swapLeft = SupportList.SWAP_LEFT.Require().GetCoords()[0]
        for index, name in enumerate(self.rows):
            middle = self._FirstRow() + (index * Offset.SUPPORT_ROW.Get()) - self.scroll + self._Slide()
            portraitTop = middle - Offset.SUPPORT_SWAP_TOP.Get()
            portraitEnd = min(portraitTop + (Offset.SUPPORT_ROW.Get() * 9 // 10), bottom)
            pixels[max(portraitTop, top):max(portraitEnd, top), swapLeft:left - 9, :3] = (sum(name.encode()) * 97) % 180
            pixels[max(middle - (menu // 2), top):max(min(middle - (menu // 2) + menu, bottom), top), left - 9:right + 9, :3] = 250
            if (name in self.team) and (name != self.support):
                swapTop = middle - Offset.SUPPORT_SWAP_TOP.Get()
                pixels[max(swapTop, top):max(min(swapTop + swap, bottom), top), swapLeft:swapLeft + swap, :3] = SupportList.SWAP_COLOR


@pytest.fixture
def play(gameScreen, monkeypatch):
    """play(mode, number, **game) runs the pick on a fake game and returns that game."""

    def Play(mode, number=1, prepare=lambda game: None, size=(3440, 1440), **options):
        game = _Game(gameScreen, size, **options)
        prepare(game)
        game.Draw()
        for module in (SupportSetupModule, SupportListModule, BattleScreenModule):
            monkeypatch.setattr(module, "Sleep", game.Sleep)
            monkeypatch.setattr(module, "TickCount", lambda: game.ms)
        monkeypatch.setattr(SupportSetupModule, "Click", game.Click)
        monkeypatch.setattr(SupportSetupModule, "SendKey", game.Esc)
        monkeypatch.setattr(SupportSetupModule.StatusOverlay, "Step", lambda *args: None)
        monkeypatch.setattr(SupportListModule, "MouseMove", lambda *args: None)
        monkeypatch.setattr(SupportListModule, "MouseWheel", game.Wheel)
        monkeypatch.setattr(BattleScreen, "MouseAway", classmethod(lambda cls: None))
        monkeypatch.setattr(BattleScreenModule, "KeepPicture", lambda name: "picture.png")
        for marker, isShown in (("TAB_TEXT", lambda: game.screen == LIST),
                                ("DETAILS_TEXT", lambda: (game.screen == LIST) and (game.support is not None)),
                                ("DISMISS_TEXT", lambda: (game.screen == TEAM) and (game.support is not None))):
            monkeypatch.setattr(SupportSetup, marker, SimpleNamespace(IsOnScreen=isShown))
        monkeypatch.setattr(type(SupportSetup.SUPPORT_BTN), "Wait", _Wait(game))
        AccountSettings.Write(mode, SupportSetup.MODE_KEY)
        AccountSettings.Write(number, SupportSetup.NUMBER_KEY)
        GlobalReport.Clear()
        SupportSetup.Pick(game.IsTeamSetup, None not in game.team)
        return game

    yield Play
    GlobalReport.Clear()


# The colour on the fake screen, without the real clock
def _Wait(game):
    def Wait(pixelDef, timeout, variation=0, *_args):
        if (game.screen == LIST) == (pixelDef is SupportSetup.SUPPORT_BTN):
            return False
        return game.support is None if (pixelDef is SupportSetup.SUPPORT_BTN) else game.support is not None

    return Wait


def test_NoneTouchesNothing(play):
    game = play(SupportSetup.NONE)
    assert (game.log, game.team) == ([], OWN)
    assert not GlobalReport.isSupportMissing


def test_ReplaceOwnTakesTheFirstCharacterOfTheTeam(play):
    game = play(SupportSetup.REPLACE_OWN)
    assert (game.support, game.team, game.screen) == ("B", OWN, TEAM)
    assert "SupportSetup.LAST_SLOT" not in game.log


def test_ReplaceOwnScrollsToIt(play):
    game = play(SupportSetup.REPLACE_OWN, team=["A", "W", "X", "M"])
    assert (game.support, game.screen) == ("M", TEAM)


# Big steps must not skip a row, wherever it is in the list, nor stop before the last one
@pytest.mark.parametrize("size", [(3440, 1440), (1920, 1080)])
@pytest.mark.parametrize("length", [6, 17])
def test_ReplaceOwnFindsEveryRow(play, length, size):
    rows = [f"R{number}" for number in range(length)]
    for name in rows:
        game = play(SupportSetup.REPLACE_OWN, rows=rows, team=["W", "X", "Y", name], size=size)
        assert (game.support, game.screen) == (name, TEAM)


@pytest.mark.parametrize("number, size", [
    (1, (1920, 1080)), (4, (2560, 1440)), (7, (2560, 1080)), (9, (3440, 1440)),
])
def test_ANumberTakesTheLastSlot(play, number, size):
    game = play(SupportSetup.NUMBER, number, size=size)
    assert game.support == FRIENDS[number - 1]
    assert game.team == ["A", "B", "C", FRIENDS[number - 1]]
    assert game.log == ["SupportSetup.SUPPORT_BTN", "SupportSetup.LAST_SLOT", "row", "SupportSetup.CONFIRM_BTN"]
    assert not GlobalReport.isSupportMissing


# In the game number 3 was looked for before the rows were in their places, and nobody was found
@pytest.mark.parametrize("number", [1, 3, 9])
def test_TheListIsReadOnceItStandsStill(play, number):
    game = play(SupportSetup.NUMBER, number, prepare=lambda game: setattr(game, "slideMs", 600))
    assert game.support == FRIENDS[number - 1]
    assert not GlobalReport.isSupportMissing


# Emptying the last slot first would leave three characters
@pytest.mark.parametrize("number", [2, 5])
def test_ANumberOfATeamMemberReplacesItInItsSlot(play, number):
    game = play(SupportSetup.NUMBER, number)
    assert (game.support, game.team) == (FRIENDS[number - 1], OWN)
    assert "SupportSetup.LAST_SLOT" not in game.log


def test_AnEmptySlotIsFilledWithoutRemovingAnyone(play):
    game = play(SupportSetup.NUMBER, 1, team=["A", None, "C", "D"])
    assert game.team == ["A", "E", "C", "D"]
    assert "SupportSetup.LAST_SLOT" not in game.log


@pytest.mark.parametrize(("mode", "options"), [
    (SupportSetup.NUMBER, {"rows": FRIENDS[:8]}),
    (SupportSetup.NUMBER, {"rows": FRIENDS[:3]}),
    (SupportSetup.NUMBER, {"rows": []}),
    (SupportSetup.REPLACE_OWN, {"team": ["W", "X", "Y", "Z"]}),
])
def test_WithoutAMatchTheOwnTeamFights(play, mode, options):
    game = play(mode, 9, **options)
    assert (game.support, game.team, game.screen) == (None, options.get("team", OWN), TEAM)
    assert game.log[-1] == "esc"
    assert GlobalReport.isSupportMissing


def test_ALostClickOnTheButtonIsRepeated(play):
    game = play(SupportSetup.REPLACE_OWN, prepare=lambda game: setattr(game, "deafClicks", 1))
    assert game.support == "B"


def test_AListThatNeverOpensIsReported(play):
    game = play(SupportSetup.NUMBER, prepare=lambda game: setattr(game, "isLockedClosed", True))
    assert (game.support, game.team) == (None, OWN)
    assert GlobalReport.isSupportMissing


# The button is Dismiss Support then
def test_ASupportAlreadyInTheTeamStays(play):
    game = play(SupportSetup.NUMBER, 3, prepare=lambda game: setattr(game, "support", "B"))
    assert (game.support, game.log) == ("B", [])


@pytest.mark.parametrize(("mode", "number", "text"), [(0, 3, ""), (1, 3, "Replace own"), (2, 3, "Number 3"), (2, 12, "Number 1")])
def test_TheConfirmWindowNamesTheSupport(host, mode, number, text):
    AccountSettings.Write(mode, SupportSetup.MODE_KEY)
    AccountSettings.Write(number, SupportSetup.NUMBER_KEY)
    assert SupportSetup.Describe() == text


def test_TheReportSaysThatNobodyWasPicked():
    report = Report()
    report.MissSupport()
    report.AddCombatRun(24, 0)
    assert report.combatEntry["detail"] == "1 run, 24 attempts, without a support character"
    report.Clear()
    report.AddCombatRun(24, 0)
    assert report.combatEntry["detail"] == "1 run, 24 attempts"
