"""The end-of-run report: one structured item per daily, and the stage header."""

from pathlib import Path

import pytest

import hsr_automaton
from automaton_commons.utils.screen import ImageLoader as ImageLoaderModule
from hsr_automaton.dailies import Assignments as AssignmentsModule
from hsr_automaton.dailies import BattlePass as BattlePassModule
from hsr_automaton.dailies import Dailies as DailiesModule
from hsr_automaton.dailies import Mail as MailModule
from hsr_automaton.dailies import Notices as NoticesModule
from hsr_automaton.suites import LauncherSuites as LauncherSuitesModule
from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation import Navigation as NavigationModule
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.reporting.Report import GlobalReport, Report

IMAGES = Path(hsr_automaton.__file__).parent / ".img"


class _Screen:
    """The game screen: what is visible and which places have a red dot."""

    def __init__(self):
        self.visible = set()
        self.dots = set()

    def Shows(self, pixel, *_args, **_kwargs):
        return pixel in self.visible

    def ShowsAny(self, group, *_args, **_kwargs):
        group.matched = next((member for member in group.members if member in self.visible), "")
        return group.matched != ""

    def HasDot(self, pixel, *_args, **_kwargs):
        return pixel in self.dots


@pytest.fixture
def screen(host, monkeypatch):
    fake = _Screen()
    GlobalReport.Clear()
    for module in (AssignmentsModule, BattlePassModule, DailiesModule, MailModule, NoticesModule, NavigationModule):
        for name in ("Click", "ClickWhile", "SendKeyUntil", "BackToScreen", "LeaveMenus", "Sleep"):
            monkeypatch.setattr(module, name, lambda *args, **kwargs: None, raising=False)
        monkeypatch.setattr(module, "IsInScreen", fake.Shows)
        monkeypatch.setattr(module, "FindExclamation", fake.HasDot, raising=False)
    # claiming an activity reward takes its mark away
    monkeypatch.setattr(DailiesModule, "Click", lambda pixel, *_: fake.dots.difference_update(
        {pixel, DailiesModule.Dailies.REWARDS_EX}))
    monkeypatch.setattr("automaton_commons.types.PixelDef.PixelDef.Wait", lambda *args, **kwargs: fake.Shows(*args))
    monkeypatch.setattr(AssignmentsModule.AnyOf, "Wait", lambda *args, **kwargs: fake.ShowsAny(*args))
    monkeypatch.setattr("automaton_commons.types.PixelDef.PixelDef.Click", lambda *args, **kwargs: None)
    monkeypatch.setattr(Game, "EscapeRewardScreen", classmethod(lambda cls: None))
    monkeypatch.setattr(BattlePassModule.BattlePass, "Open", classmethod(lambda cls: True))
    monkeypatch.setattr(DailiesModule.Guide, "Open", classmethod(lambda cls: None))
    monkeypatch.setattr(DailiesModule.Guide, "ClickOnTab", classmethod(lambda cls, tab: None))
    for checker in ("PhoneEXChecker", "AssignmentsEXChecker", "MailEXChecker", "NoticeEXChecker",
                    "BattlePassEXChecker", "GuideEXChecker"):
        monkeypatch.setattr(Game, checker, classmethod(lambda cls, *args, checker=checker: checker in fake.dots))
    yield fake
    GlobalReport.Clear()


DONE = "done"
NOTHING = "nothing"
LOCKED = "locked"
FAILED = "failed"
DETAILS = {DONE: "", NOTHING: "nothing to claim", LOCKED: "already claimed", FAILED: "its screen did not open"}


def _Items(name, status):
    return [{"status": status, "name": name, "detail": DETAILS[status]}]


PHONE = Game.Phone.THREE_POINTS_ICON
IN_GAME = Game.UI.CHARA_ICON


@pytest.mark.parametrize(("run", "name", "dot", "button"), [
    (AssignmentsModule.Assignments.ClaimAssignments, "Assignments", "AssignmentsEXChecker",
     AssignmentsModule.Assignments.CLAIM_ALL),
    (MailModule.Mail.ClaimAllMail, "Mail", "MailEXChecker", MailModule.Mail.CLAIM_ALL),
    (NoticesModule.Notice.ResolveNotices, "Notices", "NoticeEXChecker", NoticesModule.Notice.BACKGROUND),
])
@pytest.mark.parametrize(("hasDot", "opens", "status"), [
    (True, True, DONE), (True, False, FAILED), (False, False, NOTHING),
])
def test_APhoneDailyReportsOnceUnderItsOwnName(screen, run, name, dot, button, hasDot, opens, status):
    screen.visible = {PHONE} | ({button, NoticesModule.Notice.NEWS_SELECTED} if opens else set())
    screen.dots = {dot} if hasDot else set()
    run()
    assert GlobalReport.message == _Items(name, status)


