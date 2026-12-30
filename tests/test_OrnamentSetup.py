"""Ornament Extraction: the lineup and the support of the settings, picked in the panel on the stage screen."""

import numpy as np
import pytest

from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.login.AccountSettings import AccountSettings
from automaton_commons.utils.macros.DryRun import DryRun, DryRunEnd
from hsr_automaton.battle import BattleScreen as BattleScreenModule
from hsr_automaton.battle import LineupList as LineupListModule
from hsr_automaton.battle import OrnamentSetup as OrnamentSetupModule
from hsr_automaton.battle import SupportList as SupportListModule
from hsr_automaton.battle import SupportSetup as SupportSetupModule
from hsr_automaton.battle.BattleScreen import BattleScreen
from hsr_automaton.battle.LineupList import LineupList
from hsr_automaton.battle.OrnamentSetup import OrnamentPanel, OrnamentSetup, OrnamentSupport, OrnamentTeam
from hsr_automaton.battle.SupportList import SupportList
from hsr_automaton.battle.TeamSlots import TeamIncomplete
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.reporting.Report import GlobalReport

STAGE, CATALOG, PRESET, SUPPORT = "stage", "catalog", "preset", "support"
FIRST = ["A", "B", "C", "D"]
# measured at 3440x1440: from card to card, one notch, the empty space below the last card
CARD_PITCH, NOTCH, LIST_END = 275.25, 40, 1300


