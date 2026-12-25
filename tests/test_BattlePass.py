"""Opening the Battle Pass, with and without the intro of a new one, and its two mission tabs."""

import pytest

from hsr_automaton.dailies import BattlePass as BattlePassModule
from hsr_automaton.dailies.BattlePass import BattlePass
from hsr_automaton.ui_navigation.Game import Game

WORLD = {Game.UI.CHARA_ICON}
MENU = {BattlePass.NAMELESS_HONOR_ICON}
ACTIVATE = {BattlePass.ACTIVATE_TITLE, BattlePass.ACTIVATE_BUTTON}
INTRO = set()


class _Game:
    """The key and the click lead on through `screens`. The intro outlasts the first wait."""

    def __init__(self):
        self.now = WORLD
        self.screens = []
        self.keys = 0
        self.ignoredKeys = 0
        self.clicks = []
        self.introWaits = 0

    def Key(self, _key):
        self.keys += 1
        if self.keys > self.ignoredKeys:
            self.Next()

    def Next(self):
        if self.screens:
            self.now = self.screens.pop(0)

    def WaitAny(self, group, _timeout, *_args):
        for _ in range(2):
            for member in group.members:
                if set(getattr(member, "members", [member])) <= self.now:
                    group.matched = member
                    return True
            if self.now is not INTRO:
                break
            self.introWaits += 1
            if self.introWaits < 2:
                break
            self.Next()
        group.matched = ""
        return False

    def ClickUntil(self, target, wanted, *_args, **_kwargs):
        self.clicks.append(target)
        self.Next()
        return wanted in self.now


@pytest.fixture
def game(host, monkeypatch):
    fake = _Game()
    monkeypatch.setattr(BattlePassModule, "SendKey", fake.Key)
    monkeypatch.setattr(BattlePassModule, "ClickUntil", fake.ClickUntil)
    monkeypatch.setattr(BattlePassModule, "Sleep", lambda _ms: None)
    monkeypatch.setattr(BattlePassModule, "IsInScreen", lambda pixel, *_: pixel in fake.now)
    monkeypatch.setattr(BattlePassModule.AnyOf, "Wait",
                        lambda group, timeout=50, *args: fake.WaitAny(group, timeout, *args))
    return fake


def test_TheMenuOpensWithOneKey(game):
    game.screens = [MENU]
    assert BattlePass.Open()
    assert (game.keys, game.clicks) == (1, [])


def test_ANewBattlePassIsActivatedAfterItsIntroWithoutAnotherKey(game):
    game.screens = [INTRO, ACTIVATE, MENU]
    assert BattlePass.Open()
    assert (game.keys, game.clicks) == (1, [BattlePass.ACTIVATE_BUTTON])


def test_ADroppedKeyIsPressedAgain(game):
    game.ignoredKeys = 1
    game.screens = [MENU]
    assert BattlePass.Open()
    assert game.keys == 2


def test_AMenuThatNeverOpensIsNotClaimed(game):
    assert not BattlePass.Open()
    assert game.keys == BattlePass.OPEN_ATTEMPTS


@pytest.mark.parametrize(("claimable", "claims"), [([True, True], 2), ([True, False], 1), ([False, False], 0)])
def test_ThePeriodTabIsAlwaysOpenedBeforeTheWeekIsClaimed(host, monkeypatch, claimable, claims):
    clicks = []
    lists = iter(claimable)
    monkeypatch.setattr(BattlePassModule, "Click", lambda pixel, *_: clicks.append(pixel))
    monkeypatch.setattr(BattlePassModule, "FindExclamation", lambda pixel, *_: pixel is BattlePass.MISSIONS_EX)
    monkeypatch.setattr("automaton_commons.types.PixelDef.PixelDef.Wait",
                        lambda pixel, *_: next(lists) if (pixel is BattlePass.MISSIONS_CLAIM_ALL) else True)
    assert BattlePass._ClaimTabs() is any(claimable)
    tabs = [pixel for pixel in clicks if (pixel is not BattlePass.MISSIONS_CLAIM_ALL)]
    assert tabs == [BattlePass.MISSIONS_EX, BattlePass.PERIOD_MISSIONS, BattlePass.WEEK_MISSIONS]
    assert clicks.count(BattlePass.MISSIONS_CLAIM_ALL) == (3 * claims)
