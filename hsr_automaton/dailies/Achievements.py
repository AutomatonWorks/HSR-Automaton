from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickWhile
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


class Achievements:

    # Sparks fly over the Confirm button
    CONFIRM_VARIATION = 8
    # The claimed achievements appear one after another, and Confirm only after the last one
    REWARD_LIST_MS = 30000
    ANIMATION_MS = 10000

    # The trophy beside the title
    TITLE_ICON = PixelDef("0xE5CA93", Position.L, AspectRatio.U, "Achievements.TITLE_ICON", {
        Resolution.FHD: [65, 57, Offset.NONE],
        Resolution.QHD: [87, 76, Offset.NONE],
    })
    CLAIM_ALL = PixelDef("0xFFC759", Position.C, AspectRatio.U, "Achievements.CLAIM_ALL", {
        Resolution.FHD: [1897, 964, Offset.NONE],
        Resolution.QHD: [2549, 1285, Offset.NONE],
    })

    CONFIRM = PixelDef("0xE3E3E5", Position.C, AspectRatio.U, "Achievements.CONFIRM", {
        Resolution.FHD: [1133, 997, Offset.NONE],
        Resolution.QHD: [1522, 1329, Offset.NONE],
    })
    REWARD_TITLE = PixelDef("", Position.C, AspectRatio.U, "Achievements.REWARD_TITLE", {
        Resolution.FHD: [1010, 94, 1550, 154, Offset.NONE],
        Resolution.QHD: [1360, 125, 2080, 205, Offset.NONE],
    })
    REWARD_MARKER = OcrMarker(REWARD_TITLE, "screen.achievement_rewards")

    # True when the achievements are opening.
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
        if not Game.AchievementsEXChecker():
            return False
        Click(Game.Phone.ACHIEVEMENTS_EX, 300)
        return True

    # Claims on the achievements screen that is opening. False when nothing was claimed.
    @classmethod
    def _ClaimOpened(cls) -> bool:
        if not WaitSettled([cls.TITLE_ICON, cls.CLAIM_ALL], 6000):
            Logger.Log("The achievements did not show a Claim All Rewards button.", LogLevel.ERROR)
            raise ScreenNotShown(Report.SCREEN_NOT_OPENED)
        if DryRun.Skip("achievements", cls.CLAIM_ALL):
            return False
        Click(cls.CLAIM_ALL, 300)
        if not (WaitSettled(cls.CONFIRM, cls.REWARD_LIST_MS, cls.CONFIRM_VARIATION)
                and cls.REWARD_MARKER.IsOnScreen()):
            Logger.Log("The Achievement Rewards window did not show.", LogLevel.ERROR)
            raise ScreenNotShown(Report.REWARDS_NOT_SHOWN)
        ClickWhile(cls.CONFIRM, cls.CONFIRM, 300, cls.CONFIRM_VARIATION, cls.ANIMATION_MS, retryMs=1000)
        if WaitSettled(Game.REWARDS_SCREEN, cls.ANIMATION_MS):
            ClickWhile(Game.REWARDS_SCREEN, Game.REWARDS_SCREEN, 300, timeout=cls.ANIMATION_MS, retryMs=1000)
        else:
            Logger.Log("The obtained items did not show.", LogLevel.ERROR)
        WaitSettled(cls.TITLE_ICON, cls.ANIMATION_MS)
        return True

    @classmethod
    def ClaimAchievements(cls, leaveMenus: bool = True):
        Logger.Log(" ---> ClaimAchievements Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("achievements.step_opening"))
        try:
            claimed = False
            if cls._Check():
                StatusOverlay.Step(Locale.Get("achievements.step_claiming"))
                claimed = cls._ClaimOpened()
                StatusOverlay.Step(Locale.Get("step.back_to_game"))
            if claimed:
                GlobalReport.AddItem("done", Report.ACHIEVEMENTS)
            else:
                GlobalReport.AddItem("nothing", Report.ACHIEVEMENTS, Report.NOTHING_TO_CLAIM)
        except ScreenNotShown as notShown:
            Logger.Log(f"{Report.ACHIEVEMENTS}: {notShown}", LogLevel.ERROR)
            GlobalReport.AddItem("failed", Report.ACHIEVEMENTS, str(notShown))

        # Go back to InGame or Phone
        if leaveMenus:
            LeaveMenus()
        else:
            Game.BackToPhone()
        Logger.Log(" <--- ClaimAchievements End", LogLevel.DEBUG)
