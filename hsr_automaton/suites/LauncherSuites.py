import traceback

from automaton_commons.gui.menus.StageSelectCore import PresetStageIDs
from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, ScreenNavError
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.launch.LauncherCore import LauncherCore
from automaton_commons.utils.storage.FileHelper import FileHelper
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.suites.PresetNotice import PresetNotice
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.reporting.Report import GlobalReport, Report

# =======================================
# Launcher core functions
# =======================================


class LauncherSuites(LauncherCore):
    XXMI_COUNTS_AS_RUNNING = True
    LAUNCH_QUIET_MS = 15000

    @classmethod
    def InGameScreen(cls):
        return Game.UI.CHARA_ICON

    # False when the game could not be entered; the error is already reported then.
    @classmethod
    def _Enter(cls) -> bool:
        StatusOverlay.Step(Locale.Get("step.entering_game"))
        return cls.EnterGameOrEnd()

    @staticmethod
    def _BackToGame() -> None:
        try:
            BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
        except ScreenNavError as navErr:
            GlobalReport.AddError(navErr)

    # Enters the game, then chains MacroSuites.DoDailies and reports it.
    @classmethod
    def PlayGameDailies(cls) -> None:
        Logger.Log("-------------------Launching PlayGameDailies (via EnterGame)----------------", LogLevel.DEBUG)

        # Entering the game
        if not cls._Enter():
            return

        # Doing DoDailies
        endsInGuide = False
        try:
            GlobalReport.Clear()
            endsInGuide = MacroSuites.DoDailies()
        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            GlobalReport.AddError(e)
        finally:
            if endsInGuide:
                # the open guide is the end screen
                FileHelper.WriteEndStatus(GlobalReport.EndStatus("completed"))
            else:
                cls._BackToGame()
                Game.EndScreen()
            GlobalReport.AddItem("info", Report.MACRO, Report.DAILIES_ONLY + Report.ENTER_GAME)
            GlobalReport.EndReport()
        Logger.Log("----------------------Finished PlayGameDailies (via EnterGame)------------------", LogLevel.DEBUG)

    # Enters the game with the saved stage, then chains MacroSuites.DoDailiesEnergyPreset, which reports it.
    @classmethod
    def PlayGameDailiesEnergyPreset(cls, withEndScreen: bool = True) -> bool:
        Logger.Log("-------------------Launching PlayGameDailiesEnergyPreset (via EnterGame)----------------",
                   LogLevel.DEBUG)

        gameState = State.GetInstance()

        ids = PresetStageIDs()
        sTypeID = ids[0]
        stageID = ids[1]

        if (sTypeID == 0) or (stageID == 0):
            cls._AbortPreset("No stage is set for preset mode.")
            return False
        gameState.SetStageTypeID(sTypeID)
        gameState.SetStageID(stageID)

        if not LauncherCore.accountVerified:
            PresetNotice.Show(sTypeID, stageID, withEndScreen)
        if not cls._Enter():
            return False

        MacroSuites.DoDailiesEnergyPreset(withEndScreen, Report.DAILIES_ENERGY_PRESET + Report.ENTER_GAME)
        Logger.Log("----------------------Finished PlayGameDailiesEnergyPreset (via EnterGame)------------------", LogLevel.DEBUG)
        return True

    # The card of the active account's preset run, for an all accounts run that shows it before the login.
    @staticmethod
    def ShowPresetCard() -> None:
        sTypeID, stageID = PresetStageIDs()
        PresetNotice.Show(sTypeID, stageID, withEndScreen=True)

    # Chains PlayGameDailiesEnergyPreset for now, the steps that come after it get added here.
    @classmethod
    def PlayGameEverything(cls) -> None:
        Logger.Log("-------------------Launching PlayGameEverything (via EnterGame)----------------", LogLevel.DEBUG)
        cls.PlayGameDailiesEnergyPreset()
