"""Leaving a fight without an end: Esc once the bar shows, then Retreat, and never a click on the stage screen's Challenge."""

import pytest

from hsr_automaton.battle import PauseMenu as PauseMenuModule
from hsr_automaton.battle.LibBattle import LibBattle
from hsr_automaton.battle.PauseMenu import PauseMenu


class _Fight:
    """Esc opens and closes the menu, but not during an animation. Retreat takes neededClicks clicks."""

    def __init__(self, barAt, neededClicks):
        self.ms = 0
        self.barAt = barAt
        self.neededClicks = neededClicks
        self.isPaused = False
        self.steps = []

    def IsBarShown(self):
        return (not self.isPaused) and (self.neededClicks > 0) and (self.ms >= self.barAt)

    def SendKey(self, key):
        self.steps.append(key)
        self.isPaused = not self.isPaused

    def Click(self, button):
        assert self.isPaused, "that click would start another fight"
        self.steps.append(button)
        self.neededClicks -= 1
        self.isPaused = self.neededClicks > 0

    def Sleep(self, ms):
        self.ms += ms


@pytest.fixture
def leave(host, monkeypatch):
    def Run(barAt=0, neededClicks=1):
        fight = _Fight(barAt, neededClicks)
        for name in ("SendKey", "Click", "Sleep"):
            monkeypatch.setattr(PauseMenuModule, name, getattr(fight, name))
        monkeypatch.setattr(PauseMenuModule, "TickCount", lambda: fight.ms)
        monkeypatch.setattr(LibBattle, "IsBarShown", classmethod(lambda cls: fight.IsBarShown()))
        monkeypatch.setattr(PauseMenu, "IsShown", classmethod(lambda cls: fight.isPaused))
        return PauseMenu.Retreat(), fight.steps

    return Run


@pytest.mark.parametrize("barAt", [0, 14000])
def test_TheFightIsPausedOnceTheBarShowsAndLeft(leave, barAt):
    assert leave(barAt) == (True, ["Esc", PauseMenu.RETREAT_BTN])


def test_ALostClickIsRepeated(leave):
    assert leave(neededClicks=2) == (True, ["Esc", PauseMenu.RETREAT_BTN, PauseMenu.RETREAT_BTN])


def test_AFightThatNeverShowsItsBarIsGivenUpWithoutAClick(leave):
    assert leave(barAt=10**9) == (False, [])
