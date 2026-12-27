"""Assignments, mail and notices share one visit to the phone, against a phone that opens and closes with Esc."""

import pytest

from hsr_automaton.dailies import Achievements as AchievementsModule
from hsr_automaton.dailies import Assignments as AssignmentsModule
from hsr_automaton.dailies import Mail as MailModule
from hsr_automaton.dailies import Notices as NoticesModule
from hsr_automaton.dailies import SupportCharacter as SupportCharacterModule
from hsr_automaton.dailies.Dailies import Dailies
from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.ui_navigation import Game as GameModule
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.reporting.Report import GlobalReport

Achievements = AchievementsModule.Achievements
Assignments = AssignmentsModule.Assignments
Mail = MailModule.Mail
Notice = NoticesModule.Notice
SupportCharacter = SupportCharacterModule.SupportCharacter

WINDOWS = {
    Game.Phone.ASSIGNMENTS_EX: Assignments.CLAIM_ALL,
    Game.Phone.MAIL_EX: Mail.CLAIM_ALL,
    Game.Phone.NOTICE_EX: Notice.BACKGROUND,
    Game.Phone.ACHIEVEMENTS_EX: Achievements.CLAIM_ALL,
}
# The windows a claim of achievements leads through, back to the list without its button
ACHIEVEMENT_PATH = {
    Achievements.CLAIM_ALL: Achievements.CONFIRM,
    Achievements.CONFIRM: Game.REWARDS_SCREEN,
    Game.REWARDS_SCREEN: Achievements.TITLE_ICON,
}
# (screen, click) -> the next screen on the way to the support reward
SUPPORT_PATH = {
    (Game.Phone.THREE_POINTS_ICON, Game.Phone.THREE_POINTS_ICON): Game.Phone.PROFILE_MENU,
    (Game.Phone.PROFILE_MENU, Game.Phone.PROFILE): SupportCharacter.PROFILE_CLOSE,
    (SupportCharacter.PROFILE_CLOSE, SupportCharacter.GIFT): SupportCharacter.REWARD_PANEL,
    (SupportCharacter.REWARD_PANEL, SupportCharacter.REWARD_BLANK): SupportCharacter.PROFILE_CLOSE,
}
SUPPORT_MARKS = {
    Game.Phone.THREE_POINTS_EX: Game.Phone.THREE_POINTS_ICON,
    Game.Phone.PROFILE_EX: Game.Phone.PROFILE_MENU,
    SupportCharacter.GIFT_EX: SupportCharacter.PROFILE_CLOSE,
}


class _Phone:
    """`marks` are the marked icons in the phone; `iconLit` is the mark on the phone icon in the open world."""

    def __init__(self):
        self.screen = Game.UI.CHARA_ICON
        self.marks = set()
        self.iconLit = True
        self.rewards = True
        self.lostClick = False
        self.opened = 0
        self.claimed = []
        self.closed = []

    def Wait(self, pixel, *_args, **_kwargs):
        if pixel is Assignments.NO_REWARDS:
            return (self.screen is Assignments.CLAIM_ALL) and (not self.rewards)
        if (pixel is Assignments.CLAIM_ALL) and (not self.rewards):
            return False
        if pixel is SupportCharacter.PROFILE_TAB:
            return self.screen is SupportCharacter.PROFILE_CLOSE
        if pixel is Achievements.TITLE_ICON:
            return self.screen in (Achievements.CLAIM_ALL, Achievements.TITLE_ICON)
        return pixel is self.screen

    def HasMark(self, pixel, *_args, **_kwargs):
        if pixel is Game.UI.PHONE_EX:
            return (self.screen is Game.UI.CHARA_ICON) and self.iconLit
        return (self.screen is SUPPORT_MARKS.get(pixel, Game.Phone.THREE_POINTS_ICON)) and (pixel in self.marks)

    def Click(self, pixel, *_args, **_kwargs):
        if self.lostClick:
            return
        if pixel in WINDOWS:
            assert self.screen is Game.Phone.THREE_POINTS_ICON
            self.marks.discard(pixel)
            self.screen = WINDOWS[pixel]
        elif (self.screen, pixel) in SUPPORT_PATH:
            if pixel is SupportCharacter.GIFT:
                self.claimed.append(pixel)
                self.marks.difference_update(SUPPORT_MARKS)
            self.screen = SUPPORT_PATH[(self.screen, pixel)]
        elif (pixel is self.screen) and (pixel in ACHIEVEMENT_PATH):
            (self.claimed if (pixel is Achievements.CLAIM_ALL) else self.closed).append(pixel)
            self.screen = ACHIEVEMENT_PATH[pixel]
        elif pixel is self.screen:
            self.claimed.append(pixel)

    def Esc(self, _key):
        if self.screen is Game.UI.CHARA_ICON:
            self.opened += 1
            self.screen = Game.Phone.THREE_POINTS_ICON
        elif self.screen is Game.Phone.THREE_POINTS_ICON:
            self.screen = Game.UI.CHARA_ICON
        else:
            self.screen = Game.Phone.THREE_POINTS_ICON


