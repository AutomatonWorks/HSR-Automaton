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


class Assignments:

    CLAIM_ALL = PixelDef("0xFFC759", Position.C, AspectRatio.U, "Assignment.CLAIM_ALL", {
        Resolution.FHD: [1652, 928, Offset.NONE],
        Resolution.QHD: [2216, 1237, Offset.NONE],
    })

    @classmethod
    def _CheckAssignments(cls):
        if not IsInScreen(Game.Phone.THREE_POINTS_ICON, 50):
            # in the game world: only open the phone if its icon has a red dot, otherwise nothing to do
            if not (IsInScreen(Game.UI.CHARA_ICON, 500) and Game.PhoneEXChecker()):
                return False
            Game.OpenPhone()

        # in the phone now, either it was open already or it was just opened
        if Game.AssignmentsEXChecker():
            Click(Game.Phone.ASSIGNMENTS_EX, 300)
            return True
        return False

    # Finished assignments light the phone icon. Only known in the open world.
    @classmethod
    def IsDue(cls) -> bool:
        return Lock.IsUnlocked(Lock.ASSIGNMENTS) and IsInScreen(Game.UI.CHARA_ICON, 25) and bool(Game.PhoneEXChecker())

    # Claims on the assignments screen that is opening. False when there was nothing to claim.
    @classmethod
    def ClaimOpened(cls) -> bool:
        StatusOverlay.Step(Locale.Get("assignments.step_claiming"))

        # Waits until the "Claim all" button is visible
        if not cls.CLAIM_ALL.Wait(6000):
            return False
        Click(cls.CLAIM_ALL, 300)
        Game.EscapeRewardScreen()
        Lock.UpdateLock(Lock.ASSIGNMENTS)
        GlobalReport.AddItem("done", Report.ASSIGNMENTS)
        return True

    @classmethod
    def ClaimAssignments(cls, leaveMenus: bool = True):
        Logger.Log(" ---> ClaimAssignments Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("assignments.step_opening"))
        if not Lock.IsUnlocked(Lock.ASSIGNMENTS):
            GlobalReport.AddItem("locked", Report.ASSIGNMENTS, Report.ALREADY_CLAIMED)
        elif cls._CheckAssignments():
            Logger.Log("+++ ClaimAssignments Start", LogLevel.DEBUG)
            if not cls.ClaimOpened():
                GlobalReport.AddItem("nothing", Report.ASSIGNMENTS, Report.NOTHING_TO_CLAIM)
            StatusOverlay.Step(Locale.Get("step.back_to_game"))
        else:
            GlobalReport.AddItem("nothing", Report.ASSIGNMENTS, Report.NOTHING_TO_CLAIM)

        # Go back to InGame or Phone
        if leaveMenus:
            LeaveMenus()
        else: 
            Game.BackToPhone()
        Logger.Log(" <--- ClaimAssignments End", LogLevel.DEBUG)
