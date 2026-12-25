"""Daily Training in the guide: the assignments card and the activity rewards, against a painted page."""

import numpy as np
import pytest

from automaton_commons.libs.OcrResult import Rect
from hsr_automaton.dailies import Dailies as DailiesModule
from hsr_automaton.dailies.Assignments import Assignments
from hsr_automaton.dailies.Dailies import Dailies
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.reporting.Report import GlobalReport

MARK_X = [1316, 1641, 1966, 2291, 2616]
GO_X = [1011, 1458, 1905, 2352]
TEXT_X = [846, 1294, 1741, 2188]
MARK_RED = (43, 44, 213)
GO_WHITE = (227, 227, 228)


class _Page:
    def __init__(self, show):
        self.picture = np.zeros((1440, 3440, 4), dtype=np.uint8)
        self.clicks = []
        self.stuck = False
        show(self.picture)

    def Mark(self, *rewards):
        for reward in rewards:
            self.picture[385:392, MARK_X[reward] - 3:MARK_X[reward] + 3, :3] = MARK_RED

    def Go(self, card):
        self.picture[1110:1120, GO_X[card] - 5:GO_X[card] + 5, :3] = GO_WHITE

    def Click(self, target, *_args, **_kwargs):
        x = target.GetCoords()[0]
        self.clicks.append(x)
        if not self.stuck:
            self.picture[366:414, x - 24:x + 24] = 0


@pytest.fixture
def page(gameScreen, monkeypatch):
    fake = _Page(gameScreen)
    GlobalReport.Clear()
    monkeypatch.setattr(DailiesModule, "Click", fake.Click)
    monkeypatch.setattr(DailiesModule, "MouseMove", lambda *_: None)
    monkeypatch.setattr(Game, "EscapeRewardScreen", classmethod(lambda cls: None))
    yield fake
    GlobalReport.Clear()


def test_EveryMarkedRewardIsClaimedWithoutThe500(page):
    page.Mark(0, 1, 2)
    assert Dailies._ClaimRewards()
    assert len(page.clicks) == 3
    assert all(abs(x - wanted) <= 1 for x, wanted in zip(page.clicks, reversed(MARK_X[:3]), strict=True))
    assert Lock.IsUnlocked(Lock.DAILIES)


def test_The500RewardClosesTheDay(page):
    page.Mark(*range(5))
    assert Dailies._ClaimRewards()
    assert len(page.clicks) == 5
    assert Lock.IsLocked(Lock.DAILIES)


def test_ARewardThatStaysIsClickedOnceAndNotReported(page):
    page.Mark(0)
    page.stuck = True
    assert not Dailies._ClaimRewards()
    assert len(page.clicks) == 1


def test_WithoutAMarkNothingIsClicked(page):
    assert not Dailies._ClaimRewards()
    assert page.clicks == []


@pytest.fixture
def card(page, monkeypatch):
    """card(index) puts the assignments card there; None: it is not on the page."""
    def Place(index):
        rect = False if (index is None) else Rect(TEXT_X[index], 664, 300, 150)
        monkeypatch.setattr(DailiesModule.LibOCR, "LocateCardBlock", lambda *_: rect)
    return Place


@pytest.mark.parametrize("index", range(4))
def test_TheGoOfTheRightCardIsFound(page, card, index):
    card(index)
    page.Go(index)
    assert abs(Dailies._FindGoButton("Dispatch").GetCoords()[0] - GO_X[index]) <= 1


def test_AClaimedCardHasNoGo(page, card):
    card(2)
    page.Go(0)
    assert Dailies._FindGoButton("Dispatch") is None


@pytest.mark.parametrize("onPage", [True, False])
def test_TheAssignmentsAreClaimedThroughTheirCard(page, card, monkeypatch, onPage):
    steps = []
    card(0 if onPage else None)
    page.Go(0)
    monkeypatch.setattr(DailiesModule, "ClickWhile", lambda *_, **_kw: steps.append("go"))
    monkeypatch.setattr(Assignments, "ClaimOpened", classmethod(lambda cls: steps.append("claim") or True))
    monkeypatch.setattr(Guide, "BackToGuide", classmethod(lambda cls: steps.append("guide")))
    assert Dailies._DoAssignmentsCard() is onPage
    assert steps == (["go", "claim", "guide"] if onPage else [])


@pytest.mark.parametrize(("withAssignments", "due", "opened"), [
    (True, True, [True]), (True, False, []), (False, True, [])])
def test_DueAssignmentsOpenTheGuideWithoutItsMark(page, monkeypatch, withAssignments, due, opened):
    calls = []
    monkeypatch.setattr(DailiesModule, "IsInScreen", lambda *_: True)
    monkeypatch.setattr(DailiesModule, "BackToScreen", lambda *_: True)
    monkeypatch.setattr(Game, "GuideEXChecker", classmethod(lambda cls, *_: None))
    monkeypatch.setattr(Assignments, "IsDue", classmethod(lambda cls: due))
    monkeypatch.setattr(Dailies, "_ClaimTraining", classmethod(lambda cls, assignmentsDue: calls.append(assignmentsDue) or True))
    assert Dailies.DoDailies(withAssignments) is bool(opened)
    assert calls == opened
