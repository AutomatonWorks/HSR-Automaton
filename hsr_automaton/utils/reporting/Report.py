from automaton_commons.utils.reporting.ReportCore import ReportCore
from automaton_commons.utils.screen.ImageLoader import ImageLoader


class Report(ReportCore):
    DAILIES = "Dailies"
    BATTLEPASS = "BattlePass"
    MAIL = "Mail"
    ASSIGNMENTS = "Assignments"
    NOTICES = "Notices"
    MACRO = "Macro"

    ALREADY_CLAIMED = "already claimed"
    NOTHING_TO_CLAIM = "nothing to claim"
    NOTICES_LEFT = "some notices left"

    DAILIES_ENERGY = "Do dailies and Trailblaze Power"
    DAILIES_ENERGY_PRESET = "Do dailies and Trailblaze Power (saved stage)"
    DAILIES_ONLY = "Do dailies"

    # Report about what type of Combat will be done
    @staticmethod
    def SelectedCombat(ignoreAmount=0) -> str:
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
        if not ignoreAmount:
            msg += ReportCore.listPrefix + "Trailblaze Power: " + str(gameState.GetTrailblazePower())
        return msg

    # Header of the report window: the stage artwork and the Trailblaze Power / attempts / runs rows
    @classmethod
    def CombatHeader(cls, ignoreAmount=0) -> dict:
        from hsr_automaton.types.StageDatabase import StageDatabase
        from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase
        from hsr_automaton.types.State import State

        gameState = State.GetInstance()
        stageDB = StageDatabase.GetInstance()

        stageTypeID = gameState.GetStageTypeID()
        stageID = gameState.GetStageID()

        rows = []
        if not ignoreAmount:
            runs = gameState.GetRuns()
            runsList = ", ".join(str(runPower) for runPower in runs)
            rows.append(cls.RowJson("Trailblaze Power", gameState.GetTrailblazePower()))
            rows.append(cls.RowJson("Attempts", gameState.GetAttempts()))
            rows.append(cls.RowJson("Runs", f"{len(runs)} ({runsList})"))

        image = ""
        try:
            image = ImageLoader.Get(stageDB.GetImageByIDs(stageTypeID, stageID) + ".png")
        except Exception:
            pass

        return {
            "image": image,
            "heading": stageDB.GetNameByID(stageTypeID, stageID),
            "subheading": StageTypeDatabase.GetInstance().GetNameByID(stageTypeID),
            "rows": rows,
        }

    @staticmethod
    def RowJson(label, value) -> dict:
        return {"label": label, "value": str(value)}


GlobalReport = Report()