class _Game:
    """The stage screen and its panel as the game behaved: Esc keeps everything, a lineup click throws a support out."""

    def __init__(self, show, size, team, rows, lineup, lineupCount):
        self.show = show
        self.size = size
        self.team = list(team)
        self.lineup = list(lineup)
        self.lineups = [self.lineup] + [[f"{number}{slot}" for slot in "abcd"] for number in range(2, lineupCount + 1)]
        self.enabled = None
        self.scrolled = 0
        self.lostScrolls = 0
        self.framed = None
        self.isOtherPath = False
        self.isMessageShown = False
        self.rows = rows
        self.support = None
        self.screen = STAGE
        self.log = []
        self.ms = 0
        self.deafClicks = 0
        self.isRowDead = False
        self.Draw()

    def Click(self, target):
        name = getattr(target, "name", "row")
        self.log.append(name.split(".")[-1])
        assert target is not OrnamentSetup.START_BTN
        if self.deafClicks > 0:
            self.deafClicks -= 1
            return
        if target in OrnamentTeam.SLOTS:
            self._ClickSlot(OrnamentTeam.SLOTS.index(target))
        elif target is OrnamentPanel.PRESET_TAB:
            assert self.screen in (CATALOG, PRESET)
            self.screen, self.scrolled = PRESET, 0
        elif target is OrnamentSupport.SUPPORT_BTN:
            assert self.support is None, "this would dismiss the support"
            self.screen = SUPPORT
        elif self.screen == PRESET:
            self._ClickLineup(target)
        else:
            self._ClickRow(target)
        self.Draw()

    def _ClickLineup(self, spot):
        for index, lineup in enumerate(self.lineups):
            if self._CardTop(index) <= spot[1] < (self._CardTop(index) + Offset.LINEUP_CARD.Get()):
                self.enabled = None if self.isOtherPath else index
                self.isMessageShown = (self.team == lineup) and (self.support is None)
                self.team, self.support = list(lineup), None

    def _Scaled(self, value):
        return round(value * self.size[1] / 1440)

    def _CardTop(self, index):
        first = LineupList.FIRST_LINEUP.Require().GetCoords()[1] - Offset.LINEUP_NAME.Get()
        return first + self._Scaled((index * CARD_PITCH) - self.scrolled)

    def Wheel(self, _direction, notches):
        if self.lostScrolls > 0:
            self.lostScrolls -= 1
        elif self.screen == PRESET:
            listEnd = 173 + ((len(self.lineups) - 1) * CARD_PITCH) + 256
            self.scrolled = min(self.scrolled + (notches * NOTCH), max(0, listEnd - LIST_END))
        self.Draw()

    def _ClickSlot(self, slot):
        if self.screen == SUPPORT:
            self.team[slot] = None
        elif self.screen == STAGE:
            self.screen = CATALOG

    def _ClickRow(self, spot):
        assert self.screen == SUPPORT
        first = SupportList.FIRST_ROW.Require().GetCoords()[1]
        name = self.rows[round((spot[1] + Offset.SUPPORT_CLICK.Get() - first) / Offset.SUPPORT_ROW.Get())]
        if self.isRowDead or ((name not in self.team) and (None not in self.team)):
            return
        self.support = self.team.index(name if (name in self.team) else None)
        self.team[self.support] = name

    def Esc(self, _key):
        assert self.screen != STAGE, "Esc would leave the stage"
        self.log.append("esc")
        self.screen = STAGE
        self.Draw()

    def Sleep(self, ms):
        self.ms += ms

    def Draw(self):
        self.pixels = np.full((self.size[1], self.size[0], 4), 13, np.uint8)
        self._Light(OrnamentPanel.STAGE_X if (self.screen == STAGE) else OrnamentPanel.BACK)
        if self.screen in (CATALOG, PRESET):
            self._Light(OrnamentPanel.CATALOG_TAB if (self.screen == CATALOG) else OrnamentPanel.PRESET_TAB)
        if self.screen == PRESET:
            self._DrawLineups()
            if self.isMessageShown:
                left, top = LineupList.MESSAGE.Require().GetTopLeftCoords()
                right, bottom = LineupList.MESSAGE.Require().GetBottomRightCoords()
                self.pixels[top - 2:bottom + 2, left - 200:right + 2, :3] = 6
        if self.support is not None:
            self._Light(OrnamentSupport.TAGS[self.support])
        elif self.screen != SUPPORT:
            self._Light(OrnamentSupport.SUPPORT_BTN)
        for slot, name in zip(OrnamentTeam.SLOTS, self.team):
            x, y = slot.Require().GetCoords()
            if name is None:
                self.pixels[y - 5:y + 6, x - 5:x + 6, :3] = 233
            else:
                # a white-haired character: as bright as the icon, but not beside it only
                self.pixels[y - 30:y + 31, x - 30:x + 31, :3] = 233
                # what tells one character from another
                self.pixels[y + 2:y + 31, x - 30:x + 31, :3] = (sum(name.encode()) * 97) % 180
        if self.screen == SUPPORT:
            self._DrawRows()
        self.show(self.pixels)

    def _Light(self, pixelDef):
        found = pixelDef.Require()
        x, y = found.GetCoords()
        color = int(pixelDef.Require().color, 16)
        self.pixels[y, x, :3] = (color & 255, (color >> 8) & 255, color >> 16)

    def _DrawLineups(self):
        _, top = LineupList.CARD_STRIP.Require().GetTopLeftCoords()
        bottom = LineupList.CARD_STRIP.Require().GetBottomRightCoords()[1]
        enabledX = LineupList.ENABLED.Require().GetCoords()[0]
        for index in range(len(self.lineups)):
            card = self._CardTop(index)
            start, end = max(card, top), min(card + Offset.LINEUP_CARD.Get(), bottom)
            if start >= end:
                continue
            isEnabled = (index == self.enabled) and (self.support is None)
            # the enabled one is as dark as the page
            self.pixels[start:end, self._Scaled(51):self._Scaled(742), :3] = 14 if isEnabled else 35
            if index == self.framed:
                frame = self._Scaled(5)
                self.pixels[max(card - frame, top):min(end + frame, bottom), self._Scaled(48):self._Scaled(745), :3] = 60
            name = card + Offset.LINEUP_NAME.Get()
            if isEnabled and (start <= name < end):
                self.pixels[name, enabledX, :3] = (0x43, 0x78, 0x99)

    def _DrawRows(self):
        left = SupportList.MENU_STRIP.Require().GetTopLeftCoords()[0]
        right = SupportList.MENU_STRIP.Require().GetBottomRightCoords()[0]
        swapLeft = SupportList.SWAP_LEFT.Require().GetCoords()[0]
        half, size = Offset.SUPPORT_MENU.Get() // 2, Offset.SUPPORT_SWAP_SIZE.Get()
        for index, name in enumerate(self.rows):
            middle = SupportList.FIRST_ROW.Require().GetCoords()[1] + (index * Offset.SUPPORT_ROW.Get())
            self.pixels[middle - half:middle + half + 1, left:right, :3] = 250
            if name in self.team:
                top = middle - Offset.SUPPORT_SWAP_TOP.Get()
                self.pixels[top:top + size, swapLeft:swapLeft + size, :3] = SupportList.SWAP_COLOR

    # The colour that is drawn, without the real clock
    def Wait(self, pixelDef, _timeout, variation=0, *_args):
        x, y = pixelDef.Require().GetCoords()
        color = int(pixelDef.Require().color, 16)
        wanted = np.array((color & 255, (color >> 8) & 255, color >> 16))
        return bool(np.abs(self.pixels[y, x, :3].astype(int) - wanted).max() <= variation)