@pytest.fixture
def phone(host, monkeypatch):
    fake = _Phone()
    GlobalReport.Clear()
    monkeypatch.setattr("automaton_commons.types.PixelDef.PixelDef.Wait",
                        lambda pixel, *args, **kwargs: fake.Wait(pixel, *args, **kwargs))
    monkeypatch.setattr("automaton_commons.LibCommon.SendKey", fake.Esc)
    monkeypatch.setattr("yorha.Navigation.Sleep", lambda _ms: None)
    monkeypatch.setattr(GameModule, "FindExclamation", fake.HasMark)
    monkeypatch.setattr(SupportCharacterModule, "FindExclamation", fake.HasMark)
    monkeypatch.setattr(SupportCharacterModule, "ClickWhile", fake.Click)
    monkeypatch.setattr(SupportCharacter.REWARD_MARKER, "IsOnScreen", lambda: True)
    monkeypatch.setattr(AchievementsModule, "ClickWhile", fake.Click)
    monkeypatch.setattr(Achievements.REWARD_MARKER, "IsOnScreen", lambda: True)
    for module in (GameModule, AchievementsModule, AssignmentsModule, MailModule, NoticesModule,
                   SupportCharacterModule):
        monkeypatch.setattr(module, "Click", fake.Click)
    monkeypatch.setattr(NoticesModule, "Sleep", lambda _ms: None)
    monkeypatch.setattr(Notice, "_ResolveTab", classmethod(lambda cls, tab: fake.claimed.append(tab) or True))
    monkeypatch.setattr(Dailies, "DoDailies", classmethod(lambda cls, withAssignments, followPower: (False, False)))
    yield fake
    GlobalReport.Clear()


def _Report():
    return [(item["name"], item["status"], item["detail"]) for item in GlobalReport.message]


STEPS = ("Assignments", "Mail", "Support rewards", "Achievements", "Notices")
NOTHING = [(name, "nothing", "nothing to claim") for name in STEPS]
# Without a mark the assignments are only decided after the guide
NOTHING_IN_ORDER = [*NOTHING[1:], NOTHING[0]]


def test_ALitIconWithNothingMarkedOpensThePhoneOnce(phone):
    MacroSuites._ClaimPhoneAndTraining()
    assert phone.opened == 1
    assert phone.claimed == []
    assert phone.screen is Game.UI.CHARA_ICON
    assert _Report() == NOTHING_IN_ORDER


def test_AnIconWithoutAMarkLeavesThePhoneClosed(phone):
    phone.iconLit = False
    MacroSuites._ClaimPhoneAndTraining()
    assert phone.opened == 0
    assert _Report() == NOTHING_IN_ORDER


def test_LockedAssignmentsDoNotOpenThePhoneEither(phone):
    phone.iconLit = False
    Lock.UpdateLock(Lock.ASSIGNMENTS)
    MacroSuites._ClaimPhoneAndTraining()
    assert phone.opened == 0
    assert _Report() == [*NOTHING[1:], ("Assignments", "locked", "already claimed")]


def test_EverythingMarkedIsClaimedInOneVisit(phone):
    phone.marks = set(WINDOWS) | set(SUPPORT_MARKS)
    MacroSuites._ClaimPhoneAndTraining()
    assert phone.opened == 1
    assert phone.claimed == [Assignments.CLAIM_ALL, Mail.CLAIM_ALL, SupportCharacter.GIFT, Achievements.CLAIM_ALL,
                             Notice.NOTICES_TAB, Notice.NEWS_TAB]
    assert phone.screen is Game.UI.CHARA_ICON
    assert _Report() == [(name, "done", "") for name in STEPS]


def test_DailiesFinishedInTheGuideOpenTheAssignmentsAfterIt(phone, monkeypatch):
    monkeypatch.setattr(Dailies, "DoDailies", classmethod(
        lambda cls, withAssignments, followPower: (bool(Lock.UpdateLock(Lock.DAILIES)), False)))
    MacroSuites._ClaimPhoneAndTraining()
    assert phone.claimed == [Assignments.CLAIM_ALL]
    assert phone.screen is Game.UI.CHARA_ICON
    assert _Report() == [*NOTHING[1:], ("Assignments", "done", "")]


