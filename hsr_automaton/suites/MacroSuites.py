import traceback

from automaton_commons.gui.menus.StageSelectCore import PresetStageIDs, RunStageSelect
from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.navigation.ScreenKeys import ScreenKeys
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, ScreenNavError
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.macros.MacroStack import MacroStack
from hsr_automaton.Constants import GuideTab
from hsr_automaton.dailies.Achievements import Achievements
from hsr_automaton.dailies.Assignments import Assignments
from hsr_automaton.dailies.BattlePass import BattlePass
from hsr_automaton.dailies.Dailies import Dailies
from hsr_automaton.dailies.Mail import Mail
from hsr_automaton.dailies.Notices import Notice
from hsr_automaton.dailies.SupportCharacter import SupportCharacter
from hsr_automaton.lazy_macros.BasicAuto import BasicAuto
from hsr_automaton.stage_select.StageSelect import StageSelect
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation.building_target.BuildingTarget import BuildingTarget
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.ui_navigation.Navigation import Back
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from hsr_automaton.utils.power.RefillPlan import RefillBudget
from hsr_automaton.utils.reporting.Report import GlobalReport, Report
from yorha import Hotkey, TargetError, TickCount


def _BackToGame() -> None:
    try:
        BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
    except ScreenNavError as navErr:
        GlobalReport.AddError(navErr)


# Also after a failed combat, else the account loses its target. Ends in the game.
def _RestoreBuildingTarget() -> None:
    try:
        StatusOverlay.Step(Locale.Get("step.building_target"))
        BuildingTarget.Restore()
    except Exception as e:
        Logger.Log(str(e), LogLevel.ERROR)
        Logger.Log(traceback.format_exc(), LogLevel.ERROR)
        GlobalReport.AddError(e)
    _BackToGame()


