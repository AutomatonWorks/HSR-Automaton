import traceback

from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.StageSelectCore import PresetStageIDs, RunStageSelect
from automaton_commons.gui.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.ScreenKeys import ScreenKeys
from automaton_commons.screen.ScreenNav import BackToScreen, ScreenNavError
from automaton_commons.utils.Logger import Logger, LogLevel
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.utils.Report import GlobalReport, Report
from yorha import Hotkey, TargetError, TickCount


def _BackToGame() -> None:
    from hsr_automaton.ui_navigation.Game import Game

    try:
        BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
    except ScreenNavError as navErr:
        GlobalReport.AddError(navErr)


class MacroSuites:

    lastBindingState = ""
    lastBindingError = ""

    # PixelColor.Wait spins for the whole timeout on a miss, stalling hotkey threads
    PIXEL_CHECK_MS = 15

    @classmethod
    def ConfigureContextualBindings(cls):
        try:
            from hsr_automaton.lazy_macros.BasicAuto import BasicAuto
            from hsr_automaton.ui_navigation.Game import Game
            from hsr_automaton.ui_navigation.Navigation import Back

            inGame = 1 if Game.UI.CHARA_ICON.Wait(cls.PIXEL_CHECK_MS, 0, False) else 0
            if inGame:
                ScreenKeys.Disable()
            else:
                ScreenKeys.Refresh()
            cls.lastBindingError = ""
            bindingState = f"{inGame}-{BasicAuto.ContextActionOn}"
            if bindingState == cls.lastBindingState:
                return
            cls.lastBindingState = bindingState
            contextHotkey = BasicAuto.ContextActionHotkey()
            if contextHotkey == "":
                return
            # Back in menus only, the key is left alone while in the game world
            contextState = "On" if ((not inGame) and BasicAuto.ContextActionOn) else "Off"
            Hotkey(contextHotkey, lambda *_: Back.Once(), contextState)
        except Exception as bindError:
            # Catching all to prevent raising exceptions when locking the screen; each new error is logged once.
            # A lost capture or game window is expected there; anything else is a bug and must show at INFO.
            frame = traceback.extract_tb(bindError.__traceback__)[-1]
            where = f"{bindError} ({frame.filename}:{frame.lineno})"
            if where != cls.lastBindingError:
                cls.lastBindingError = where
                expected = isinstance(bindError, (OSError, TargetError))
                Logger.Log("Contextual bindings: " + where, (LogLevel.DEBUG if expected else LogLevel.ERROR))
            return False

    @classmethod
    def HandleCurrentContext(cls):
        Logger.Log("Handle Current Context", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("step.handle_context"))
        cls.DoDailies()

    # Chains assignments, mail, Battle Pass and the daily missions, then returns to the game screen.
    @classmethod
    def DoDailies(cls):
        from hsr_automaton.dailies.Assignments import Assignments
        from hsr_automaton.dailies.BattlePass import BattlePass
        from hsr_automaton.dailies.Dailies import Dailies
        from hsr_automaton.dailies.Mail import Mail

        Logger.Log("--------------------------Launching DoDailies-------------------------------", LogLevel.DEBUG)

        try:
            StatusOverlay.Step(Locale.Get("step.assignments"))
            Assignments.ClaimAssignments()
            StatusOverlay.Step(Locale.Get("step.mail"))
            Mail.ClaimAllMail()
            StatusOverlay.Step(Locale.Get("step.battle_pass"))
            BattlePass.Claim()
            StatusOverlay.Step(Locale.Get("step.dailies"))
            Dailies.DoDailies()
        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            GlobalReport.AddError(e)
        finally:
            _BackToGame()

        Logger.Log("----------------------------Finished DoDailies!-----------------------------", LogLevel.DEBUG)

    # DoDailies, then the saved stage; its combat is still a placeholder alert.
    # Runs all Trailblaze Power on the account's preset stage (set by the
    # stage picker the preset launch modes open, read via PresetStageIDs).
    @classmethod
    def DoDailiesEnergyPreset(cls) -> bool:
        Logger.Log("--------------------------Launching DoDailiesEnergyPreset---------------------", LogLevel.DEBUG)
        gameState = State.GetInstance()

        ids = PresetStageIDs()
        if (ids[0] == 0) or (ids[1] == 0):
            Logger.Log("Preset stage not configured, aborting.", LogLevel.ERROR)
            GuiBridge.Alert(Locale.Get("preset.not_configured"))
            return False
        gameState.SetStageTypeID(ids[0])
        gameState.SetStageID(ids[1])

        # Pre Combat
        cls.DoDailies()

        # Combat
        StatusOverlay.Step(Locale.Get("step.combat"))
        stageTypeName = StageTypeDatabase.GetInstance().GetNameByID(ids[0])
        stageName = StageDatabase.GetInstance().GetNameByID(ids[0], ids[1])
        # TODO
        GuiBridge.Alert(Locale.Get("preset.combat_placeholder").replace("{stage}", stageName)
                        .replace("{type}", stageTypeName))

        Logger.Log("----------------------------Finished DoDailiesEnergyPreset!-----------------", LogLevel.DEBUG)
        return True

    # ==========================
    # Macros that utilize a GUI
    # ==========================

    # Reads the energy from the guide, picks any stage type in the picker (RunStageSelect), then dailies,
    # the combat (StageSelect.Orchestrator) and the Battle Pass.
    @classmethod
    def DoDailiesEnergy(cls):
        from hsr_automaton.ui_navigation.Game import Game
        from hsr_automaton.ui_navigation.Guide import Guide

        gameState = State.GetInstance()

        Logger.Log("--------------------------Launching DoDailiesEnergy--------------------------", LogLevel.DEBUG)
        gameState.SetInteractiveAuto(True)

        startTime = TickCount()
        try:
            Guide.Open()

            # Block until the user confirms the stage picker or closes it.
            StatusOverlay.Step(Locale.Get("step.picking_stage"))
            confirmed = RunStageSelect()
            Logger.Log(f"- Time taken to pick stage: {TickCount() - startTime}ms", LogLevel.DEBUG)
            BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
            if confirmed:
                cls._RunDailiesEnergy()
            gameState.SetInteractiveAuto(False)
            Logger.Log("--------------------------Finished DoDailiesEnergy!--------------------------",
                       LogLevel.DEBUG)
        except Exception as e:
            gameState.SetInteractiveAuto(False)
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            _BackToGame()
            Game.EndScreen("error")
            GlobalReport.AddError(e)
            GlobalReport.EndReport()

    @classmethod
    def _RunDailiesEnergy(cls):
        from hsr_automaton.dailies.Assignments import Assignments
        from hsr_automaton.dailies.BattlePass import BattlePass
        from hsr_automaton.dailies.Dailies import Dailies
        from hsr_automaton.dailies.Mail import Mail
        from hsr_automaton.stage_select.StageSelect import StageSelect
        from hsr_automaton.ui_navigation.Game import Game
        from hsr_automaton.ui_navigation.Guide import Guide

        # Always start on an empty Report
        GlobalReport.Clear()
        GlobalReport.ChangeStart(Report.SelectedCombat())

        # Pre Combat
        StatusOverlay.Step(Locale.Get("step.assignments"))
        Assignments.ClaimAssignments()
        StatusOverlay.Step(Locale.Get("step.dailies"))
        Dailies.DoDailies()
        StatusOverlay.Step(Locale.Get("step.mail"))
        Mail.ClaimAllMail()

        # Combat
        StatusOverlay.Step(Locale.Get("step.combat"))
        Guide.DeselectBuildingTarget()
        StageSelect.Orchestrator()
        BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)

        # Post Combat
        StatusOverlay.Step(Locale.Get("step.battle_pass"))
        BattlePass.Claim()

        # End
        Game.EndScreen()

        # Report
        GlobalReport.Add(Report.DAILIES_ENERGY)
        GlobalReport.EndReport()