@pytest.mark.parametrize("isFollowed", [False, True])
@pytest.mark.parametrize("hasPowerCard", [False, True])
def test_OnlyAnOpenPowerCardOutsideAFollowedRunEndsInTheGuide(phone, monkeypatch, isFollowed, hasPowerCard):
    backs = []
    monkeypatch.setattr(MacroSuitesModule.RemoteRuns, "IsFollowed", lambda: isFollowed)
    monkeypatch.setattr(MacroSuitesModule, "_BackToGame", lambda: backs.append(True))
    monkeypatch.setattr(Dailies, "DoDailies", classmethod(
        lambda cls, withAssignments, followPower: (False, followPower and hasPowerCard)))
    endsInGuide = hasPowerCard and (not isFollowed)
    assert MacroSuites.DoDailies() is endsInGuide
    assert len(backs) == (0 if endsInGuide else 1)


def test_AnErrorInTheClaimsEndsInTheGame(phone, monkeypatch):
    def Fail(followPower):
        raise RuntimeError("no phone")

    backs = []
    monkeypatch.setattr(MacroSuites, "_ClaimPhoneAndTraining", staticmethod(Fail))
    monkeypatch.setattr(MacroSuitesModule, "_BackToGame", lambda: backs.append(True))
    assert not MacroSuites.DoDailies()
    assert backs == [True]
    assert _Report()[0][:2] == ("no phone", "error")


def test_TheRewardScreenAfterTheMailIsClosed(phone, monkeypatch):
    monkeypatch.setitem(ACHIEVEMENT_PATH, Mail.CLAIM_ALL, Game.REWARDS_SCREEN)
    monkeypatch.setitem(ACHIEVEMENT_PATH, Game.REWARDS_SCREEN, Mail.CLAIM_ALL)
    phone.marks = {Game.Phone.MAIL_EX}
    Mail.ClaimAllMail(False)
    assert phone.closed == [Mail.CLAIM_ALL, Game.REWARDS_SCREEN]
    assert phone.screen is Game.Phone.THREE_POINTS_ICON
    assert _Report() == [("Mail", "done", "")]


@pytest.mark.parametrize("ignored", [False, True])
def test_AssignmentsClaimedInTheGuideAreNotReportedAgain(phone, monkeypatch, ignored):
    Lock.UpdateLock(Lock.ASSIGNMENTS)
    Lock.SetIgnored(Lock.ASSIGNMENTS, ignored)
    monkeypatch.setattr(Dailies, "DoDailies", classmethod(lambda cls, withAssignments, followPower: (True, False)))
    MacroSuites._ClaimPhoneAndTraining()
    assert _Report() == NOTHING[1:]


@pytest.mark.parametrize("iconLit", [False, True])
@pytest.mark.parametrize("rewards", [False, True])
@pytest.mark.parametrize("dailiesDone", [False, True])
def test_WithoutAMarkTheyAreOpenedOnceTheDailiesAreDone(phone, iconLit, rewards, dailiesDone):
    phone.iconLit = iconLit
    phone.rewards = rewards
    if dailiesDone:
        Lock.UpdateLock(Lock.DAILIES)
    Assignments.ClaimAssignments(False)
    isClaimed = dailiesDone and rewards
    assert phone.claimed == ([Assignments.CLAIM_ALL] if isClaimed else [])
    assert Lock.IsHeld(Lock.ASSIGNMENTS) == dailiesDone
    assert _Report() == ([("Assignments", "done", "")] if isClaimed else NOTHING[:1])


def test_AScreenThatNeverShowsLocksNothing(phone, monkeypatch):
    phone.lostClick = True
    monkeypatch.setattr("yorha.vision.PixelGroup.AnyOf.Wait", lambda *_args, **_kwargs: False)
    Lock.UpdateLock(Lock.DAILIES)
    Assignments.ClaimAssignments(False)
    assert not Lock.IsHeld(Lock.ASSIGNMENTS)
    assert _Report() == NOTHING[:1]


def test_ClaimedAssignmentsAreNotOpenedAgainAfterTheDailies(phone):
    phone.iconLit = False
    Lock.UpdateLock(Lock.DAILIES)
    Lock.UpdateLock(Lock.ASSIGNMENTS)
    Assignments.ClaimAssignments(False)
    assert phone.opened == 0


def test_AMenuWhereNoMarkCanShowLocksNothing(phone):
    Lock.UpdateLock(Lock.DAILIES)
    phone.screen = Mail.CLAIM_ALL
    Assignments._CheckAssignments()
    assert not Lock.IsHeld(Lock.ASSIGNMENTS)


def test_AMarkIsClaimedInSpiteOfTheLock(phone):
    phone.marks = {Game.Phone.ASSIGNMENTS_EX}
    Assignments.ClaimAssignments()
    assert Lock.IsLocked(Lock.ASSIGNMENTS)

    phone.marks = {Game.Phone.ASSIGNMENTS_EX}
    Assignments.ClaimAssignments()
    Assignments.ClaimAssignments()
    assert phone.claimed == [Assignments.CLAIM_ALL] * 2
    assert [status for _name, status, _detail in _Report()] == ["done", "done", "locked"]
