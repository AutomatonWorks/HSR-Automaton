import traceback

from automaton_commons.gui.menus.StageSelectCore import PresetStageIDs, RunStageSelect
from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.remote.RemoteRuns import RemoteRuns
from automaton_commons.remote.Uninterruptible import IsHeld, Uninterruptible
from automaton_commons.screen.navigation.ScreenKeys import ScreenKeys
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, ScreenNavError
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.macros.MacroStack import MacroStack
from hsr_automaton.battle.OrnamentArena import OrnamentArena
from hsr_automaton.battle.TeamSlots import TeamIncomplete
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
from hsr_automaton.stage_select.WeeklyEcho import WeeklyEcho
from hsr_automaton.suites.DailiesSteps import DailiesSteps
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation.building_target.BuildingTarget import BuildingTarget
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.ui_navigation.Navigation import Back, LeaveMenus
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from hsr_automaton.utils.power.RefillPlan import RefillBudget
from hsr_automaton.utils.reporting.Report import GlobalReport, Report
from yorha import Hotkey, TargetError, TickCount


def BackToGame() -> None:
    try:
        BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
        OrnamentArena.LeaveAfterFight()
    except ScreenNavError as navErr:
        GlobalReport.AddError(navErr)


# Runs one part of a chain: an error goes into the report and the next part starts from the game.
def _RunPart(part) -> None:
    _TryPart(part)
    BackToGame()


# The part's result, or None after an error. Stays on the screen the part ended on, unless an error leads to the game.
def _TryPart(part, backOnError=False):
    try:
        return part()
    except Exception as e:
        Logger.Log(str(e), LogLevel.ERROR)
        Logger.Log(traceback.format_exc(), LogLevel.ERROR)
        GlobalReport.AddError(e)
        if backOnError:
            BackToGame()
        return None


