from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation.Guide import Guide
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


class StageSelect:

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
        firstRun = selectedRuns[0] if selectedRuns else "none"

        stageTypeName = StageTypeDatabase.GetInstance().GetNameByID(selectedTypeID)
        stageName = StageDatabase.GetInstance().GetNameByID(selectedTypeID, selectedStageID)
        Logger.Log(f"Combat for: {stageName}({selectedStageID}) in {stageTypeName}({selectedTypeID}) is being done.",
                   LogLevel.INFO)
        Logger.Log(f"Attempts: {selectedAttempts} - Runs: {len(selectedRuns)} - First run power: {firstRun}",
                   LogLevel.INFO)

        cls.SelectStage(selectedTypeID, selectedStageID)

        # nothing was farmed, so a manager run ends as an error
        GlobalReport.AlertOrError(Locale.Get("stage_select.orchestrator_end"))

    # =======================================
    # SelectStage
    # =======================================
    @classmethod
    def SelectStage(cls, selectedTypeID, selectedStageID):
        Logger.Log("--> SelectStage Start", LogLevel.INFO)
        StatusOverlay.Step(Locale.Get("stage_select.step_selecting"))
        Guide.Open()
        Guide.ClickOnTab(GuideTab.SURVIVAL_INDEX)
        if selectedTypeID not in _OPTION_OF_TYPE:
            raise RuntimeError(f"StageTypeSelect selectedTypeID: {selectedTypeID} wasn't found")
        Logger.Log("++++ Selecting " + StageTypeDatabase.GetInstance().GetNameByID(selectedTypeID), LogLevel.INFO)
        Guide.ClickOnStageType(_OPTION_OF_TYPE[selectedTypeID])
        Guide.ClickOnStage(selectedTypeID, selectedStageID)
        Logger.Log("<-- SelectStage End", LogLevel.DEBUG)
