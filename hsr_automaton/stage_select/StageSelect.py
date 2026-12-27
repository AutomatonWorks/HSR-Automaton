from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.remote.Uninterruptible import IsHeld, Uninterruptible
from automaton_commons.screen.navigation.ScreenNav import BackToScreen
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.battle.Battle import Battle
from hsr_automaton.battle.modes.QuickFarm import QuickFarm
from hsr_automaton.battle.PostBattle import PostBattle
from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
from hsr_automaton.stage_select.EchoAttempts import EchoAttempts
from hsr_automaton.stage_select.StageRefill import StageRefill
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.power.CouponPlan import CouponPlan
from hsr_automaton.utils.reporting.Report import GlobalReport
from yorha import Checkpoint

# Survival Index option of each stage type, as the guide lists them
_OPTION_OF_TYPE = {
    StageType.ORNAMENT_EXTRACTION: SurvivalIndexOption.ORNAMENT_EXTRACTION,
    StageType.CALYX_GOLD: SurvivalIndexOption.CALYX_GOLD,
    StageType.CALYX_CRIMSON: SurvivalIndexOption.CALYX_CRIMSON,
    StageType.STAGNANT_SHADOW: SurvivalIndexOption.STAGNANT_SHADOW,
    StageType.CAVERN_OF_CORROSION: SurvivalIndexOption.CAVERN_OF_CORROSION,
    StageType.ECHO_OF_WAR: SurvivalIndexOption.ECHO_OF_WAR,
}


