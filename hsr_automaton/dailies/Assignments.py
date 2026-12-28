from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Navigation import LeaveMenus
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.reporting.Report import GlobalReport, Report
from yorha.vision.PixelGroup import AnyOf


class Assignments:

    CLAIM_ALL = PixelDef("0xFFC759", Position.C, AspectRatio.U, "Assignment.CLAIM_ALL", {
        Resolution.FHD: [1652, 928, Offset.NONE],
        Resolution.QHD: [2216, 1237, Offset.NONE],
    })
    # What stands in the button's place at 0 of 30 hours: the text, at 1080 the hourglass above it
    NO_REWARDS = PixelDef("0x83796C", Position.C, AspectRatio.U, "Assignment.NO_REWARDS", {
        Resolution.FHD: [1815, 744, Offset.NONE, "0x999082"],
        Resolution.QHD: [2216, 1237, Offset.NONE],
    })

    # What ClaimOpened found; CARD_DONE is for a guide whose card is already claimed
    CLAIMED = "claimed"
    EMPTY = "empty"
    NOT_SEEN = "not seen"
    CARD_DONE = "card done"

    # The last try of this run was clicked but its screen never showed
    screenMissed = False

    @classmethod
    def _CheckAssignments(cls):
        isUnclaimedAfterDailies = cls._IsUnclaimedAfterDailies()
        if not IsInScreen(Game.Phone.THREE_POINTS_ICON, 50):
            # in the game world: without a red dot the phone is only opened when the dailies are done without a claim
            if not IsInScreen(Game.UI.CHARA_ICON, 500):
                return False
            if not (Game.PhoneEXChecker() or isUnclaimedAfterDailies):
                return False
            Game.OpenPhone()

        # in the phone now, either it was open already or it was just opened
        if Game.AssignmentsEXChecker() or isUnclaimedAfterDailies:
            Click(Game.Phone.ASSIGNMENTS_EX, 300)
            return True
        return False

    # The dailies can reach 500 without the assignments card, and no other step would claim them that day.
    @staticmethod
    def _IsUnclaimedAfterDailies() -> bool:
        return Lock.IsHeld(Lock.DAILIES) and (not Lock.IsHeld(Lock.ASSIGNMENTS))

    # For a visit that found no rewards: the 30 hours have only just started again, so today needs no claim.
    @classmethod
    def LockAfterDailies(cls) -> None:
        if cls._IsUnclaimedAfterDailies():
            Lock.UpdateLock(Lock.ASSIGNMENTS)

    # Claims on the assignments screen that is opening: CLAIMED, EMPTY, or NOT_SEEN when that screen never showed.
    @classmethod
    def ClaimOpened(cls) -> str:
        StatusOverlay.Step(Locale.Get("assignments.step_claiming"))

        # Waits until the "Claim Rewards" button or the text in its place is visible
        screen = AnyOf(cls.CLAIM_ALL, cls.NO_REWARDS)
        cls.screenMissed = not screen.Wait(6000)
        if cls.screenMissed:
            Logger.Log("The assignments screen did not show.", LogLevel.ERROR)
            return cls.NOT_SEEN
        if screen.matched is cls.NO_REWARDS:
            Logger.Log("The assignments have no rewards yet.", LogLevel.DEBUG)
            return cls.EMPTY
        Click(cls.CLAIM_ALL, 300)
        Game.EscapeRewardScreen()
        Lock.UpdateLock(Lock.ASSIGNMENTS)
        GlobalReport.AddItem("done", Report.ASSIGNMENTS)
        return cls.CLAIMED

    # The phone visit before the guide: only what the phone already shows, the guide's card does the rest. Stays in the
    # phone. True when claimed.
    @classmethod
    def ClaimMarked(cls) -> bool:
        cls.screenMissed = False
        if not cls._CheckAssignments():
            return False
        found = cls.ClaimOpened()
        if found == cls.EMPTY:
            cls.LockAfterDailies()
        Game.BackToPhone()
        return found == cls.CLAIMED

    # After the guide, when neither the phone nor the card gave anything: the phone opens again only when the dailies
    # are done by now.
    @classmethod
    def ClaimAfterDailies(cls) -> None:
        if cls._IsUnclaimedAfterDailies():
            cls.ClaimAssignments()
        elif cls.screenMissed:
            GlobalReport.AddItem("failed", Report.ASSIGNMENTS, Report.SCREEN_NOT_OPENED)
        else:
            cls._ReportNothingClaimed(Lock.IsLocked(Lock.ASSIGNMENTS))

    @staticmethod
    def _ReportNothingClaimed(wasLocked: bool) -> None:
        if wasLocked:
            GlobalReport.AddItem("locked", Report.ASSIGNMENTS, Report.ALREADY_CLAIMED)
        else:
            GlobalReport.AddItem("nothing", Report.ASSIGNMENTS, Report.NOTHING_TO_CLAIM)

    @classmethod
    def ClaimAssignments(cls, leaveMenus: bool = True):
        Logger.Log(" ---> ClaimAssignments Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("assignments.step_opening"))
        wasLocked = Lock.IsLocked(Lock.ASSIGNMENTS)
        # a mark is claimed in spite of the lock
        if cls._CheckAssignments():
            Logger.Log("+++ ClaimAssignments Start", LogLevel.DEBUG)
            found = cls.ClaimOpened()
            if found == cls.EMPTY:
                cls.LockAfterDailies()
            if found == cls.NOT_SEEN:
                GlobalReport.AddItem("failed", Report.ASSIGNMENTS, Report.SCREEN_NOT_OPENED)
            elif found != cls.CLAIMED:
                GlobalReport.AddItem("nothing", Report.ASSIGNMENTS, Report.NOTHING_TO_CLAIM)
            StatusOverlay.Step(Locale.Get("step.back_to_game"))
        else:
            cls._ReportNothingClaimed(wasLocked)

        # Go back to InGame or Phone
        if leaveMenus:
            LeaveMenus()
        else: 
            Game.BackToPhone()
        Logger.Log(" <--- ClaimAssignments End", LogLevel.DEBUG)
