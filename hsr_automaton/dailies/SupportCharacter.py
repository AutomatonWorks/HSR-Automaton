from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickWhile, FindExclamation
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.navigation.ScreenNav import IsInScreen, WaitSettled
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.macros.DryRun import DryRun
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Navigation import LeaveMenus
from hsr_automaton.utils.reporting.Report import GlobalReport, Report, ScreenNotShown


class SupportCharacter:

    # The selected tab shimmers a little
    PROFILE_VARIATION = 12
    # A pattern runs over the bar once the window is open
    PANEL_VARIATION = 16
    GIFT_MS = 1500

    # The X and the selected Character Showcase tab
    PROFILE_CLOSE = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "SupportCharacter.PROFILE_CLOSE", {
        Resolution.FHD: [2502, 66, Offset.NONE],
        Resolution.QHD: [3363, 88, Offset.NONE],
    })
    PROFILE_TAB = PixelDef("0xD9DADE", Position.C, AspectRatio.U, "SupportCharacter.PROFILE_TAB", {
        Resolution.FHD: [1198, 93, Offset.NONE],
        Resolution.QHD: [1610, 124, Offset.NONE],
    })

    GIFT = PixelDef("", Position.R, AspectRatio.U, "SupportCharacter.GIFT", {
        Resolution.FHD: [2496, 355, Offset.NONE],
        Resolution.QHD: [3355, 473, Offset.NONE],
    })
    GIFT_EX = PixelDef("", Position.R, AspectRatio.U, "SupportCharacter.GIFT_EX", {
        Resolution.FHD: [2529, 327, Offset.NONE],
        Resolution.QHD: [3399, 436, Offset.NONE],
    })

    # The bar with the total rewards
    REWARD_PANEL = PixelDef("0x222222", Position.C, AspectRatio.U, "SupportCharacter.REWARD_PANEL", {
        Resolution.FHD: [1115, 870, Offset.NONE],
        Resolution.QHD: [1500, 1160, Offset.NONE],
    })
    REWARD_TITLE = PixelDef("", Position.C, AspectRatio.U, "SupportCharacter.REWARD_TITLE", {
        Resolution.FHD: [1100, 82, 1460, 138, Offset.NONE],
        Resolution.QHD: [1480, 110, 1960, 184, Offset.NONE],
    })
    REWARD_BLANK = PixelDef("", Position.C, AspectRatio.U, "SupportCharacter.REWARD_BLANK", {
        Resolution.FHD: [1280, 986, Offset.NONE],
        Resolution.QHD: [1720, 1315, Offset.NONE],
    })
    REWARD_MARKER = OcrMarker(REWARD_TITLE, "screen.support_reward")

    # True when the profile is opening.
    @classmethod
    def _Check(cls) -> bool:
        if not IsInScreen(Game.Phone.THREE_POINTS_ICON, 50):
            # in the game world: only open the phone if its icon has a red dot, otherwise nothing to do
            if not IsInScreen(Game.UI.CHARA_ICON, 500):
                raise ScreenNotShown(Report.GAME_NOT_SHOWN)
            if not Game.PhoneEXChecker():
                return False
            Game.OpenPhone()

        # in the phone now, either it was open already or it was just opened
        if not Game.ThreePointsEXChecker():
            return False
        Click(Game.Phone.THREE_POINTS_ICON, 300)
        if not WaitSettled(Game.Phone.PROFILE_MENU, 5000, Game.Phone.PROFILE_MENU_VARIATION):
            Logger.Log("The menu of the three points did not show.", LogLevel.ERROR)
            raise ScreenNotShown(Report.SCREEN_NOT_OPENED)
        # the three points also stand for the other entries of their menu
        if not Game.ProfileEXChecker():
            return False
        Click(Game.Phone.PROFILE, 300)
        return True

    # Claims on the profile that is opening. False when there was nothing to claim.
    @classmethod
    def _ClaimGift(cls) -> bool:
        if not WaitSettled([cls.PROFILE_CLOSE, cls.PROFILE_TAB], 6000, cls.PROFILE_VARIATION):
            Logger.Log("The Trailblazer Profile did not show.", LogLevel.ERROR)
            raise ScreenNotShown(Report.SCREEN_NOT_OPENED)
        if not FindExclamation(cls.GIFT_EX, cls.GIFT_MS):
            Logger.Log("No support reward on the Trailblazer Profile.", LogLevel.DEBUG)
            return False
        if DryRun.Skip("support rewards", cls.GIFT):
            return False
        Click(cls.GIFT, 300)
        if not (WaitSettled(cls.REWARD_PANEL, 5000) and cls.REWARD_MARKER.IsOnScreen()):
            Logger.Log("The Support Reward window did not show.", LogLevel.ERROR)
            raise ScreenNotShown(Report.REWARDS_NOT_SHOWN)
        ClickWhile(cls.REWARD_BLANK, cls.REWARD_PANEL, 300, cls.PANEL_VARIATION, retryMs=1000)
        return True

    @classmethod
    def ClaimRewards(cls, leaveMenus: bool = True):
        Logger.Log(" ---> ClaimRewards SupportCharacter Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("support_rewards.step_opening"))
        try:
            claimed = False
            if cls._Check():
                StatusOverlay.Step(Locale.Get("support_rewards.step_claiming"))
                claimed = cls._ClaimGift()
                StatusOverlay.Step(Locale.Get("step.back_to_game"))
            if claimed:
                GlobalReport.AddItem("done", Report.SUPPORT_REWARDS)
            else:
                GlobalReport.AddItem("nothing", Report.SUPPORT_REWARDS, Report.NOTHING_TO_CLAIM)
        except ScreenNotShown as notShown:
            Logger.Log(f"{Report.SUPPORT_REWARDS}: {notShown}", LogLevel.ERROR)
            GlobalReport.AddItem("failed", Report.SUPPORT_REWARDS, str(notShown))

        # Go back to InGame or Phone
        if leaveMenus:
            LeaveMenus()
        else:
            Game.BackToPhone()
        Logger.Log(" <--- ClaimRewards SupportCharacter End", LogLevel.DEBUG)
