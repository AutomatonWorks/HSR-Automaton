from automaton_commons.gui.StatusOverlay import StatusOverlay  # noqa: N999
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click
from automaton_commons.screen.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.ScreenNav import OpenByKey
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.Logger import Logger, LogLevel

from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Navigation import LeaveMenus
from hsr_automaton.utils.Key import Key
from hsr_automaton.utils.Lock import Lock
from hsr_automaton.utils.Report import GlobalReport, Report


class Assignments:

    CLAIM_ALL = PixelDef("0xFFC759", Position.C, AspectRatio.U, "Assignment.CLAIM_ALL", {
        Resolution.FHD: [1652, 928, Offset.NONE],
        Resolution.QHD: [2216, 1237, Offset.NONE],
    })

    @classmethod
    def _CheckAssignments(cls) -> bool:
        OpenByKey(Key.Phone, Game.Phone.THREE_POINTS_ICON, Game.UI.CHARA_ICON, 5000, 50, 500)
        if Game.AssignmentsEXChecker():
            Click(Game.Phone.ASSIGNMENTS_EX, 300)
            return True
        LeaveMenus()
        return False

    @classmethod
    def ClaimAssignments(cls):
        Logger.Log(" ---> ClaimAssignments Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("assignments.step_opening"))
        if not Lock.IsUnlocked(Lock.ASSIGNMENTS):
            GlobalReport.Add(Report.ASSIGNMENTS + Report.CLAIMED)
        elif cls._CheckAssignments():
            Logger.Log("+++ ClaimAssignments Start", LogLevel.DEBUG)
            StatusOverlay.Step(Locale.Get("assignments.step_claiming"))

            # Waits until the "Claim all" button is visible
            if cls.CLAIM_ALL.Wait(6000):
                Click(cls.CLAIM_ALL, 300)
                Game.EscapeRewardScreen()
                Lock.UpdateLock(Lock.ASSIGNMENTS)
                GlobalReport.Add(Report.ASSIGNMENTS + Report.DONE)
            else:
                GlobalReport.Add(Report.ASSIGNMENTS + Report.NOTHING)
            StatusOverlay.Step(Locale.Get("step.back_to_game"))
            LeaveMenus()
        else:
            GlobalReport.Add(Report.ASSIGNMENTS + Report.NOTHING)
        Logger.Log(" <--- ClaimAssignments End", LogLevel.DEBUG)
