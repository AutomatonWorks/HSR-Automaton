import traceback

from automaton_commons.gui.OverlayNotice import OverlayNotice
from automaton_commons.gui.StageSelectCore import PresetStageIDs
from automaton_commons.gui.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.ScreenNav import BackToScreen, ScreenNavError
from automaton_commons.utils.LauncherCore import LauncherCore
from automaton_commons.utils.Logger import Logger, LogLevel
from automaton_commons.utils.Reminder import Reminder
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.Report import GlobalReport, Report

# =======================================
# Launcher core functions
# =======================================


class LauncherSuites(LauncherCore):
    XXMI_COUNTS_AS_RUNNING = True

    @classmethod
    def InGameScreen(cls):
        return Game.UI.CHARA_ICON

    # False when the game could not be entered; the error is already reported then.
    @classmethod
    def _Enter(cls) -> bool:
        StatusOverlay.Step(Locale.Get("step.entering_game"))
        try:
            return bool(cls.EnterGame())
        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            GlobalReport.AddError(e)
            GlobalReport.EndReport()
            return False

    @staticmethod
    def _BackToGame() -> None:
        try:
            BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
        except ScreenNavError as navErr:
            GlobalReport.AddError(navErr)

    @classmethod
    def PlayGame_BASIC(cls) -> None:
        Logger.Log("-------------------Launching the Basic suite! (via EnterGame)----------------", LogLevel.DEBUG)

        # Entering the game
        if not cls._Enter():
            return

        # Doing the BasicAutomaton
        try:
            GlobalReport.Clear()
            MacroSuites.BasicAutomaton()
        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            GlobalReport.AddError(e)
        finally:
            cls._BackToGame()
            Game.EndScreen()
            GlobalReport.Add(Report.BASIC_AUTO + Report.ENTER_GAME)
            GlobalReport.EndReport()
        Logger.Log("----------------------Finished Basic suite! (via EnterGame)------------------", LogLevel.DEBUG)

    @classmethod
    def PlayGame_PRESET(cls, withEndScreen: bool = True) -> bool:
        Logger.Log("-------------------Launching the Preset suite! (via EnterGame)----------------", LogLevel.DEBUG)

        gameState = State.GetInstance()

        ids = PresetStageIDs()
        sTypeID = ids[0]
        stageID = ids[1]

        if (sTypeID == 0) or (stageID == 0):
            cls._AbortPreset("No stage is set for preset mode.")
            return False
        gameState.SetStageTypeID(sTypeID)
        gameState.SetStageID(stageID)

        OverlayNotice.Show("[PresetMode] Selected Stage: " + OverlayNotice.ARROW + " "
                           + StageDatabase.GetInstance().GetNameByID(sTypeID, stageID) + "\n\n"
                           + Reminder.CheckReminders())
        if not cls._Enter():
            return False

        try:
            GlobalReport.Clear()
            GlobalReport.Add(Report.SelectedCombat())
            MacroSuites.PresetAutomaton()
        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            GlobalReport.AddError(e)
        finally:
            cls._BackToGame()
            GlobalReport.Add(Report.PRESET_AUTO + Report.ENTER_GAME)
            if withEndScreen:
                Game.EndScreen()
                GlobalReport.EndReport()
        Logger.Log("----------------------Finished Preset suite! (via EnterGame)------------------", LogLevel.DEBUG)
        return True

    # Scaffolding: the preset run for now, the steps that come after it get added here.
    @classmethod
    def PlayGame_Everything(cls) -> None:
        Logger.Log("-------------------Launching the Everything suite! (via EnterGame)----------------", LogLevel.DEBUG)
        cls.PlayGame_PRESET()