@pytest.mark.parametrize(("run", "name"), [
    (MailModule.Mail.ClaimAllMail, "Mail"),
    (NoticesModule.Notice.ResolveNotices, "Notices"),
    (BattlePassModule.BattlePass.Claim, "BattlePass"),
])
def test_WithoutTheGameScreenADailyIsReportedAsFailed(screen, run, name):
    run()
    assert GlobalReport.message == [{"status": FAILED, "name": name, "detail": Report.GAME_NOT_SHOWN}]


def test_ABattlePassThatDoesNotOpenIsReportedAsFailed(screen, monkeypatch):
    screen.visible = {IN_GAME}
    screen.dots = {"BattlePassEXChecker"}
    monkeypatch.setattr(BattlePassModule.BattlePass, "Open", classmethod(lambda cls: False))
    BattlePassModule.BattlePass.Claim()
    assert GlobalReport.message == _Items("BattlePass", FAILED)


def test_LockedAssignmentsAreReportedAsAlreadyClaimed(screen):
    Lock.UpdateLock(Lock.ASSIGNMENTS)
    AssignmentsModule.Assignments.ClaimAssignments()
    assert GlobalReport.message == _Items("Assignments", LOCKED)


@pytest.mark.parametrize(("dots", "status"), [
    ({"BattlePassEXChecker", BattlePassModule.BattlePass.REWARDS_EX}, DONE),
    ({"BattlePassEXChecker"}, NOTHING),
    (set(), NOTHING),
])
def test_TheBattlePassReportsWhetherATabHadRewards(screen, dots, status):
    screen.visible = {IN_GAME}
    screen.dots = dots
    BattlePassModule.BattlePass.Claim()
    assert GlobalReport.message == _Items("BattlePass", status)


COMPLETED = DailiesModule.Dailies.COMPLETED
COMPLETED_EX = DailiesModule.Dailies.COMPLETED_EX
CLAIM = DailiesModule.Dailies.CLAIM
GUIDE_DOT = "GuideEXChecker"


@pytest.mark.parametrize(("visible", "dots", "startsLocked", "status"), [
    ({IN_GAME}, set(), False, NOTHING),
    ({IN_GAME}, set(), True, LOCKED),
    (set(), set(), True, LOCKED),
    ({IN_GAME, CLAIM}, {GUIDE_DOT}, False, DONE),
    ({IN_GAME, COMPLETED}, {GUIDE_DOT, COMPLETED_EX, DailiesModule.Dailies.REWARDS_EX}, False, DONE),
    ({IN_GAME, COMPLETED}, {GUIDE_DOT}, False, LOCKED),
    ({IN_GAME}, {GUIDE_DOT}, False, NOTHING),
])
def test_TheDailiesReportOnceOnEveryPath(screen, visible, dots, startsLocked, status):
    if startsLocked:
        Lock.UpdateLock(Lock.DAILIES)
    screen.visible = visible
    screen.dots = dots
    DailiesModule.Dailies.DoDailies()
    assert GlobalReport.message == _Items("Dailies", status)


@pytest.fixture
def pickedStage(stageDB, monkeypatch):
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(ImageLoaderModule, "IMAGE_DIR", str(IMAGES))
    gameState = State.GetInstance()
    gameState.SetStageTypeID(StageType.CALYX_GOLD)
    gameState.SetStageID(3)
    gameState.SetTrailblazePower(250)
    gameState.SetAttempts(25)
    gameState.SetRuns([240, 10])


def test_TheHeaderShowsTheStageAndItsAmounts(pickedStage):
    header = Report.CombatHeader()
    assert Path(header["image"]) == (IMAGES / "CalyxGold-003.png")
    assert header["heading"] == "Bud of Memories (Outlying Snow Plains)"
    assert header["subheading"] == "Calyx (Golden)"
    assert header["rows"] == [
        {"label": "Trailblaze Power", "value": "250"},
        {"label": "Attempts", "value": "25"},
        {"label": "Runs", "value": "2 (240, 10)"},
    ]


