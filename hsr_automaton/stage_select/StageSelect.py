from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.remote.Uninterruptible import Uninterruptible
from automaton_commons.screen.navigation.ScreenNav import BackToScreen
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.battle.modes.QuickFarm import QuickFarm
from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
from hsr_automaton.stage_select.StageLoadout import StageLoadout
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.power.CouponPlan import CouponPlan
from hsr_automaton.utils.reporting.Report import GlobalReport

# Survival Index option of each stage type, as the guide lists them
_OPTION_OF_TYPE = {
    StageType.ORNAMENT_EXTRACTION: SurvivalIndexOption.ORNAMENT_EXTRACTION,
    StageType.CALYX_GOLD: SurvivalIndexOption.CALYX_GOLD,
    StageType.CALYX_CRIMSON: SurvivalIndexOption.CALYX_CRIMSON,
    StageType.STAGNANT_SHADOW: SurvivalIndexOption.STAGNANT_SHADOW,
    StageType.CAVERN_OF_CORROSION: SurvivalIndexOption.CAVERN_OF_CORROSION,
    StageType.ECHO_OF_WAR: SurvivalIndexOption.ECHO_OF_WAR,
}


class StageSelect(StageLoadout):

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

        if cls._IsNotAutomated(selectedTypeID):
            return

        stageTypeName = StageTypeDatabase.GetInstance().GetNameByID(selectedTypeID)
        stageName = StageDatabase.GetInstance().GetNameByID(selectedTypeID, selectedStageID)
        Logger.Log(f"Combat for: {stageName}({selectedStageID}) in {stageTypeName}({selectedTypeID}) is being done.",
                   LogLevel.INFO)
        Logger.Log(f"Attempts: {selectedAttempts} - Runs: {len(selectedRuns)} - First run power: {firstRunPower}",
                   LogLevel.INFO)

        farmed, isDone = cls.RunQuickFarm(selectedTypeID, selectedStageID, selectedAttempts, gameState.GetQuickFarm())
        if isDone:
            return

        cls.SelectStage(selectedTypeID, selectedStageID)
        # only the first run: the later ones start from the screen after a fight
        firstAttempts = firstRunPower // StageDatabase.GetInstance().GetEnergyStepByType(selectedTypeID)
        if not cls.PrepareRun(selectedTypeID, min(firstAttempts, selectedAttempts - farmed)):
            return

        # nothing was farmed, so a manager run ends as an error
        GlobalReport.AlertOrError(Locale.Get("stage_select.orchestrator_end"))

    # The saved stage: as many attempts as the power covers, up to a full run
    @classmethod
    def OrchestratorUntilExhausted(cls):
        gameState = State.GetInstance()

        selectedTypeID = int(gameState.GetStageTypeID())
        selectedStageID = int(gameState.GetStageID())
        stageDB = StageDatabase.GetInstance()

        if cls._IsNotAutomated(selectedTypeID):
            return

        if cls.RunQuickFarm(selectedTypeID, selectedStageID)[1]:
            return

        cls.SelectStage(selectedTypeID, selectedStageID)
        if not cls.PrepareRun(selectedTypeID, stageDB.UnitsPerRun(selectedTypeID, selectedStageID)):
            return

        # TODO: combat
        stageName = stageDB.GetNameByID(selectedTypeID, selectedStageID)
        stageTypeName = StageTypeDatabase.GetInstance().GetNameByID(selectedTypeID)
        GlobalReport.AlertOrError(Locale.Get("preset.combat_placeholder").replace("{stage}", stageName)
                                  .replace("{type}", stageTypeName))

    # TODO: Echo of War: its row in the guide, its attempts and its weekly lock
    @staticmethod
    def _IsNotAutomated(selectedTypeID) -> bool:
        if selectedTypeID != StageType.ECHO_OF_WAR:
            return False
        GlobalReport.AlertOrError(Locale.Get("stage_select.echo_of_war_unavailable"))
        return True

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
    # False when the stage cannot be run, the reason is in the report then.
    @classmethod
    def PrepareRun(cls, selectedTypeID, wantedAttempts) -> bool:
        # TODO: Echo of War, together with its weekly lock
        if selectedTypeID == StageType.ECHO_OF_WAR:
            return True
        StatusOverlay.Step(Locale.Get("stage_select.step_attempts"))
        cls.RequireStageScreen(selectedTypeID)
        if (selectedTypeID == StageType.ORNAMENT_EXTRACTION) and (not cls.HasSaveFile()):
            return cls._CannotRun("stage_select.no_save_file")

        cls.DisableQuickRefill()
        affordable = cls.AffordableAttempts(selectedTypeID)
        if affordable == 0:
            return cls._CannotRun("stage_select.no_power")
        if affordable < wantedAttempts:
            Logger.Log(f"Only {affordable} of {wantedAttempts} attempts are covered by the current power.", LogLevel.WARN)
        cls.SelectAttempts(selectedTypeID, min(wantedAttempts, affordable))
        return True

    @staticmethod
    def _CannotRun(messageKey) -> bool:
        problem = Locale.Get(messageKey)
        Logger.Log(problem, LogLevel.ERROR)
        GlobalReport.AddItem("error", problem)
        return False

    # =======================================
    # SelectStage
    # =======================================
    @classmethod
    def SelectStage(cls, selectedTypeID, selectedStageID):
        Logger.Log("--> SelectStage Start", LogLevel.INFO)
        cls._OpenStageList(selectedTypeID)
        Guide.ClickOnStage(selectedTypeID, selectedStageID)
        Logger.Log("<-- SelectStage End", LogLevel.DEBUG)

    @classmethod
    def _OpenStageList(cls, selectedTypeID):
        StatusOverlay.Step(Locale.Get("stage_select.step_selecting"))
        Guide.OpenOnTab(GuideTab.SURVIVAL_INDEX)
        if selectedTypeID not in _OPTION_OF_TYPE:
            raise RuntimeError(f"StageTypeSelect selectedTypeID: {selectedTypeID} wasn't found")
        Logger.Log("++++ Selecting " + StageTypeDatabase.GetInstance().GetNameByID(selectedTypeID), LogLevel.INFO)
        Guide.ClickOnStageType(_OPTION_OF_TYPE[selectedTypeID])
