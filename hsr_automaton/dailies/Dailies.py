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
from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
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
    VISIBLE_CARDS = 4
    MARK_GONE_MS = 1000

    # withAssignments also claims the assignments, through their card. followPower goes on to the Build Target through
    # the power card. Returns whether the assignments screen was seen, and whether it ends on the Build Target.
    @classmethod
    def DoDailies(cls, withAssignments: bool = False, followPower: bool = False) -> tuple[bool, bool]:
        Logger.Log(" +++ DoDailies Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("dailies.step_checking"))
        isDailiesUnlocked = Lock.IsUnlocked(Lock.DAILIES)
        assignmentsDue = withAssignments and Lock.IsUnlocked(Lock.ASSIGNMENTS)
        assignmentsChecked = False
        endsInGuide = False
        # dailies finished by hand leave no mark: only the guide shows that they are done and can be locked
        needsGuide = isDailiesUnlocked or assignmentsDue
        if (not needsGuide) and IsInScreen(Game.UI.CHARA_ICON, 25):
            needsGuide = Game.GuideEXChecker(25)

        if needsGuide:
            try:
                assignmentsChecked = cls._ClaimTraining(assignmentsDue)
                endsInGuide = followPower and cls._FollowPowerCard()
                if not endsInGuide:
                    StatusOverlay.Step(Locale.Get("step.back_to_game"))
                    BackToScreen(Game.UI.CHARA_ICON, 10, 500, 400)
            except Exception as e:
                Logger.Log(str(e), LogLevel.ERROR)
                Logger.Log(traceback.format_exc(), LogLevel.ERROR)
                GlobalReport.AddError(e)
            finally:
                if not endsInGuide:
                    try:
                        BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
                    except ScreenNavError as navErr:
                        GlobalReport.AddError(navErr)
        else:
            cls._ReportNothingClaimed()
        Logger.Log(" +++ DoDailies End", LogLevel.DEBUG)
        return assignmentsChecked, endsInGuide

    # Stays in the guide. True when the assignments screen was seen through its card, with or without rewards.
    @classmethod
    def _ClaimTraining(cls, assignmentsDue: bool = False) -> bool:
        StatusOverlay.Step(Locale.Get("dailies.step_claiming"))
        Guide.Open()
        Guide.ClickOnTab(GuideTab.DAILY_TRAINING)
        if cls.COMPLETED.Wait(50, 10, LoggerModule.LOG_WAIT):
            Lock.UpdateLock(Lock.DAILIES)
        claimed = cls._ClaimCards(300)
        found = cls._CheckAssignmentsCard() if assignmentsDue else Assignments.NOT_SEEN
        if found == Assignments.CLAIMED:
            # their card is done now, it only has to show up again
            claimed = cls._ClaimCards(2000) or claimed
        claimed = cls._ClaimRewards() or claimed
        if found == Assignments.CARD_DONE:
            # claimed already, whatever the phone missed
            Assignments.screenMissed = False
        if found == Assignments.EMPTY:
            # only now, the rewards can finish the dailies
            Assignments.LockAfterDailies()
        elif (found == Assignments.CARD_DONE) and (not Lock.IsHeld(Lock.DAILIES)):
            # with the dailies done the phone looks at the assignments themselves
            Lock.UpdateLock(Lock.ASSIGNMENTS)
        if claimed:
            GlobalReport.AddItem("done", Report.DAILIES)
        else:
            cls._ReportNothingClaimed()
        return found in (Assignments.CLAIMED, Assignments.EMPTY)

    # Finished cards stand first, and the next one moves up after each claim.
    @classmethod
    def _ClaimCards(cls, waitMs: int) -> bool:
        if not IsInScreen(cls.CLAIM, waitMs, 32):
            return False
        ClickWhile(cls.CLAIM, cls.CLAIM, 300, 32, settleMs=500)
        return True

    # Follows the assignments card when it is open, and says what came of it.
    @classmethod
    def _CheckAssignmentsCard(cls) -> str:
        text = Locale.Get("dailies.assignment")
        goButton = cls._FindGoButton(text)
        if goButton is not None:
            return cls._DoAssignmentsCard(goButton)
        return Assignments.CARD_DONE if cls._IsCardDone(text) else Assignments.NOT_SEEN

    # Claimed cards go to the end: the card is done when all visible ones can be read and none of them is it.
    @classmethod
    def _IsCardDone(cls, text: str) -> bool:
        x, y, w, h = cls._GetCardTextRect()
        blocks = LibOCR.ReadCardBlocks(x, y, w, h)
        cards = {cls._GetCardIndex(rect.x) for _text, rect in blocks}
        return (cards == set(range(cls.VISIBLE_CARDS))) and (not LibOCR.MatchCardBlock(blocks, text))

    # Claims the assignments through the Go of their card, then returns to the guide with what it found.
    @classmethod
    def _DoAssignmentsCard(cls, goButton) -> str:
        StatusOverlay.Step(Locale.Get("assignments.step_opening"))
        ClickWhile(goButton, Guide.IPC_ICON, 300, 10, retryMs=1000)
        found = Assignments.ClaimOpened()
        if found == Assignments.EMPTY:
            GlobalReport.AddItem("nothing", Report.ASSIGNMENTS, Report.NOTHING_TO_CLAIM)
        Guide.BackToGuide()
        return found

    # Follows the Go of the "Consume 120 Trailblaze Power" card to the Build Target. False when it has none.
    @classmethod
    def _FollowPowerCard(cls) -> bool:
        if Lock.IsHeld(Lock.DAILIES):
            return False
        goButton = cls._FindGoButton(Locale.Get("dailies.power"))
        if goButton is None:
            return False
        StatusOverlay.Step(Locale.Get("step.building_target"))
        Guide.ClickToTab(goButton, GuideTab.SURVIVAL_INDEX)
        Guide.ClickOnStageType(SurvivalIndexOption.BUILD_TARGET)
        return True

    # The Go button under the card whose text holds `text`. A card that is already claimed has none.
    @classmethod
    def _FindGoButton(cls, text: str):
        # a claim leaves the cursor on the first card's button, which changes its colour
        MouseMove(*cls.REWARDS_EX.Require().GetTopLeftCoords(), 0)

        x, y, w, h = cls._GetCardTextRect()
        card = LibOCR.LocateCardBlock(x, y, w, h, text)
        if not card:
            Logger.Log(f"No {text} card in Daily Training.", LogLevel.DEBUG)
            return None
        goButton = GridCell(cls.FIRST_GO.Get(), cls._GetCardIndex(card.x) + 1, 1, Offset.DAILY_CARD.Get(), 0)
        return goButton if IsInScreen(goButton, 500, 10) else None

    # CARD_TEXTS as x, y, w, h on the screen, which is what OCR takes.
    @classmethod
    def _GetCardTextRect(cls) -> tuple:
        area = cls.CARD_TEXTS.Require()
        left, top = area.GetTopLeftCoords()
        right, bottom = area.GetBottomRightCoords()
        origin = GetGameClientOrigin()
        return (origin[0] + left), (origin[1] + top), (right - left), (bottom - top)

    @classmethod
    def _GetCardIndex(cls, textX) -> int:
        return round((textX - cls._GetCardTextRect()[0]) / Offset.DAILY_CARD.Get())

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