class MacroSuites:
    lastBindingState = ""
    lastBindingError = ""

    # PixelColor.Wait spins for the whole timeout on a miss, stalling hotkey threads
    PIXEL_CHECK_MS = 15

    @classmethod
    def ConfigureContextualBindings(cls):
        try:
            # Paused while a macro runs: the screen reads take CPU from its pixel waits and OCR
            if MacroStack.Running():
                ScreenKeys.Disable()
                # its own cache entry, so the first tick after the macro registers the key again
                bindingState = "macro"
                contextState = "Off"
            else:
                inGame = 1 if Game.UI.CHARA_ICON.Wait(cls.PIXEL_CHECK_MS, 0, False) else 0
                if inGame:
                    ScreenKeys.Disable()
                else:
                    ScreenKeys.Refresh()
                bindingState = f"{inGame}-{BasicAuto.ContextActionOn}"
                # Back in menus only, the key is left alone while in the game world
                contextState = "On" if ((not inGame) and BasicAuto.ContextActionOn) else "Off"
            cls.lastBindingError = ""
            if bindingState == cls.lastBindingState:
                return
            cls.lastBindingState = bindingState
            contextHotkey = BasicAuto.ContextActionHotkey()
            if contextHotkey == "":
                return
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

    # Daily training with its assignments card, then the rest in one visit to the phone. Ends in the game.
    @staticmethod
    def _ClaimGuideAndPhone() -> None:
        StatusOverlay.Step(Locale.Get("step.dailies"))
        checkedInGuide = Dailies.DoDailies(True)

        if not checkedInGuide:
            StatusOverlay.Step(Locale.Get("step.assignments"))
            Assignments.ClaimAssignments(False)
        StatusOverlay.Step(Locale.Get("step.mail"))
        Mail.ClaimAllMail(False)
        StatusOverlay.Step(Locale.Get("step.support_rewards"))
        SupportCharacter.ClaimRewards(False)
        StatusOverlay.Step(Locale.Get("step.achievements"))
        Achievements.ClaimAchievements(False)
        StatusOverlay.Step(Locale.Get("step.notices"))
        Notice.ResolveNotices()

    # Chains the daily missions, everything claimed in the phone and the Battle Pass, then returns to the game.
    @staticmethod
    def DoDailies() -> None:
        Logger.Log("--------------------------Launching DoDailies-------------------------------", LogLevel.DEBUG)

        try:
            # The guide only opens from the game, and Handle context starts in any menu
            BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
            MacroSuites._ClaimGuideAndPhone()
            StatusOverlay.Step(Locale.Get("step.battle_pass"))
            BattlePass.Claim()
        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            GlobalReport.AddError(e)
        finally:
            _BackToGame()

        Logger.Log("----------------------------Finished DoDailies!-----------------------------", LogLevel.DEBUG)

    # DoDailies, then the saved stage.
    # Runs all Trailblaze Power on the account's preset stage (set by the
    # stage picker the preset launch modes open, read via PresetStageIDs).
    @classmethod
    def DoDailiesEnergyPreset(cls, withEndScreen: bool = True, macroDetail: str = Report.DAILIES_ENERGY_PRESET) -> bool:
        Logger.Log("--------------------------Launching DoDailiesEnergyPreset---------------------", LogLevel.DEBUG)
        gameState = State.GetInstance()

        ids = PresetStageIDs()
        if (ids[0] == 0) or (ids[1] == 0):
            Logger.Log("Preset stage not configured, aborting.", LogLevel.ERROR)
            GlobalReport.AlertOrError(Locale.Get("preset.not_configured"))
            return False
        # no window asks here, so nothing is refilled
        gameState.SetRefillBudget(RefillBudget())
        gameState.SetStageTypeID(ids[0])
        gameState.SetStageID(ids[1])

        # Always start on an empty Report
        GlobalReport.Clear()
        GlobalReport.ChangeStart(Report.SelectedCombat(1))
        GlobalReport.SetHeader(Report.CombatHeader(1))

        try:
            # Pre Combat
            cls.DoDailies()

            # Combat
            StatusOverlay.Step(Locale.Get("step.combat"))
            BuildingTarget.Deselect()
            StageSelect.OrchestratorUntilExhausted()
        except Exception as e:
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            GlobalReport.AddError(e)
        finally:
            _BackToGame()
            _RestoreBuildingTarget()
            GlobalReport.AddItem("info", Report.MACRO, macroDetail)
            if withEndScreen:
                Game.EndScreen()
                GlobalReport.EndReport()

        Logger.Log("----------------------------Finished DoDailiesEnergyPreset!-----------------", LogLevel.DEBUG)
        return True

    # DoDailiesEnergy (or its saved-stage variant) for now, the steps that come after it get added here.
    @classmethod
    def DoEverything(cls, usePreset: bool = False) -> None:
        Logger.Log("--------------------------Launching DoEverything--------------------------", LogLevel.DEBUG)
        if usePreset:
            cls.DoDailiesEnergyPreset()
        else:
            cls.DoDailiesEnergy()

    # ==========================
    # Macros that utilize a GUI
    # ==========================

    # Reads the energy from the guide, picks any stage type in the picker (RunStageSelect), then dailies,
    # the combat (StageSelect.Orchestrator) and the Battle Pass.
    @classmethod
    def DoDailiesEnergy(cls):

        gameState = State.GetInstance()

        Logger.Log("--------------------------Launching DoDailiesEnergy--------------------------", LogLevel.DEBUG)
        gameState.SetInteractiveAuto(True)

        startTime = TickCount()
        try:
            Guide.OpenOnTab(GuideTab.SURVIVAL_INDEX)
            readPower, reservedPower = PowerCheck.ReadPowerBar()
            gameState.SetOcrTrailblazePower(readPower)
            gameState.SetReservedPower(reservedPower)
            # the refill window reads it when it opens
            gameState.SetOwnedFuel(None)
            # 0 leaves the picker's amount empty
            gameState.SetTrailblazePower(0 if (readPower is None) else readPower)

            # Block until the user confirms the stage picker or closes it.
            StatusOverlay.Step(Locale.Get("step.picking_stage"))
            confirmed = RunStageSelect()
            Logger.Log(f"- Time taken to pick stage: {TickCount() - startTime}ms", LogLevel.VERBOSE)
            BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
            if confirmed:
                # Always start on an empty Report
                GlobalReport.Clear()
                GlobalReport.ChangeStart(Report.SelectedCombat())
                GlobalReport.SetHeader(Report.CombatHeader())

                # Pre Combat
                cls._ClaimGuideAndPhone()

                # Combat
                StatusOverlay.Step(Locale.Get("step.combat"))
                BuildingTarget.Deselect()
                StageSelect.Orchestrator()
                BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)

                # Post Combat
                _RestoreBuildingTarget()
                StatusOverlay.Step(Locale.Get("step.battle_pass"))
                BattlePass.Claim()

                # End
                Game.EndScreen()

                # Report
                GlobalReport.AddItem("info", Report.MACRO, Report.DAILIES_ENERGY)
                GlobalReport.EndReport()
            gameState.SetInteractiveAuto(False)
            Logger.Log("--------------------------Finished DoDailiesEnergy!--------------------------", LogLevel.DEBUG)
        except Exception as e:
            gameState.SetInteractiveAuto(False)
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            _BackToGame()
            _RestoreBuildingTarget()
            Game.EndScreen("error")
            GlobalReport.AddError(e)
            GlobalReport.EndReport()
