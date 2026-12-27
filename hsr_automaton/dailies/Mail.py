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
from hsr_automaton.utils.reporting.Report import GlobalReport, Report, ScreenNotShown


class Mail:

    CLAIM_ALL = PixelDef("0xFFC759", Position.L, AspectRatio.U, "Mail.CLAIM_ALL", {
        Resolution.FHD: [387, 986, Offset.NONE],
        Resolution.QHD: [516, 1314, Offset.NONE],
    })

    @classmethod
    def _CheckMail(cls):
        if not IsInScreen(Game.Phone.THREE_POINTS_ICON, 50):
            # in the game world: only open the phone if its icon has a red dot, otherwise nothing to do
            if not IsInScreen(Game.UI.CHARA_ICON, 500):
                raise ScreenNotShown(Report.GAME_NOT_SHOWN)
            if not Game.PhoneEXChecker():
                return False
            Game.OpenPhone()
    
        # in the phone now, either it was open already or it was just opened
        if Game.MailEXChecker():
            Click(Game.Phone.MAIL_EX, 300)
            return True
        return False

    @classmethod
    def ClaimAllMail(cls, leaveMenus: bool = True):
        Logger.Log(" ---> ClaimAllMail Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("mail.step_opening"))
        try:
            if cls._CheckMail():
                Logger.Log("+++ ClaimAllMail Start", LogLevel.DEBUG)
                StatusOverlay.Step(Locale.Get("mail.step_claiming"))

                # Waits until the "Claim all" button is visible
                if cls.CLAIM_ALL.Wait(6000):
                    Click(cls.CLAIM_ALL, 300)
                    Game.EscapeRewardScreen()
                    GlobalReport.AddItem("done", Report.MAIL)
                elif IsInScreen(Game.Phone.THREE_POINTS_ICON, 100):
                    raise ScreenNotShown(Report.SCREEN_NOT_OPENED)
                else:
                    GlobalReport.AddItem("nothing", Report.MAIL, Report.NOTHING_TO_CLAIM)
                StatusOverlay.Step(Locale.Get("step.back_to_game"))
            else:
                GlobalReport.AddItem("nothing", Report.MAIL, Report.NOTHING_TO_CLAIM)
        except ScreenNotShown as notShown:
            Logger.Log(f"{Report.MAIL}: {notShown}", LogLevel.ERROR)
            GlobalReport.AddItem("failed", Report.MAIL, str(notShown))

        # Go back to InGame or Phone
        if leaveMenus:
            LeaveMenus()
        else: 
            Game.BackToPhone()
        Logger.Log(" <--- ClaimAllMail End", LogLevel.DEBUG)
