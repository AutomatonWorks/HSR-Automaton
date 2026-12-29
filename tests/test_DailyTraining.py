"""Daily Training in the guide: the assignments card and the activity rewards, against a painted page."""

import numpy as np
import pytest

from automaton_commons.libs.OcrResult import Rect
from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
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
    # A painted page never changes between polls.
    isInScreen = DailiesModule.IsInScreen
    monkeypatch.setattr(DailiesModule, "IsInScreen", lambda pixels, delay, variation=0: isInScreen(pixels, 1, variation))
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
        monkeypatch.setattr(DailiesModule.LibOCR, "ReadCardBlocks", lambda *_: [])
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


@pytest.fixture
def visit(page, monkeypatch):
    """What happens to the guide in one DoDailies, with the power card second."""
    steps = []
    monkeypatch.setattr(DailiesModule.LibOCR, "LocateCardBlock", lambda *args: (
        steps.append(args[-1]) or Rect(TEXT_X[1], 664, 300, 150)))
    monkeypatch.setattr(DailiesModule, "BackToScreen", lambda *_: steps.append("back to game"))
    monkeypatch.setattr(Guide, "Open", classmethod(lambda cls: steps.append("open")))
    monkeypatch.setattr(Guide, "ClickOnTab", classmethod(lambda cls, _tab: None))
    monkeypatch.setattr(Guide, "ClickToTab", classmethod(
        lambda cls, button, tab: steps.append((round(button.GetCoords()[0], -1), tab))))
    monkeypatch.setattr(Guide, "ClickOnStageType", classmethod(lambda cls, option: steps.append(("option", option))))
    page.Go(0)
    return steps


FOLLOWED = [(1460, GuideTab.SURVIVAL_INDEX), ("option", SurvivalIndexOption.BUILD_TARGET)]


def test_ThePowerCardIsFollowedInTheSameGuideVisit(page, visit):
    page.Go(1)
    assert Dailies.DoDailies(False, True) == (False, True)
    assert visit == ["open", "Consume 120", *FOLLOWED]


def test_APowerCardWithoutGoEndsInTheGame(page, visit):
    assert Dailies.DoDailies(False, True) == (False, False)
    assert visit == ["open", "Consume 120", "back to game", "back to game"]


def test_OnlyDoDailiesFollowsThePowerCard(page, visit):
    page.Go(1)
    assert Dailies.DoDailies() == (False, False)
    assert visit == ["open", "back to game", "back to game"]


def test_DailiesFinishedInThisVisitDoNotFollowThePowerCard(page, visit):
    page.Go(1)
    page.Mark(4)
    assert Dailies.DoDailies(False, True) == (False, False)
    assert Lock.IsHeld(Lock.DAILIES)
    assert visit == ["open", "back to game", "back to game"]


def test_ABuildTargetThatDoesNotOpenEndsInTheGame(page, visit, monkeypatch):
    def Fail(cls, _option):
        raise RuntimeError("no option")

    page.Go(1)
    monkeypatch.setattr(Guide, "ClickOnStageType", classmethod(Fail))
    assert Dailies.DoDailies(False, True) == (False, False)
    assert visit[-1] == "back to game"
    assert "no option" in [item["name"] for item in GlobalReport.message]


@pytest.mark.parametrize(("onPage", "found"), [
    (True, Assignments.CLAIMED), (True, Assignments.EMPTY), (True, Assignments.NOT_SEEN), (False, None)])
def test_AnOpenCardIsAlwaysCheckedAndReportedOnce(page, card, monkeypatch, onPage, found):
    steps = []
    card(0 if onPage else None)
    page.Go(0)
    monkeypatch.setattr(DailiesModule, "BackToScreen", lambda *_: True)
    monkeypatch.setattr(Guide, "Open", classmethod(lambda cls: None))
    monkeypatch.setattr(Guide, "ClickOnTab", classmethod(lambda cls, _tab: None))
    monkeypatch.setattr(DailiesModule, "ClickWhile", lambda *_, **_kw: steps.append("go"))
    monkeypatch.setattr(Assignments, "ClaimOpened", classmethod(lambda cls: steps.append("claim") or found))
    monkeypatch.setattr(Guide, "BackToGuide", classmethod(lambda cls: steps.append("guide")))
    # a screen that never showed leaves the phone to try
    assert Dailies._ClaimTraining(True) is (onPage and (found != Assignments.NOT_SEEN))
    assert steps == (["go", "claim", "guide"] if onPage else [])
    reported = [item["status"] for item in GlobalReport.message if item["name"] == "Assignments"]
    assert reported == (["nothing"] if (onPage and (found == Assignments.EMPTY)) else [])


