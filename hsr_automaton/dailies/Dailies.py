import traceback

from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickWhile, FindExclamation
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen, ScreenNavError
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.Constants import GuideTab
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.reporting.Report import GlobalReport, Report


class Dailies:

    COMPLETED = PixelDef("0xEF9938", Position.C, AspectRatio.U, "Dailies.COMPLETED", {
        Resolution.FHD: [1930, 317, Offset.NONE],
        Resolution.QHD: [2587, 423, Offset.NONE],
    })
    COMPLETED_EX = PixelDef("", Position.C, AspectRatio.U, "Dailies.COMPLETED_EX", {
        Resolution.FHD: [1952, 293, Offset.NONE],
        Resolution.QHD: [2616, 390, Offset.NONE],
    })
    FIRST_GO = PixelDef("0xFFD678", Position.C, AspectRatio.U, "Dailies.FIRST_GO", {
        Resolution.FHD: [748, 837, Offset.NONE],
        Resolution.QHD: [1011, 1116, Offset.NONE],
    })
    CLAIM = PixelDef("0xFFC759", Position.C, AspectRatio.U, "Dailies.CLAIM", {
        Resolution.FHD: [688, 811, 814, 842, Offset.NONE],
        Resolution.QHD: [931, 1081, 1098, 1123, Offset.NONE],
    })

    @classmethod
    def DoDailies(cls):
        Logger.Log(" +++ DoDailies Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("dailies.step_checking"))
        isDailiesUnlocked = Lock.IsUnlocked(Lock.DAILIES)
        guideCheck = False
        if IsInScreen(Game.UI.CHARA_ICON, 25):
            guideCheck = Game.GuideEXChecker(25)
            if not guideCheck:
                cls._ReportNothingClaimed()
                Logger.Log(" +++ DoDailies End", LogLevel.DEBUG)
                return

        if guideCheck or isDailiesUnlocked:
            try:
                cls._ClaimTraining()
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

    @classmethod
    def _ClaimTraining(cls):
        StatusOverlay.Step(Locale.Get("dailies.step_claiming"))
        Guide.Open()
        Guide.ClickOnTab(GuideTab.DAILY_TRAINING)
        if cls.COMPLETED.Wait(50, 10, LoggerModule.LOG_WAIT):
            Lock.UpdateLock(Lock.DAILIES)
        claimed = IsInScreen(cls.CLAIM, 300, 32)
        if claimed:
            ClickWhile(cls.CLAIM, cls.CLAIM, 300, 32, settleMs=500)
        if FindExclamation(cls.COMPLETED_EX, 500):
            Click(cls.COMPLETED_EX, 300)
            Game.EscapeRewardScreen()
            Lock.UpdateLock(Lock.DAILIES)
            claimed = True
        if claimed:
            GlobalReport.AddItem("done", Report.DAILIES)
        else:
            cls._ReportNothingClaimed()
        StatusOverlay.Step(Locale.Get("step.back_to_game"))
        BackToScreen(Game.UI.CHARA_ICON, 10, 500, 400)

    @staticmethod
    def _ReportNothingClaimed() -> None:
        if Lock.IsUnlocked(Lock.DAILIES):
            GlobalReport.AddItem("nothing", Report.DAILIES, Report.NOTHING_TO_CLAIM)
        else:
            GlobalReport.AddItem("locked", Report.DAILIES, Report.ALREADY_CLAIMED)