@pytest.fixture
def play(gameScreen, monkeypatch):
    """play(mode, number, ...) sets up the stage screen for OrnamentSetup and returns the fake game."""
    def Play(mode, number=1, team=(None,) * 4, rows=("E", "B", "F", "G"), lineup=FIRST, size=(3440, 1440), lineupCount=7):
        gameScreen(np.zeros((size[1], size[0], 4), np.uint8))
        game = _Game(gameScreen, size, team, rows, lineup, lineupCount)
        for module in (OrnamentSetupModule, SupportSetupModule, SupportListModule, LineupListModule, BattleScreenModule):
            monkeypatch.setattr(module, "Sleep", game.Sleep)
            monkeypatch.setattr(module, "TickCount", lambda: game.ms)
        for module in (OrnamentSetupModule, SupportSetupModule):
            monkeypatch.setattr(module, "Click", game.Click)
            monkeypatch.setattr(module, "SendKey", game.Esc)
            monkeypatch.setattr(module.StatusOverlay, "Step", lambda *args: None)
        monkeypatch.setattr(LineupListModule, "MouseMove", lambda *args: None)
        monkeypatch.setattr(LineupListModule, "MouseWheel", game.Wheel)
        monkeypatch.setattr(SupportListModule, "MouseMove", lambda *args: None)
        monkeypatch.setattr(SupportListModule, "MouseWheel", lambda *args: None)
        monkeypatch.setattr(BattleScreen, "MouseAway", classmethod(lambda cls: None))
        monkeypatch.setattr(BattleScreenModule, "KeepPicture", lambda name: "picture.png")
        monkeypatch.setattr(PixelDef, "Wait", lambda self, *args, **options: game.Wait(self, *args, **options))
        AccountSettings.Write(mode, OrnamentSupport.MODE_KEY)
        AccountSettings.Write(number, OrnamentSupport.NUMBER_KEY)
        AccountSettings.Write(1, OrnamentTeam.KEY)
        GlobalReport.Clear()
        return game

    yield Play
    GlobalReport.Clear()


@pytest.mark.parametrize("size", [(3440, 1440), (1920, 1080), (2560, 1440)])
def test_WithoutASupportTheFirstLineupFights(play, size):
    game = play(OrnamentSupport.NONE, size=size)
    OrnamentSetup.Prepare()
    assert (game.team, game.support, game.screen) == (FIRST, None, STAGE)
    assert game.log == ["SLOT_1", "PRESET_TAB", "row", "esc"]


