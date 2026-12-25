import traceback

from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickWhile, FindExclamation, GridCell
from automaton_commons.screen.capture.LibOCR import LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, GetGameClientOrigin, Position, Resolution
from automaton_commons.screen.input.GameInput import MouseMove
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen, ScreenNavError
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.Constants import GuideTab
from hsr_automaton.dailies.Assignments import Assignments
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.reporting.Report import GlobalReport, Report
from yorha import Sleep, TickCount


class Dailies:

    COMPLETED = PixelDef("0xEF9938", Position.C, AspectRatio.U, "Dailies.COMPLETED", {
        Resolution.FHD: [1930, 317, Offset.NONE],
        Resolution.QHD: [2587, 423, Offset.NONE],
    })
    COMPLETED_EX = PixelDef("", Position.C, AspectRatio.U, "Dailies.COMPLETED_EX", {
        Resolution.FHD: [1952, 293, Offset.NONE],
        Resolution.QHD: [2616, 390, Offset.NONE],
    })
    # The marks of all five activity rewards; COMPLETED_EX is the last of them
    REWARDS_EX = PixelDef("", Position.C, AspectRatio.U, "Dailies.REWARDS_EX", {
        Resolution.FHD: [959, 275, 1970, 311, Offset.NONE],
        Resolution.QHD: [1292, 366, 2640, 414, Offset.NONE],
    })
    # The texts of the four cards that are fully visible
    CARD_TEXTS = PixelDef("", Position.C, AspectRatio.U, "Dailies.CARD_TEXTS", {
        Resolution.FHD: [613, 480, 1887, 645, Offset.NONE],
        Resolution.QHD: [830, 640, 2530, 860, Offset.NONE],
    })
    FIRST_GO = PixelDef("0xE4E3E3", Position.C, AspectRatio.U, "Dailies.FIRST_GO", {
        Resolution.FHD: [748, 837, Offset.NONE],
        Resolution.QHD: [1011, 1116, Offset.NONE],
    })
    CLAIM = PixelDef("0xFFC759", Position.C, AspectRatio.U, "Dailies.CLAIM", {
        Resolution.FHD: [688, 811, 814, 842, Offset.NONE],
        Resolution.QHD: [931, 1081, 1098, 1123, Offset.NONE],
    })

    REWARDS = 5
    MARK_GONE_MS = 1000

    # withAssignments also claims the assignments, through their card. True when that worked.
    @classmethod
    def DoDailies(cls, withAssignments: bool = False) -> bool:
        Logger.Log(" +++ DoDailies Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("dailies.step_checking"))
        isDailiesUnlocked = Lock.IsUnlocked(Lock.DAILIES)
        assignmentsDue = withAssignments and isDailiesUnlocked and Assignments.IsDue()
        assignmentsClaimed = False
        guideCheck = False
        if IsInScreen(Game.UI.CHARA_ICON, 25):
            guideCheck = Game.GuideEXChecker(25)
            if not (guideCheck or assignmentsDue):
                cls._ReportNothingClaimed()
                Logger.Log(" +++ DoDailies End", LogLevel.DEBUG)
                return False

        if guideCheck or isDailiesUnlocked:
            try:
                assignmentsClaimed = cls._ClaimTraining(assignmentsDue)
            except Exception as e:
                Logger.Log(str(e), LogLevel.ERROR)
                Logger.Log(traceback.format_exc(), LogLevel.ERROR)
                GlobalReport.AddError(e)
            finally:
                try:
                    BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
                except ScreenNavError as navErr:
                    GlobalReport.AddError(navErr)
        else:
            cls._ReportNothingClaimed()
        Logger.Log(" +++ DoDailies End", LogLevel.DEBUG)
        return assignmentsClaimed

    # True when it claimed the assignments too.
    @classmethod
    def _ClaimTraining(cls, assignmentsDue: bool = False) -> bool:
        StatusOverlay.Step(Locale.Get("dailies.step_claiming"))
        Guide.Open()
        Guide.ClickOnTab(GuideTab.DAILY_TRAINING)
        if cls.COMPLETED.Wait(50, 10, LoggerModule.LOG_WAIT):
            Lock.UpdateLock(Lock.DAILIES)
        claimed = cls._ClaimCards(300)
        assignmentsClaimed = assignmentsDue and cls._DoAssignmentsCard()
        if assignmentsClaimed:
            # their card is done now, it only has to show up again
            claimed = cls._ClaimCards(2000) or claimed
        claimed = cls._ClaimRewards() or claimed
        if claimed:
            GlobalReport.AddItem("done", Report.DAILIES)
        else:
            cls._ReportNothingClaimed()
        StatusOverlay.Step(Locale.Get("step.back_to_game"))
        BackToScreen(Game.UI.CHARA_ICON, 10, 500, 400)
        return assignmentsClaimed

    # Finished cards stand first, and the next one moves up after each claim.
    @classmethod
    def _ClaimCards(cls, waitMs: int) -> bool:
        if not IsInScreen(cls.CLAIM, waitMs, 32):
            return False
        ClickWhile(cls.CLAIM, cls.CLAIM, 300, 32, settleMs=500)
        return True

    # Claims the assignments through the Go of their card, then returns to the guide. False when that was not possible.
    @classmethod
    def _DoAssignmentsCard(cls) -> bool:
        goButton = cls._FindGoButton(Locale.Get("dailies.assignment"))
        if goButton is None:
            Logger.Log("No open assignments card in Daily Training.", LogLevel.DEBUG)
            return False
        StatusOverlay.Step(Locale.Get("assignments.step_opening"))
        ClickWhile(goButton, Guide.IPC_ICON, 300, 10, retryMs=1000)
        claimed = Assignments.ClaimOpened()
        Guide.BackToGuide()
        return claimed

    # The Go button under the card whose text holds `text`. A card that is already claimed has none.
    @classmethod
    def _FindGoButton(cls, text: str):
        area = cls.CARD_TEXTS.Require()
        left, top = area.GetTopLeftCoords()
        right, bottom = area.GetBottomRightCoords()
        # a claim leaves the cursor on the first card's button, which changes its colour
        MouseMove(*cls.REWARDS_EX.Require().GetTopLeftCoords(), 0)

        origin = GetGameClientOrigin()
        card = LibOCR.LocateCardBlock(origin[0] + left, origin[1] + top, right - left, bottom - top, text)
        if not card:
            return None
        cardStep = Offset.DAILY_CARD.Get()
        index = round((card.x - origin[0] - left) / cardStep)
        goButton = GridCell(cls.FIRST_GO.Get(), index + 1, 1, cardStep, 0)
        return goButton if IsInScreen(goButton, 500, 10) else None

    # The mark of the highest activity reward that can be claimed, or None.
    @classmethod
    def _FindReward(cls):
        if not FindExclamation(cls.REWARDS_EX, 500, 0):
            return None
        if FindExclamation(cls.COMPLETED_EX, 25):
            return cls.COMPLETED_EX
        for stepsLeft in range(1, cls.REWARDS):
            mark = GridCell(cls.COMPLETED_EX.Get(), 1 - stepsLeft, 1, Offset.DAILY_REWARD.Get(), 0)
            if FindExclamation(mark, 25):
                return mark
        return None

    @classmethod
    def _ClaimRewards(cls) -> bool:
        claimed = False
        for _ in range(cls.REWARDS):
            mark = cls._FindReward()
            if mark is None:
                break
            Click(mark, 300)
            Game.EscapeRewardScreen()
            if not cls._IsMarkGone(mark):
                Logger.Log("An activity reward could not be claimed.", LogLevel.ERROR)
                break
            if mark is cls.COMPLETED_EX:
                Lock.UpdateLock(Lock.DAILIES)
            claimed = True
        return claimed

    @classmethod
    def _IsMarkGone(cls, mark) -> bool:
        start = TickCount()
        while FindExclamation(mark, 25):
            if (TickCount() - start) >= cls.MARK_GONE_MS:
                return False
            Sleep(25)
        return True

    @staticmethod
    def _ReportNothingClaimed() -> None:
        if Lock.IsUnlocked(Lock.DAILIES):
            GlobalReport.AddItem("nothing", Report.DAILIES, Report.NOTHING_TO_CLAIM)
        else:
            GlobalReport.AddItem("locked", Report.DAILIES, Report.ALREADY_CLAIMED)
