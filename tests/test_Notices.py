"""The notices window against a fake one: unread cards, scrolling, posts and marks that stay."""

import numpy as np
import pytest

from hsr_automaton.dailies import Notices as NoticesModule
from hsr_automaton.dailies.Notices import Notice
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.reporting.Report import GlobalReport, Report

NOTCH_PX = 100
MAIN_CARD_Y = 260


class _Window:
    """Cards are the y of their mark in the unscrolled list; `stuck` ones never lose it."""

    def __init__(self):
        self.now = 0
        self.tab = "News"
        self.windowOpen = True
        self.postOpen = False
        self.unread = {"NewsMain": set(), "News": set(), "Notices": set()}
        self.stuck = set()
        self.length = {"News": 3000, "Notices": 3000}
        self.scroll = {"News": 0, "Notices": 0}
        self.opened = []
        self.tabClicks = []
        self.postsOpen = True
        self.backClicks = 0
        self.closesOnBack = False

    def Tabs(self):
        return {Notice.NEWS_TAB.mark: "News", Notice.NOTICES_TAB.mark: "Notices"}

    def HasMark(self, mark, *_args, **_kwargs):
        if not self.windowOpen:
            return False
        name = self.Tabs()[mark]
        return bool(self.unread[name] or ((name == "News") and self.unread["NewsMain"]))

    def Shown(self, pixel):
        if (not self.windowOpen) or self.postOpen:
            return False
        return pixel is (Notice.NEWS_SELECTED if (self.tab == "News") else Notice.NOTICES_SELECTED)

    def Column(self, area):
        return {Notice.NEWS_MAIN_CARD_EX: "NewsMain", Notice.NEWS_CARDS_EX: "News", Notice.NOTICES_NEW: "Notices"}[area]

    def Wait(self, pixel, timeout=50, *_args, **_kwargs):
        self.now += 5
        if pixel is Notice.BACKGROUND:
            return self.windowOpen
        if pixel is Notice.POST_BACK:
            return self.postOpen
        if pixel in (Notice.NEWS_SELECTED, Notice.NOTICES_SELECTED):
            return self.Shown(pixel)
        column = self.Column(pixel)
        if self.postOpen or (not column.startswith(self.tab)):
            return False
        area = pixel.Require()
        x, top = area.GetTopLeftCoords()
        bottom = area.GetBottomRightCoords()[1]
        visible = [y - self.scroll.get(column, 0) for y in self.unread[column]]
        visible = [y for y in visible if top <= y <= bottom]
        return [x, min(visible)] if visible else False

    def Click(self, position, *_args, **_kwargs):
        if position in (Notice.NEWS_EX, Notice.NOTICES_EX):
            self.SelectTab(position)
            return
        if position is Notice.POST_BACK:
            self.backClicks += 1
            self.windowOpen = self.postOpen and (not self.closesOnBack)
            self.postOpen = False
            return
        markX = position[0] + Offset.NOTICE_CARD_X.Get()
        markY = position[1] - Offset.NOTICE_CARD_Y.Get()
        for area in Notice.NEWS_TAB.cardMarks + Notice.NOTICES_TAB.cardMarks:
            if self.Wait(area) == [markX, markY]:
                column = self.Column(area)
                card = markY + self.scroll.get(column, 0)
                self.opened.append((column, card))
                if card not in self.stuck:
                    self.unread[column].discard(card)
                self.postOpen = (column != "Notices") and self.postsOpen
                return
        raise AssertionError(f"clicked beside the cards at {position}")

    def SelectTab(self, mark, *_args, **_kwargs):
        self.tab = self.Tabs()[mark]
        self.tabClicks.append(self.tab)
        return True

    def Wheel(self, _direction, amount):
        self.scroll[self.tab] = min(self.scroll[self.tab] + (amount * NOTCH_PX), self.length[self.tab])

    def Capture(self, _x, top, bottom):
        return [float(((y + self.scroll[self.tab]) * 37) % 251) for y in range(top, bottom)]

    def Sleep(self, ms):
        self.now += ms