@pytest.mark.parametrize(("owned", "typeID", "rows"), [
    (3, StageType.ORNAMENT_EXTRACTION, ["3", "200", "8", "2 (3 Immersifiers + 1 x 40, 160)"]),
    (5, StageType.ORNAMENT_EXTRACTION, ["5", "120", "8", "2 (4 Immersifiers, 1 Immersifier + 3 x 40)"]),
    (12, StageType.ORNAMENT_EXTRACTION, ["8", "0", "8", "2 (4 Immersifiers, 4 Immersifiers)"]),
    (0, StageType.ORNAMENT_EXTRACTION, ["320", "8", "2 (160, 160)"]),
    (None, StageType.ORNAMENT_EXTRACTION, ["320", "8", "2 (160, 160)"]),
    (3, StageType.CAVERN_OF_CORROSION, ["320", "8", "2 (160, 160)"]),
])
def test_TheHeaderTellsWhatTheImmersifiersPay(pickedStage, owned, typeID, rows):
    gameState = State.GetInstance()
    gameState.SetStageTypeID(typeID)
    gameState.SetTrailblazePower(320)
    gameState.SetAttempts(8)
    gameState.SetRuns([160, 160])
    gameState.SetImmersifiers(owned)
    header = Report.CombatHeader()["rows"]
    assert [row["value"] for row in header] == rows
    assert (header[0]["label"] == "Immersifiers") == (len(rows) == 4)


def test_TheWindowsShowTheImmersifierAsAPicture(pickedStage):
    gameState = State.GetInstance()
    gameState.SetStageTypeID(StageType.ORNAMENT_EXTRACTION)
    gameState.SetTrailblazePower(320)
    gameState.SetAttempts(8)
    gameState.SetRuns([160, 160])
    gameState.SetImmersifiers(5)
    immersifiers, _power, _attempts, runs = Report.CombatHeader()["rows"]
    assert (immersifiers["iconValue"], runs["iconValue"]) == ("5 {icon}", "2 (4 x {icon}, 1 x {icon} + 3 x 40)")
    assert Path(immersifiers["icon"]) == Path(runs["icon"]) == (IMAGES / "refill" / "Immersifier.png")


def test_TheAmountsCanBeLeftOut(pickedStage):
    assert Report.CombatHeader(1)["rows"] == []
    assert "Trailblaze Power" not in Report.SelectedCombat(1)
    assert "Bud of Memories" in Report.SelectedCombat(1)


@pytest.fixture
def endReports(monkeypatch):
    """The report as each EndReport found it."""
    shown = []
    monkeypatch.setattr(GlobalReport, "EndReport", lambda: shown.append(GlobalReport.Payload()))
    monkeypatch.setattr(Game, "EndScreen", lambda *args: None)
    yield shown
    GlobalReport.Clear()


def test_TheEnergyMacroReportsItsStageAndItsName(pickedStage, endReports, monkeypatch):
    monkeypatch.setattr(MacroSuitesModule, "RunStageSelect", lambda: True)
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: True)
    for owner, name in ((MacroSuitesModule.BuildingTarget, "Deselect"),
                        (MacroSuitesModule.BuildingTarget, "Restore"),
                        (MacroSuitesModule.Assignments, "ClaimMarked"),
                        (MacroSuitesModule.Assignments, "ClaimAfterDailies"), (MacroSuitesModule.Mail, "ClaimAllMail"),
                        (MacroSuitesModule.SupportCharacter, "ClaimRewards"),
                        (MacroSuitesModule.Achievements, "ClaimAchievements"),
                        (MacroSuitesModule.Notice, "ResolveNotices"), (MacroSuitesModule, "LeaveMenus"),
                        (MacroSuitesModule.Dailies, "DoDailies"), (MacroSuitesModule.BattlePass, "Claim"),
                        (MacroSuitesModule.StageSelect, "Orchestrator"), (MacroSuitesModule.Guide, "OpenOnTab"),
                        (MacroSuitesModule.Guide, "ReadImmersifiers")):
        monkeypatch.setattr(owner, name, lambda *args: None)
    monkeypatch.setattr(MacroSuitesModule.PowerCheck, "ReadPowerBar", lambda: (250, 19))

    MacroSuitesModule.MacroSuites.DoDailiesEnergy()
    assert len(endReports) == 1
    assert endReports[0]["header"] == Report.CombatHeader()
    assert endReports[0]["items"] == [
        {"status": "info", "name": "Macro", "detail": "Do dailies and Trailblaze Power"}]


@pytest.mark.parametrize(("endsInGuide", "expected"), [
    (True, ["status completed"]), (False, ["back to game", "end screen"])])
def test_TheLaunchedDailiesKeepTheGuideTheyEndIn(host, endReports, monkeypatch, endsInGuide, expected):
    done = []
    suites = LauncherSuitesModule.LauncherSuites
    monkeypatch.setattr(suites, "EnterGameOrEnd", lambda: True)
    monkeypatch.setattr(LauncherSuitesModule, "BackToGame", lambda: done.append("back to game"))
    monkeypatch.setattr(Game, "EndScreen", lambda *args: done.append("end screen"))
    monkeypatch.setattr(LauncherSuitesModule.FileHelper, "WriteEndStatus", lambda status: done.append(f"status {status}"))
    monkeypatch.setattr(LauncherSuitesModule.MacroSuites, "DoDailies", lambda: endsInGuide)

    suites.PlayGameDailies()
    assert done == expected
