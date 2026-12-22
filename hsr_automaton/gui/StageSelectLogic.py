from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.menus.StageSelectCore import SaveState, StageSelectHooksCore
from automaton_commons.utils.calendar.Reminder import Reminder
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.screen.ImageLoader import ImageLoader
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase
from hsr_automaton.types.State import State

# StageSelect: Trailblaze Power math and the HSR hooks of the shared picker flow in StageSelectCore.


class StageSelectHooks(StageSelectHooksCore):
    @staticmethod
    def EnergyLabel() -> str:
        return "Trailblaze Power"

    @staticmethod
    def BeforePick(preset: bool) -> None:
        Reminder.ShowReminders()

    @staticmethod
    def DefaultAmount(typeID):
        return State.GetInstance().GetTrailblazePower()

    # Apply the picked selection: set state, round the Trailblaze Power to whole attempts and split them into runs,
    # then show the confirm box. Returns true on OK, false on Cancel.
    @staticmethod
    def ProcessSelection(typeID, stageID, amount) -> bool:
        gameState = State.GetInstance()

        Logger.Log("----> ProcessStageSelection Start", LogLevel.DEBUG)

        stageDB = StageDatabase.GetInstance()
        gameState.SetStageTypeID(typeID)
        gameState.SetStageID(stageID)
        power = stageDB.RoundEnergy(amount, typeID)
        gameState.SetTrailblazePower(power)
        gameState.SetAttempts(power // stageDB.GetEnergyStepByType(typeID))
        gameState.SetMaxAttempts(stageDB.UnitsPerRun(typeID, stageID))
        gameState.SetRuns(stageDB.SplitEnergy(power, typeID, stageID))

        if not ShowConfirmMsgBox():
            SaveState()
            Logger.Log("<---- ProcessStageSelection End (cancelled)", LogLevel.DEBUG)
            return False

        SaveState()
        Logger.Log("<---- ProcessStageSelection End (confirmed)", LogLevel.DEBUG)
        return True


# Build the summary rows and show the OK/Cancel confirmation (GuiBridge.Confirm).
# Returns true on OK, false on Cancel.
def ShowConfirmMsgBox() -> bool:
    gameState = State.GetInstance()
    stageTypeDB = StageTypeDatabase.GetInstance()
    stageDB = StageDatabase.GetInstance()

    stageTypeID = gameState.GetStageTypeID()
    stageID = gameState.GetStageID()
    runs = gameState.GetRuns()
    runsList = ", ".join(str(runPower) for runPower in runs)

    image = ""
    try:
        image = ImageLoader.Get(stageDB.GetImageByIDs(stageTypeID, stageID) + ".png")
    except RuntimeError:
        pass

    rows = [
        {"label": "Trailblaze Power", "value": str(gameState.GetTrailblazePower())},
        {"label": "Attempts", "value": str(gameState.GetAttempts())},
        {"label": "Runs", "value": f"{len(runs)} ({runsList})"},
    ]
    details = {
        "image": image,
        "heading": stageDB.GetNameByID(stageTypeID, stageID),
        "subheading": stageTypeDB.GetNameByID(stageTypeID),
        "rows": rows,
    }
    return GuiBridge.Confirm("", "", 0, "", details)