@pytest.fixture
def window(gameScreen, monkeypatch):
    fake = _Window()
    GlobalReport.Clear()
    gameScreen(np.zeros((1440, 3440, 4), np.uint8))
    monkeypatch.setattr("automaton_commons.types.PixelDef.PixelDef.Wait", lambda pixel, *args, **kwargs: fake.Wait(pixel, *args, **kwargs))
    for name, replacement in {
        "IsInScreen": lambda pixel, *_: fake.Wait(pixel), "Click": fake.Click, "ClickUntil": fake.SelectTab,
        "FindExclamation": fake.HasMark, "Sleep": fake.Sleep, "MouseWheel": fake.Wheel,
        "MouseMove": lambda *_: None, "TickCount": lambda: fake.now,
    }.items():
        monkeypatch.setattr(NoticesModule, name, replacement)
    monkeypatch.setattr("hsr_automaton.ui_navigation.Navigation.LeaveMenus", lambda: None)
    monkeypatch.setattr(NoticesModule.ScrollShift, "Capture", fake.Capture)
    monkeypatch.setattr(NoticesModule.ScrollShift, "WaitSettled", lambda x, top, bottom, _: fake.Capture(x, top, bottom))
    monkeypatch.setattr(Notice, "_CheckNotices", classmethod(lambda cls: True))
    monkeypatch.setattr(Game, "BackToPhone", classmethod(lambda cls: None))
    yield fake
    GlobalReport.Clear()


def _Run():
    Notice.ResolveNotices()
    return GlobalReport.message


def _Done(detail=""):
    return [{"status": "done", "name": Report.NOTICES, "detail": detail}]


def test_OnlyNewsPostsAreClosedWithTheBackArrow(window):
    window.unread = {"NewsMain": {MAIN_CARD_Y}, "News": {260, 664}, "Notices": {300, 447}}
    assert _Run() == _Done()
    assert window.opened == [("Notices", 300), ("Notices", 447), ("NewsMain", MAIN_CARD_Y), ("News", 260), ("News", 664)]
    assert window.backClicks == 3
    assert window.windowOpen


def test_CardsFurtherDownAreScrolledTo(window):
    window.unread = {"NewsMain": set(), "News": {1100, 2684}, "Notices": {1160, 2500}}
    assert _Run() == _Done()
    assert window.opened == [("Notices", 1160), ("Notices", 2500), ("News", 1100), ("News", 2684)]


def test_ATabWithoutAMarkIsLeftAlone(window):
    window.unread["News"] = {260}
    assert Notice._ResolveTab(Notice.NOTICES_TAB)
    assert window.tab == "News"
    assert window.opened == []


def test_AMarkThatStaysIsClickedTwiceAndReported(window):
    window.unread["News"] = {260}
    window.stuck = {260}
    assert _Run() == _Done(Report.NOTICES_LEFT)
    assert window.opened == [("News", 260)] * 2


def test_TheSearchEndsWithTheList(window):
    window.unread["Notices"] = {9000}
    assert _Run() == _Done(Report.NOTICES_LEFT)
    assert window.opened == []
    assert window.scroll["Notices"] == window.length["Notices"]


def test_APostThatNeverOpensGetsNoBackClick(window):
    window.unread["News"] = {260}
    window.stuck = {260}
    window.postsOpen = False
    assert _Run() == _Done(Report.NOTICES_LEFT)
    assert window.backClicks == 0


def test_AWindowThatClosesIsNotReportedAsClear(window):
    window.unread["News"] = {260}
    window.closesOnBack = True
    assert _Run() == _Done(Report.NOTICES_LEFT)
    assert window.backClicks == 1


def test_BothTabsAreOpenedFirst(window):
    assert _Run() == _Done()
    assert window.tabClicks == ["Notices", "News"]


@pytest.mark.parametrize("tab", [Notice.NEWS_TAB, Notice.NOTICES_TAB])
def test_AScrollIsShorterThanTheSearchedArea(window, tab):
    area = tab.cardMarks[-1].Require()
    height = area.GetBottomRightCoords()[1] - area.GetTopLeftCoords()[1]
    assert (tab.notches * 2 * NOTCH_PX) < height