@pytest.mark.parametrize("size", [(3440, 1440), (1920, 1080), (2560, 1440)])
@pytest.mark.parametrize("number", range(1, 13))
def test_TheLineupOfTheSettingFights(play, number, size):
    game = play(OrnamentSupport.NONE, size=size, lineupCount=12)
    AccountSettings.Write(number, OrnamentTeam.KEY)
    OrnamentSetup.Prepare()
    assert (game.team, game.screen) == (game.lineups[number - 1], STAGE)
    assert game.log.count("row") == 1


@pytest.mark.parametrize(("setting", "lineupCount"), [(8, 7), (12, 7), (5, 4), (2, 1)])
def test_AMissingLineupStopsBeforeTheFight(play, setting, lineupCount):
    game = play(OrnamentSupport.NONE, lineupCount=lineupCount)
    AccountSettings.Write(setting, OrnamentTeam.KEY)
    with pytest.raises(RuntimeError, match=f"no preset lineup {setting}:"):
        OrnamentSetup.Start()
    assert "row" not in game.log


def test_AStepThatDidNotScrollIsNotTheEnd(play):
    game = play(OrnamentSupport.NONE)
    game.lostScrolls = LineupList.STEP_NOTCHES
    AccountSettings.Write(7, OrnamentTeam.KEY)
    OrnamentSetup.Prepare()
    assert game.team == game.lineups[6]


# A frame changes the height of its card. Skipping that one would pick the lineup after the wanted one.
@pytest.mark.parametrize("framed", range(7))
@pytest.mark.parametrize("number", [1, 3, 6, 7])
def test_AFramedCardIsCounted(play, number, framed):
    game = play(OrnamentSupport.NONE)
    game.framed = framed
    AccountSettings.Write(number, OrnamentTeam.KEY)
    OrnamentSetup.Prepare()
    assert game.team == game.lineups[number - 1]


@pytest.mark.parametrize("enabled", range(7))
@pytest.mark.parametrize("number", [1, 3, 6, 7])
def test_TheEnabledCardIsCounted(play, number, enabled):
    game = play(OrnamentSupport.NONE)
    game.enabled = enabled
    AccountSettings.Write(number, OrnamentTeam.KEY)
    OrnamentSetup.Prepare()
    assert game.team == game.lineups[number - 1]


# Seen in the game: the Trailblazer of the lineup is on another path, so the card never shows "Enabled"
@pytest.mark.parametrize("size", [(3440, 1440), (1920, 1080), (2560, 1440)])
def test_ALineupWithAnotherTrailblazerPathFights(play, size):
    game = play(OrnamentSupport.NONE, size=size)
    game.isOtherPath = True
    AccountSettings.Write(2, OrnamentTeam.KEY)
    OrnamentSetup.Prepare()
    assert (game.team, game.screen) == (game.lineups[1], STAGE)
    assert game.log.count("row") == 1
    # now it is in already: the portraits stay, the game says "Lineup Enabled"
    OrnamentSetup.Prepare()
    assert (game.team, game.screen) == (game.lineups[1], STAGE)
    assert game.log.count("row") == 2


def test_TheOnlyLineupCanBeEnabledAlready(play):
    game = play(OrnamentSupport.NONE, lineupCount=1)
    game.enabled = 0
    OrnamentSetup.Prepare()
    assert game.team == FIRST


# Leaving the support list selects again, from the top of the list
def test_WithoutASupportTheSameLineupFights(play):
    game = play(OrnamentSupport.REPLACE_OWN, rows=("X", "Y"))
    AccountSettings.Write(7, OrnamentTeam.KEY)
    OrnamentSetup.Prepare()
    assert (game.team, game.support, game.screen) == (game.lineups[6], None, STAGE)


# DefaultTeam belongs to the other stages
@pytest.mark.parametrize(("value", "expected"), [("0", 1), ("13", 1), ("x", 1), ("12", 12)])
def test_TheSettingIsItsOwn(play, value, expected):
    play(OrnamentSupport.NONE)
    AccountSettings.Write(4, "DefaultTeam")
    AccountSettings.Write(value, OrnamentTeam.KEY)
    assert OrnamentTeam.WantedTeam() == expected


