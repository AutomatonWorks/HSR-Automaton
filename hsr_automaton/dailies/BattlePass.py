from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, FindExclamation, SendKeyUntil
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.hotkeys.Key import Key
from hsr_automaton.utils.reporting.Report import GlobalReport, Report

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

    # Exclamation Mark
    REWARDS_EX = PixelDef("", Position.R, AspectRatio.U, "BattlePass.REWARDS_EX", {
        Resolution.FHD: [1198, 41, Offset.NONE],
        Resolution.QHD: [1624, 54, Offset.NONE],
    })
    MISSIONS_EX = PixelDef("", Position.R, AspectRatio.U, "BattlePass.MISSIONS_EX", {
        Resolution.FHD: [1294, 41, Offset.NONE],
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
                SendKeyUntil(Key.BattlePass, cls.NAMELESS_HONOR_ICON, 3000, 3, 10)

                claimed = cls._ClaimTabs()

                StatusOverlay.Step(Locale.Get("step.back_to_game"))
                BackToScreen(Game.UI.CHARA_ICON, 10, 500, 400)
                if claimed:
                    GlobalReport.AddItem("done", Report.BATTLEPASS)
                else:
                    GlobalReport.AddItem("nothing", Report.BATTLEPASS, Report.NOTHING_TO_CLAIM)
            else:
                GlobalReport.AddItem("nothing", Report.BATTLEPASS, Report.NOTHING_TO_CLAIM)

        Logger.Log(" +++ Claim BattlePass End", LogLevel.DEBUG)

    # Claims the missions tab, then the rewards tab, each when it has a red dot. True when either had one.
    @classmethod
    def _ClaimTabs(cls) -> bool:
        missionsTab = FindExclamation(cls.MISSIONS_EX)
        if missionsTab:
            StatusOverlay.Step(Locale.Get("battlepass.step_missions"))
            Click(cls.MISSIONS_EX, 300)
            # Triple Click to escape rewards screen
            cls.MISSIONS_CLAIM_ALL.Click(3000, 0, 200)
            Click(cls.MISSIONS_CLAIM_ALL, 300)
            Click(cls.MISSIONS_CLAIM_ALL, 300)

            cls.WaitForBPScreen()

        rewardsTab = FindExclamation(cls.REWARDS_EX)
        if rewardsTab:
            StatusOverlay.Step(Locale.Get("battlepass.step_rewards"))
            if missionsTab:
                Click(cls.REWARDS_EX, 300)
            addedDelay = 300 if missionsTab else 0
            Click(cls.REWARDS_CLAIM_ALL, 300 + addedDelay)
        return bool(missionsTab or rewardsTab)

    @classmethod
    def WaitForBPScreen(cls, delay=5000):
        return cls.NAMELESS_HONOR_ICON.Wait(delay, 10)
