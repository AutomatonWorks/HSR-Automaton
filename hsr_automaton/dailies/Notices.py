from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, FindExclamation, Sleep
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Navigation import LeaveMenus
from hsr_automaton.utils.reporting.Report import GlobalReport, Report


class Notice:

    BACKGROUND = PixelDef("0x313131", Position.C, AspectRatio.U, "Notice.BACKGROUND", {
        Resolution.FHD: [1327, 123, Offset.NONE],
        Resolution.QHD: [1770, 164, Offset.NONE],
    })

    NEWS_EX = PixelDef("", Position.C, AspectRatio.U, "Notice.NEWS_EX", {
        Resolution.FHD: [1098, 109, Offset.NONE],
        Resolution.QHD: [1464, 145, Offset.NONE],
    })

    NOTICES_EX = PixelDef("", Position.C, AspectRatio.U, "Notice.CLAIM_ALL", {
        Resolution.FHD: [1622, 113, Offset.NONE],
        Resolution.QHD: [2162, 151, Offset.NONE],
    })

    @classmethod
    def _CheckNotices(cls):
        if not IsInScreen(Game.Phone.THREE_POINTS_ICON, 50):
            # in the game world: only open the phone if its icon has a red dot, otherwise nothing to do
            if not (IsInScreen(Game.UI.CHARA_ICON, 500) and Game.PhoneEXChecker()):
                return False
            Game.OpenPhone()
    
        # in the phone now, either it was open already or it was just opened
        if Game.NoticeEXChecker():
            Click(Game.Phone.NOTICE_EX, 300)
            return True
        return False

    @classmethod
    def NewsEXChecker(cls, delay=200):
        Logger.Log("+=+=+ GuideEXChecker +=+=+", LogLevel.DEBUG)
        return FindExclamation(cls.NEWS_EX, delay)

    @classmethod
    def NoticesEXChecker(cls, delay=200):
        Logger.Log("+=+=+ GuideEXChecker +=+=+", LogLevel.DEBUG)
        return FindExclamation(cls.NOTICES_EX, delay)

    @classmethod
    def ResolveNotices(cls, leaveMenus: bool = True):
        Logger.Log(" ---> ResolveNotices Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("notice.step_opening"))
        if cls._CheckNotices():
            if IsInScreen(cls.BACKGROUND, 5000):
                Logger.Log("Resolving all possible red exclamations marks.", LogLevel.DEBUG)
                StatusOverlay.Step(Locale.Get("notice.step_claiming"))
                Click(cls.NOTICES_EX, 300)
                Click(cls.NEWS_EX, 300)
                Sleep(300)
                GlobalReport.AddItem("done", Report.NOTICES)
            else:
                GlobalReport.AddItem("nothing", Report.NOTICES, Report.NOTHING_TO_CLAIM)
            StatusOverlay.Step(Locale.Get("step.back_to_game"))
        else:
            GlobalReport.AddItem("nothing", Report.NOTICES, Report.NOTHING_TO_CLAIM)

        # Go back to InGame or Phone
        if leaveMenus:
            LeaveMenus()
        else: 
            BackToScreen(Game.Phone.THREE_POINTS_ICON, 2, 1500, 250)
        Logger.Log(" <--- ClaimAllMail End", LogLevel.DEBUG)