class StageSelect(StageRefill):

    # =======================================
    # StageTypeSelect
    # =======================================

    @classmethod
    def Orchestrator(cls):
        gameState = State.GetInstance()

        selectedTypeID = int(gameState.GetStageTypeID())
        selectedStageID = int(gameState.GetStageID())
        selectedAttempts = gameState.GetAttempts()
        selectedRuns = gameState.GetRuns()
        firstRunPower = selectedRuns[0]

        stageTypeName = StageTypeDatabase.GetInstance().GetNameByID(selectedTypeID)
        stageName = StageDatabase.GetInstance().GetNameByID(selectedTypeID, selectedStageID)
        Logger.Log(f"Combat for: {stageName}({selectedStageID}) in {stageTypeName}({selectedTypeID}) is being done.",
                   LogLevel.INFO)
        Logger.Log(f"Attempts: {selectedAttempts} - Runs: {len(selectedRuns)} - First run power: {firstRunPower}",
                   LogLevel.INFO)

        farmed, isDone = cls.RunQuickFarm(selectedTypeID, selectedStageID, selectedAttempts, gameState.GetQuickFarm())
        # coupons only farm what the power covers, the planned refill is still to be fought
        if isDone and (gameState.GetRefillBudget().IsEmpty() or (farmed >= selectedAttempts) or IsHeld()):
            return

        if not cls.SelectStage(selectedTypeID, selectedStageID):
            return
        # the first run is a full one unless it is the only one
        attemptsPerRun = firstRunPower // StageDatabase.GetInstance().GetEnergyStepByType(selectedTypeID)
        cls.RunFights(selectedTypeID, attemptsPerRun, selectedAttempts - farmed)

    # The saved stage: as many attempts as the power covers
    @classmethod
    def OrchestratorUntilExhausted(cls):
        gameState = State.GetInstance()

        selectedTypeID = int(gameState.GetStageTypeID())
        selectedStageID = int(gameState.GetStageID())
        stageDB = StageDatabase.GetInstance()

        if not StageTypeDatabase.GetInstance().PresetAllowed(selectedTypeID):
            GlobalReport.AlertOrError(Locale.Get("stage_select.preset_echo_of_war"))
            return

        if cls.RunQuickFarm(selectedTypeID, selectedStageID)[1]:
            return

        if not cls.SelectStage(selectedTypeID, selectedStageID):
            return
        cls.RunFights(selectedTypeID, stageDB.UnitsPerRun(selectedTypeID, selectedStageID))

    # Fights from the stage screen until the wanted attempts are done, None means all the power covers
    @classmethod
    def RunFights(cls, selectedTypeID, attemptsPerRun, wantedAttempts=None) -> None:
        attemptsDone = 0
        isRefillPlanned = not State.GetInstance().GetRefillBudget().IsEmpty()
        attempts = cls.PrepareRun(selectedTypeID, cls._NextAttempts(attemptsPerRun, wantedAttempts, attemptsDone))
        if attempts == 0:
            return
        GlobalReport.StartCombat()
        with Uninterruptible("Farming"):
            Battle.Start()
            while True:
                Checkpoint()
                Battle.WaitForResult()
                attemptsDone += attempts
                GlobalReport.AddCombatRun(attempts)
                if selectedTypeID == StageType.ECHO_OF_WAR:
                    EchoAttempts.AddUsed(attempts)
                nextAttempts, isRefillNeeded = cls._AttemptsAfterFight(selectedTypeID, attemptsPerRun, wantedAttempts,
                                                                       attemptsDone)
                # only the stage screen shows what a refill takes and what is left of the week
                isStageScreenNeeded = isRefillNeeded or (selectedTypeID == StageType.ECHO_OF_WAR)
                if (nextAttempts > 0) and (nextAttempts == attempts) and (not isStageScreenNeeded):
                    PostBattle.OneMoreTime()
                    continue
                PostBattle.Exit()
                attempts = cls.PrepareRun(selectedTypeID, nextAttempts) if (nextAttempts > 0) else 0
                if attempts == 0:
                    if isRefillPlanned:
                        cls._LeaveQuickRefillOff(selectedTypeID)
                    return
                Battle.Start()

    # On the stage screen after the last fight: the game remembers the switch for whoever plays next
    @classmethod
    def _LeaveQuickRefillOff(cls, selectedTypeID) -> None:
        hasSlider = True
        if selectedTypeID == StageType.ECHO_OF_WAR:
            left = EchoAttempts.CheckStage()
            hasSlider = (left != 1)
            if left == 0:
                # the switch is gone here, but it is the same one on every stage
                BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
                selectedTypeID = StageType.CALYX_GOLD
                cls.SelectStage(selectedTypeID, 1)
        if hasSlider:
            cls.RequireStageScreen(selectedTypeID)
        cls.DisableQuickRefill(hasSlider)

    @staticmethod
    def _NextAttempts(attemptsPerRun, wantedAttempts, attemptsDone) -> int:
        return attemptsPerRun if (wantedAttempts is None) else min(attemptsPerRun, wantedAttempts - attemptsDone)

    # On the result screen, which shows the power that is left. 0 ends the farming. Also whether that needs a refill.
    @classmethod
    def _AttemptsAfterFight(cls, selectedTypeID, attemptsPerRun, wantedAttempts, attemptsDone) -> tuple[int, bool]:
        nextAttempts = cls._NextAttempts(attemptsPerRun, wantedAttempts, attemptsDone)
        if selectedTypeID == StageType.ECHO_OF_WAR:
            nextAttempts = min(nextAttempts, EchoAttempts.Left())
        if nextAttempts == 0:
            return 0, False
        if IsHeld():
            Logger.Log(f"--- Run time limit reached: stopping after {attemptsDone} attempts", LogLevel.WARN)
            return 0, False
        affordable = cls.AffordableAttempts(selectedTypeID)
        budget = State.GetInstance().GetRefillBudget()
        if (affordable < nextAttempts) and (not budget.IsEmpty()):
            refilled = min(nextAttempts, cls.AffordableAttempts(selectedTypeID, budget.Power()))
            if refilled > affordable:
                return refilled, True
        if (affordable < nextAttempts) and (wantedAttempts is not None):
            Logger.Log(f"Only {affordable} of {nextAttempts} attempts are covered by the current power.", LogLevel.WARN)
        return min(nextAttempts, affordable), False

    # Farms the stage with coupons where the game allows it. choice is the picker's toggle, None lets the lock decide.
    # Returns the attempts farmed and whether nothing is left to fight.
    @classmethod
    def RunQuickFarm(cls, selectedTypeID, selectedStageID, wantedAttempts=None, choice=None) -> tuple[int, bool]:
        plan = CouponPlan(choice)
        if not (StageTypeDatabase.GetInstance().AllowsQuickFarm(selectedTypeID) and plan.isWanted):
            return 0, False
        cls._OpenStageList(selectedTypeID)
        openButton = [Guide.QUICK_FARM_BTN.Require().GetCoords()[0],
                      Guide.LocateStageButtons(selectedTypeID, selectedStageID)]
        with Uninterruptible("Farming"):
            farmed, isDone = QuickFarm.DoQuickFarm(selectedTypeID, openButton, plan, wantedAttempts)
        # only a reopened guide has its lists back at the top
        BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
        return farmed, isDone

    # Sets the attempts of the opened stage, fewer than wanted when the power does not cover them.
    # Returns the attempts set, 0 when the stage cannot be run: the reason is in the report then.
    @classmethod
    def PrepareRun(cls, selectedTypeID, wantedAttempts) -> int:
        StatusOverlay.Step(Locale.Get("stage_select.step_attempts"))
        hasSlider = True
        if selectedTypeID == StageType.ECHO_OF_WAR:
            left = EchoAttempts.CheckStage()
            if left == 0:
                return cls._CannotRun("stage_select.no_echo_attempts")
            wantedAttempts = min(wantedAttempts, left)
            # the last attempt of the week has nothing to set
            hasSlider = (left > 1)
        if hasSlider:
            cls.RequireStageScreen(selectedTypeID)
        if (selectedTypeID == StageType.ORNAMENT_EXTRACTION) and (not cls.HasSaveFile()):
            return cls._CannotRun("stage_select.no_save_file")

        affordable = cls.AffordableAttempts(selectedTypeID)
        refilledAttempts = cls.RefillAttempts(selectedTypeID, wantedAttempts, affordable)
        if refilledAttempts > affordable:
            try:
                cls.EnableQuickRefill(selectedTypeID, hasSlider)
                if hasSlider:
                    cls.SelectAttempts(selectedTypeID, refilledAttempts)
                cls.TakeRefill(selectedTypeID, refilledAttempts, hasSlider)
            except Exception:
                cls.DisableQuickRefill(hasSlider)
                raise
            return refilledAttempts

        cls.DisableQuickRefill(hasSlider)
        if affordable == 0:
            return cls._CannotRun("stage_select.no_power")
        if affordable < wantedAttempts:
            Logger.Log(f"Only {affordable} of {wantedAttempts} attempts are covered by the current power.", LogLevel.WARN)
        attempts = min(wantedAttempts, affordable)
        if hasSlider:
            cls.SelectAttempts(selectedTypeID, attempts)
        return attempts

    @staticmethod
    def _CannotRun(messageKey) -> int:
        problem = Locale.Get(messageKey)
        Logger.Log(problem, LogLevel.ERROR)
        GlobalReport.AddItem("error", problem)
        return 0

    # =======================================
    # SelectStage
    # =======================================
    # False when the stage cannot be run: the reason is in the report then
    @classmethod
    def SelectStage(cls, selectedTypeID, selectedStageID) -> bool:
        Logger.Log("--> SelectStage Start", LogLevel.INFO)
        cls._OpenStageList(selectedTypeID)
        if (selectedTypeID == StageType.ECHO_OF_WAR) and (EchoAttempts.CheckList() == 0):
            cls._CannotRun("stage_select.no_echo_attempts")
            return False
        Guide.ClickOnStage(selectedTypeID, selectedStageID)
        Logger.Log("<-- SelectStage End", LogLevel.DEBUG)
        return True

    @classmethod
    def _OpenStageList(cls, selectedTypeID):
        StatusOverlay.Step(Locale.Get("stage_select.step_selecting"))
        Guide.OpenOnTab(GuideTab.SURVIVAL_INDEX)
        if selectedTypeID not in _OPTION_OF_TYPE:
            raise RuntimeError(f"StageTypeSelect selectedTypeID: {selectedTypeID} wasn't found")
        Logger.Log("++++ Selecting " + StageTypeDatabase.GetInstance().GetNameByID(selectedTypeID), LogLevel.INFO)
        Guide.ClickOnStageType(_OPTION_OF_TYPE[selectedTypeID])