@pytest.mark.parametrize(("onPage", "found"), [
    (True, Assignments.EMPTY), (True, Assignments.NOT_SEEN), (False, None)])
@pytest.mark.parametrize("dailies", ["open", "done before", "done by the 500 reward"])
def test_ACardWithoutRewardsLocksOnceTheDailiesAreDone(page, card, monkeypatch, onPage, dailies, found):
    card(0 if onPage else None)
    page.Go(0)
    if dailies == "done before":
        Lock.UpdateLock(Lock.DAILIES)
    if dailies == "done by the 500 reward":
        page.Mark(4)
    monkeypatch.setattr(DailiesModule, "BackToScreen", lambda *_: True)
    monkeypatch.setattr(DailiesModule, "ClickWhile", lambda *_, **_kw: True)
    monkeypatch.setattr(Guide, "Open", classmethod(lambda cls: None))
    monkeypatch.setattr(Guide, "ClickOnTab", classmethod(lambda cls, _tab: None))
    monkeypatch.setattr(Guide, "BackToGuide", classmethod(lambda cls: None))
    monkeypatch.setattr(Assignments, "ClaimOpened", classmethod(lambda cls: found))
    Dailies._ClaimTraining(True)
    assert Lock.IsHeld(Lock.ASSIGNMENTS) == (onPage and (dailies != "open") and (found == Assignments.EMPTY))


OTHER_CARDS = ["consume120trailblazepower", "defeatatotalof20enemies", "obtainvictoryincombat", "usetheomnisynthesizer"]
DISPATCH_CARD = "dispatchassignmentsorclaimassignmentrewards"


@pytest.mark.parametrize(("texts", "dailiesDone", "locks"), [
    (OTHER_CARDS, False, True),
    (OTHER_CARDS, True, False),
    (OTHER_CARDS[:3], False, False),
    ([], False, False),
    ([*OTHER_CARDS[:3], DISPATCH_CARD], False, False)])
def test_ACardThatIsNoLongerInFrontLocksTheAssignments(page, card, monkeypatch, texts, dailiesDone, locks):
    card(None)
    blocks = [(text, Rect(TEXT_X[index], 664, 300, 150)) for index, text in enumerate(texts)]
    monkeypatch.setattr(DailiesModule.LibOCR, "ReadCardBlocks", lambda *_: blocks)
    monkeypatch.setattr(DailiesModule, "BackToScreen", lambda *_: True)
    monkeypatch.setattr(Guide, "Open", classmethod(lambda cls: None))
    monkeypatch.setattr(Guide, "ClickOnTab", classmethod(lambda cls, _tab: None))
    if dailiesDone:
        Lock.UpdateLock(Lock.DAILIES)
    # the phone still has its turn, for a mark
    assert not Dailies._ClaimTraining(True)
    assert Lock.IsHeld(Lock.ASSIGNMENTS) == locks


@pytest.mark.parametrize(("withAssignments", "locked", "dailiesDone", "opened"), [
    (True, False, True, [True]), (True, False, False, [True]),
    (True, True, False, [False]), (False, False, False, [False]),
    (True, True, True, []), (False, False, True, [])])
def test_OpenDailiesOrAssignmentsOpenTheGuideWithoutAnyMark(page, monkeypatch, withAssignments, locked, dailiesDone, opened):
    calls = []
    monkeypatch.setattr(DailiesModule, "IsInScreen", lambda *_: True)
    monkeypatch.setattr(DailiesModule, "BackToScreen", lambda *_: True)
    monkeypatch.setattr(Game, "GuideEXChecker", classmethod(lambda cls, *_: None))
    monkeypatch.setattr(Game, "PhoneEXChecker", classmethod(lambda cls: None))
    if locked:
        Lock.UpdateLock(Lock.ASSIGNMENTS)
    if dailiesDone:
        Lock.UpdateLock(Lock.DAILIES)
    monkeypatch.setattr(Dailies, "_ClaimTraining", classmethod(lambda cls, assignmentsDue: calls.append(assignmentsDue) or True))
    assert Dailies.DoDailies(withAssignments) == (bool(opened), False)
    assert calls == opened
