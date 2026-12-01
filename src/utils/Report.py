from automaton_commons.utils.ReportCore import ReportCore


class Report(ReportCore):
    MAIL = ReportCore.listPrefix + "Mail"
    ASSIGNMENTS = ReportCore.listPrefix + "Assignments"
    FULL_AUTO = "\n" + ReportCore.comboMacroPrefix + "Interactive Auto"
    PRESET_AUTO = "\n" + ReportCore.comboMacroPrefix + "Preset Auto"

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
