from automaton_commons.utils.reporting.ReportCore import ReportCore


class Report(ReportCore):
    MAIL = ReportCore.listPrefix + "Mail"
    ASSIGNMENTS = ReportCore.listPrefix + "Assignments"
    DAILIES_ENERGY = "\n" + ReportCore.comboMacroPrefix + "Do dailies and Trailblaze Power"
    DAILIES_ENERGY_PRESET = "\n" + ReportCore.comboMacroPrefix + "Do dailies and Trailblaze Power (saved stage)"

    # Report about what type of Combat will be done
    @staticmethod
    def SelectedCombat() -> str:
        from hsr_automaton.types.StageDatabase import StageDatabase
        from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase
        from hsr_automaton.types.State import State

        gameState = State.GetInstance()
        stageTypeDB = StageTypeDatabase.GetInstance()
        stageDB = StageDatabase.GetInstance()

        stageTypeID = gameState.GetStageTypeID()
        stageID = gameState.GetStageID()

        msg = "Selected combat for the following:\n"
        msg += ReportCore.listPrefix + "Stage Type: " + str(stageTypeDB.GetNameByID(stageTypeID)) + "\n"
        msg += ReportCore.listPrefix + "Stage: " + str(stageDB.GetNameByID(stageTypeID, stageID)) + "\n"
        msg += ReportCore.listPrefix + "Trailblaze Power: " + str(gameState.GetTrailblazePower())
        return msg


GlobalReport = Report()