# Also after a failed combat, else the account loses its target. Ends in the game.
def _RestoreBuildingTarget() -> None:
    StatusOverlay.Step(Locale.Get("step.building_target"))
    _RunPart(BuildingTarget.Restore)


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

    # Everything claimed in one visit to the phone, then daily training with its assignments card. followPower goes on
    # to the Build Target in that same guide visit; True when it ends there.
    @staticmethod
    def _ClaimPhoneAndTraining(followPower: bool = False) -> bool:
        # The phone opens from the game, and Handle context starts in any menu
        BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
        StatusOverlay.Step(Locale.Get("step.assignments"))
        claimedInPhone = _TryPart(Assignments.ClaimMarked, True)
        StatusOverlay.Step(Locale.Get("step.mail"))
        _TryPart(lambda: Mail.ClaimAllMail(False), True)
        StatusOverlay.Step(Locale.Get("step.support_rewards"))
        _TryPart(lambda: SupportCharacter.ClaimRewards(False), True)
        if DailiesSteps.HasAchievements():
            StatusOverlay.Step(Locale.Get("step.achievements"))
            _TryPart(lambda: Achievements.ClaimAchievements(False), True)
        if DailiesSteps.HasNotices():
            StatusOverlay.Step(Locale.Get("step.notices"))
            _TryPart(Notice.ResolveNotices, True)
        else:
            # the notices are what closes the phone
            _TryPart(LeaveMenus, True)

        StatusOverlay.Step(Locale.Get("step.dailies"))
        training = _TryPart(lambda: Dailies.DoDailies(True, followPower), True)
        checkedInGuide, endsInGuide = training or (False, False)
        if not (claimedInPhone or checkedInGuide):
            # opens the phone only for finished dailies, which never end in the guide
            Assignments.ClaimAfterDailies()
        return endsInGuide

    # The Battle Pass, the phone and daily training. An open "Consume 120 Trailblaze Power" card is followed to the Build
    # Target in the guide; True then. Else it ends in the game.
    @classmethod
    def DoDailies(cls) -> bool:
        Logger.Log("--------------------------Launching DoDailies-------------------------------", LogLevel.DEBUG)
        # Handle context starts in any menu
        BackToGame()
        StatusOverlay.Step(Locale.Get("step.battle_pass"))
        _RunPart(BattlePass.Claim)
        # the queue's next step starts from the game
        followPower = not RemoteRuns.IsFollowed()
        endsInGuide = bool(_TryPart(lambda: cls._ClaimPhoneAndTraining(followPower)))
        if not endsInGuide:
            BackToGame()
        Logger.Log("----------------------------Finished DoDailies!-----------------------------", LogLevel.DEBUG)
        return endsInGuide

    # The fights finish daily training cards and Battle Pass missions, so both are claimed after them, also after a
    # failed combat. One stretch: the manager's time limit would otherwise close the app before the claims.
    @classmethod
    def _FightThenClaim(cls, fight) -> None:
        def Combat():
            StatusOverlay.Step(Locale.Get("step.combat"))
            BuildingTarget.Deselect()
            try:
                fight()
            except TeamIncomplete as incomplete:
                GlobalReport.SkipCombat(str(incomplete))

        with Uninterruptible("Farming and dailies"):
            _RunPart(Combat)
            _RestoreBuildingTarget()
            _RunPart(cls._ClaimPhoneAndTraining)
            StatusOverlay.Step(Locale.Get("step.battle_pass"))
            _RunPart(BattlePass.Claim)

    @classmethod
    def _FightPreset(cls) -> None:
        if WeeklyEcho.IsDue():
            _RunPart(cls._FightWeeklyEcho)
            if IsHeld():
                Logger.Log("--- Run time limit reached: the saved stage is not started", LogLevel.WARN)
                return
        StageSelect.OrchestratorUntilExhausted()

    @staticmethod
    def _FightWeeklyEcho() -> None:
        stageID = WeeklyEcho.StageID()
        if stageID == 0:
            GlobalReport.AddItem("error", Locale.Get("stage_select.weekly_echo_not_set"))
            return
        attemptsBefore = GlobalReport.combatAttempts
        try:
            StageSelect.FarmEchoOfWar(stageID)
        except TeamIncomplete as incomplete:
            GlobalReport.SkipCombat(str(incomplete))
        finally:
            attempts = GlobalReport.combatAttempts - attemptsBefore
            if attempts > 0:
                stageName = StageDatabase.GetInstance().GetNameByID(StageType.ECHO_OF_WAR, stageID)
                GlobalReport.AddItem("done", Report.ECHO_OF_WAR, f"{stageName}, {Report.Attempts(attempts)}")

    # The saved stage, then the claims.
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

        cls._FightThenClaim(cls._FightPreset)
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

    # Reads the energy from the guide, picks any stage type in the picker (RunStageSelect), then
    # the combat (StageSelect.Orchestrator) and the claims.
    @classmethod
    def DoDailiesEnergy(cls):

        gameState = State.GetInstance()

        Logger.Log("--------------------------Launching DoDailiesEnergy--------------------------", LogLevel.DEBUG)
        gameState.SetInteractiveAuto(True)

        startTime = TickCount()
        try:
            if not Guide.KeepOpen():
                BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
            Guide.OpenOnTab(GuideTab.SURVIVAL_INDEX)
            readPower, reservedPower = PowerCheck.ReadPowerBar()
            gameState.SetOcrTrailblazePower(readPower)
            gameState.SetReservedPower(reservedPower)
            gameState.SetImmersifiers(Guide.ReadImmersifiers())
            # the refill window reads it when it opens
            gameState.SetOwnedFuel(None)
            # 0 leaves the picker's amount empty
            gameState.SetTrailblazePower(0 if (readPower is None) else readPower)

            # Block until the user confirms the stage picker or closes it.
            StatusOverlay.Step(Locale.Get("step.picking_stage"))
            confirmed = RunStageSelect()
            Logger.Log(f"- Time taken to pick stage: {TickCount() - startTime}ms", LogLevel.VERBOSE)
            # the combat starts in the guide, which is still open
            if confirmed:
                # Always start on an empty Report
                GlobalReport.Clear()
                GlobalReport.ChangeStart(Report.SelectedCombat())
                GlobalReport.SetHeader(Report.CombatHeader())

                cls._FightThenClaim(StageSelect.Orchestrator)

                # End
                Game.EndScreen()

                # Report
                GlobalReport.AddItem("info", Report.MACRO, Report.DAILIES_ENERGY)
                GlobalReport.EndReport()
            else:
                BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
            gameState.SetInteractiveAuto(False)
            Logger.Log("--------------------------Finished DoDailiesEnergy!--------------------------", LogLevel.DEBUG)
        except Exception as e:
            gameState.SetInteractiveAuto(False)
            Logger.Log(str(e), LogLevel.ERROR)
            Logger.Log(traceback.format_exc(), LogLevel.ERROR)
            BackToGame()
            _RestoreBuildingTarget()
            Game.EndScreen("error")
            GlobalReport.AddError(e)
            GlobalReport.EndReport()
