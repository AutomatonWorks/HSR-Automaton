from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickUntil, FindExclamation, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import SETTLE_MS, BackToScreen, IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.hotkeys.Key import Key
from hsr_automaton.utils.reporting.Report import GlobalReport, Report
from yorha import Sleep
from yorha.vision.PixelGroup import AllOf, AnyOf

# =======================================
# BattlePass
# -
# Claims the battle-pass mission rewards and level rewards.
# =======================================


class BattlePass:

    # Used to check if Battlepass has been opened
    NAMELESS_HONOR_ICON = PixelDef("0xF8DDA6", Position.L, AspectRatio.U, "BattlePass.NAMELESS_HONOR_ICON", {
        Resolution.FHD: [68, 71, Offset.NONE],
        Resolution.QHD: [91, 95, Offset.NONE],
    })

    # A new Battle Pass plays an intro that ends on its "Activate Nameless Honor" screen
    ACTIVATE_TITLE = PixelDef("0xFFF0BA", Position.R, AspectRatio.U, "BattlePass.ACTIVATE_TITLE", {
        Resolution.FHD: [1838, 342, Offset.NONE],
        Resolution.QHD: [2477, 456, Offset.NONE],
    })
    ACTIVATE_BUTTON = PixelDef("0xE2E1E0", Position.R, AspectRatio.U, "BattlePass.ACTIVATE_BUTTON", {
        Resolution.FHD: [2005, 800, Offset.NONE],
        Resolution.QHD: [2700, 1066, Offset.NONE],
    })
    ACTIVATE = AllOf(ACTIVATE_TITLE, ACTIVATE_BUTTON)
    OPEN_ATTEMPTS = 3
    INTRO_MS = 30000  # took up to 9 seconds

    # "This Period's Missions", the lower tab on the left of the missions
    PERIOD_MISSIONS = PixelDef("", Position.L, AspectRatio.U, "BattlePass.PERIOD_MISSIONS", {
        Resolution.FHD: [267, 726, Offset.NONE],
        Resolution.QHD: [356, 968, Offset.NONE],
    })

    # Exclamation Mark
    REWARDS_EX = PixelDef("", Position.C, AspectRatio.U, "BattlePass.REWARDS_EX", {
        Resolution.FHD: [1208, 41, Offset.NONE],
        Resolution.QHD: [1624, 54, Offset.NONE],
    })
    MISSIONS_EX = PixelDef("", Position.C, AspectRatio.U, "BattlePass.MISSIONS_EX", {
        Resolution.FHD: [1304, 41, Offset.NONE],
        Resolution.QHD: [1752, 54, Offset.NONE],
    })

    # Claim All Buttons
    MISSIONS_CLAIM_ALL = PixelDef("0xFFC759", Position.R, AspectRatio.U, "BattlePass.MISSIONS_CLAIM_ALL", {
        Resolution.FHD: [2194, 919, Offset.NONE],
        Resolution.QHD: [2952, 1225, Offset.NONE],
    })
    REWARDS_CLAIM_ALL = PixelDef("0xFFC759", Position.R, AspectRatio.U, "BattlePass.REWARDS_CLAIM_ALL", {
        Resolution.FHD: [2001, 911, Offset.NONE],
        Resolution.QHD: [2695, 1215, Offset.NONE],
    })

    # Macro to automatically claim BattlePass
    @classmethod
    def Claim(cls):
        Logger.Log(" +++ Claim BattlePass Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("battlepass.step_checking"))

        if IsInScreen(Game.UI.CHARA_ICON, 20000):
            if Game.BattlePassEXChecker():  # red dot on the BP icon?
                menuOpened = cls.Open()
                if not menuOpened:
                    Logger.Log("The Battle Pass menu did not open.", LogLevel.ERROR)
                claimed = menuOpened and cls._ClaimTabs()

                StatusOverlay.Step(Locale.Get("step.back_to_game"))
                BackToScreen(Game.UI.CHARA_ICON, 10, 500, 400)
                if not menuOpened:
                    GlobalReport.AddItem("failed", Report.BATTLEPASS, Report.SCREEN_NOT_OPENED)
                elif claimed:
                    GlobalReport.AddItem("done", Report.BATTLEPASS)
                else:
                    GlobalReport.AddItem("nothing", Report.BATTLEPASS, Report.NOTHING_TO_CLAIM)
            else:
                GlobalReport.AddItem("nothing", Report.BATTLEPASS, Report.NOTHING_TO_CLAIM)
        else:
            Logger.Log("The game screen did not show up, Battle Pass not checked.", LogLevel.ERROR)
            GlobalReport.AddItem("failed", Report.BATTLEPASS, Report.GAME_NOT_SHOWN)

        Logger.Log(" +++ Claim BattlePass End", LogLevel.DEBUG)

    # Opens the menu, activating a new Battle Pass on the way.
    @classmethod
    def Open(cls) -> bool:
        opened = AnyOf(cls.NAMELESS_HONOR_ICON, cls.ACTIVATE)
        for _ in range(cls.OPEN_ATTEMPTS):
            SendKey(Key.BattlePass)
            if opened.Wait(3000, 10):
                break
            # The key did work when the open world is gone: the intro is playing
            if not IsInScreen(Game.UI.CHARA_ICON, 100):
                opened.Wait(cls.INTRO_MS, 10)
                break

        if opened.matched is cls.ACTIVATE:
            Logger.Log("New Battle Pass, activating it.", LogLevel.DEBUG)
            Sleep(SETTLE_MS)
            return ClickUntil(cls.ACTIVATE_BUTTON, cls.NAMELESS_HONOR_ICON, 3000, 10, 15000, raiseOnTimeout=False)
        return opened.matched is cls.NAMELESS_HONOR_ICON

    # Claims the missions tab, then the rewards tab, each when it has a red dot. True when something was claimed.
    @classmethod
    def _ClaimTabs(cls) -> bool:
        claimed = False
        missionsTab = FindExclamation(cls.MISSIONS_EX)
        if missionsTab:
            StatusOverlay.Step(Locale.Get("battlepass.step_missions"))
            Click(cls.MISSIONS_EX, 300)
            # Its mark for new missions only goes away once the tab was opened, so it is always clicked
            Click(cls.PERIOD_MISSIONS, 300)
            claimed = cls._ClaimMissions(500)

        rewardsTab = FindExclamation(cls.REWARDS_EX)
        if rewardsTab:
            StatusOverlay.Step(Locale.Get("battlepass.step_rewards"))
            if missionsTab:
                Click(cls.REWARDS_EX, 300)
            addedDelay = 300 if missionsTab else 0
            Click(cls.REWARDS_CLAIM_ALL, 300 + addedDelay)
            claimed = True
        return claimed

    # Claims the missions list that is open. False when it has nothing to claim.
    @classmethod
    def _ClaimMissions(cls, waitMs: int) -> bool:
        if not cls.MISSIONS_CLAIM_ALL.Wait(waitMs):
            return False
        # Triple Click to escape rewards screen
        Click(cls.MISSIONS_CLAIM_ALL, 200)
        Click(cls.MISSIONS_CLAIM_ALL, 300)
        Click(cls.MISSIONS_CLAIM_ALL, 300)
        cls.WaitForBPScreen()
        return True

    @classmethod
    def WaitForBPScreen(cls, delay=5000):
        # The icon stays up to 15 shades brighter for seconds after a level-up
        return cls.NAMELESS_HONOR_ICON.Wait(delay, 20)