@pytest.mark.parametrize("size", [(3440, 1440), (1920, 1080)])
def test_ASupportReplacesTheOwnCharacter(play, size):
    game = play(OrnamentSupport.REPLACE_OWN, size=size)
    OrnamentSetup.Prepare()
    assert (game.team, game.support, game.screen) == (FIRST, 1, STAGE)
    assert "SLOT_4" not in game.log


def test_ASupportByNumberTakesTheLastSlot(play):
    game = play(OrnamentSupport.NUMBER, 3)
    OrnamentSetup.Prepare()
    assert (game.team, game.support, game.screen) == (["A", "B", "C", "F"], 3, STAGE)


def test_ASupportByNumberThatIsInTheTeamReplacesItThere(play):
    game = play(OrnamentSupport.NUMBER, 2)
    OrnamentSetup.Prepare()
    assert (game.team, game.support) == (FIRST, 1)


# From the run before: the lineup click throws it out and brings the own character back
def test_AnOldSupportMakesRoomForTheNewOne(play):
    game = play(OrnamentSupport.REPLACE_OWN, team=["A", "X", "C", None])
    game.support = 1
    game.Draw()
    OrnamentSetup.Prepare()
    assert (game.team, game.support) == (FIRST, 1)


@pytest.mark.parametrize("deafClicks", [1, 2])
def test_LostClicksAreRepeated(play, deafClicks):
    game = play(OrnamentSupport.NONE)
    game.deafClicks = deafClicks
    OrnamentSetup.Prepare()
    assert (game.team, game.screen) == (FIRST, STAGE)


def test_WithoutAMatchTheOwnTeamFights(play):
    game = play(OrnamentSupport.REPLACE_OWN, rows=("X", "Y"))
    OrnamentSetup.Prepare()
    assert (game.team, game.support, game.screen) == (FIRST, None, STAGE)
    assert GlobalReport.isSupportMissing


def test_ASlotEmptiedForNothingIsFilledAgain(play):
    game = play(OrnamentSupport.NUMBER, 1)
    game.isRowDead = True
    OrnamentSetup.Prepare()
    assert (game.team, game.support, game.screen) == (FIRST, None, STAGE)
    assert GlobalReport.isSupportMissing


def test_ASupportFillsTheOnlyEmptySlotOfTheLineup(play):
    game = play(OrnamentSupport.NUMBER, 1, lineup=["A", None, "C", "D"])
    OrnamentSetup.Prepare()
    assert (game.team, game.support) == (["A", "E", "C", "D"], 1)


@pytest.mark.parametrize(("mode", "lineup", "lacks"), [
    (OrnamentSupport.NONE, ["A", "B", "C", None], "1 character"), (OrnamentSupport.NUMBER, ["A", None, None, "D"], "2 characters"),
])
def test_AnIncompleteLineupDoesNotFight(play, mode, lineup, lacks):
    play(mode, lineup=lineup)
    with pytest.raises(TeamIncomplete, match=f"the team lacks {lacks}"):
        OrnamentSetup.Start()


def test_StartChallengeIsPressedOnlyAfterTheSetupAndNeverInADryRun(play, monkeypatch):
    game = play(OrnamentSupport.REPLACE_OWN)
    pressed = []
    monkeypatch.setattr(BattleScreen, "Press", classmethod(lambda cls, button: pressed.append((button, game.support))))
    OrnamentSetup.Start()
    assert pressed == [(OrnamentSetup.START_BTN, 1)]

    monkeypatch.setattr(DryRun, "active", True)
    monkeypatch.setattr(DryRun, "Skip", classmethod(lambda cls, *args: True))
    with pytest.raises(DryRunEnd):
        OrnamentSetup.Start()
    assert len(pressed) == 1


def test_AnotherScreenGetsNoEsc(play):
    game = play(OrnamentSupport.NONE)
    game.pixels[:] = 0
    with pytest.raises(RuntimeError, match="unknown screen"):
        OrnamentPanel.Close()
    assert game.log == []
