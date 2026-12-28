from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.menus.StageSelectCore import SaveState, StageSelectHooksCore
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import ActivateGame
from automaton_commons.remote.RemoteRuns import RemoteRuns
from automaton_commons.utils.calendar.Reminder import Reminder
from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.screen.ImageLoader import ImageLoader
from hsr_automaton.battle.SupportSetup import SupportSetup
from hsr_automaton.battle.TeamSetup import TeamSetup
from hsr_automaton.gui.RefillModal import AskRefill
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.utils.power.RefillPlan import RefillBudget
from yorha import TargetError

# highest amount the manager's picker sends
AMOUNT_MAX = 9999

# StageSelect: Trailblaze Power math and the HSR hooks of the shared picker flow in StageSelectCore.


class StageSelectHooks(StageSelectHooksCore):
    # The pick the manager sent with this run, taken from RemoteRuns once and kept until RunRemotePick uses it.
    remotePick: dict | None = None

    @staticmethod
    def EnergyLabel() -> str:
        return "Trailblaze Power"

    @classmethod
    def HasRemotePick(cls) -> bool:
        if cls.remotePick is None:
            cls.remotePick = RemoteRuns.TakePick()
        return cls.remotePick is not None

    @classmethod
    def RunRemotePick(cls) -> bool:
        pick = cls.remotePick
        cls.remotePick = None
        return RunRemoteStageSelect(pick)

    @staticmethod
    def BeforePick(preset: bool) -> None:
        Reminder.ShowReminders()

    @staticmethod
    def DefaultAmount(typeID):
        return StageDatabase.GetInstance().GetDefaultEnergy(typeID)

    @staticmethod
    def OnPicked(reply: dict) -> None:
        State.GetInstance().SetQuickFarm(GuiBridge.JsonNum(reply, "quickFarm") == 1)

    # Apply the picked selection: set state, round the Trailblaze Power to whole attempts and split them into runs,
    # then show the confirm box (the remote pick, preview off, skips it). Returns true on OK, false on Cancel.
    @staticmethod
    def ProcessSelection(typeID, stageID, amount, preview: bool = True) -> bool:
        gameState = State.GetInstance()

        Logger.Log("----> ProcessStageSelection Start", LogLevel.DEBUG)

        stageDB = StageDatabase.GetInstance()
        gameState.SetStageTypeID(typeID)
        gameState.SetStageID(stageID)
        gameState.SetRefillBudget(RefillBudget())
        gameState.SetTrailblazePower(stageDB.RoundEnergy(amount, typeID))
        # nobody could answer the refill window on a remote pick
        if preview and (not AskRefill(lambda chosen: stageDB.RoundEnergy(chosen, typeID))):
            Logger.Log("<---- ProcessStageSelection End (refill cancelled)", LogLevel.DEBUG)
            return False

        power = gameState.GetTrailblazePower()
        gameState.SetAttempts(power // stageDB.GetEnergyStepByType(typeID))
        gameState.SetMaxAttempts(stageDB.UnitsPerRun(typeID, stageID))
        gameState.SetRuns(stageDB.SplitEnergy(power, typeID, stageID))

        if preview and (not ShowConfirmMsgBox()):
            SaveState()
            Logger.Log("<---- ProcessStageSelection End (cancelled)", LogLevel.DEBUG)
            return False

        SaveState()
        Logger.Log("<---- ProcessStageSelection End (confirmed)", LogLevel.DEBUG)
        return True


# Nobody is at the PC to pick something else: a type that cannot run now raises, and the macro reports it as an error.
def RunRemoteStageSelect(pick: dict) -> bool:
    typeID = IniValidator.ValidateSavedStageType(pick.get("typeId", 1))
    stageID = IniValidator.ValidateSavedStage(pick.get("stageId", 1), typeID)
    # an invalid amount reads as 0, which rounds up to one attempt
    amount = IniValidator.ValidateNumberOption(pick.get("amount", 0), AMOUNT_MAX)
    Logger.Log(f"----> RunRemoteStageSelect Start (typeId={typeID}, stageId={stageID}, amount={amount})", LogLevel.INFO)

    unavailable = StageDatabase.GetInstance().EnergyUnavailableReason(typeID)
    if unavailable != "":
        raise RuntimeError(f"{StageTypeDatabase.GetInstance().GetNameByID(typeID)}: {unavailable}")

    State.GetInstance().SetQuickFarm(None)
    StageSelectHooks.ProcessSelection(typeID, stageID, amount, preview=False)
    try:
        ActivateGame()
    except TargetError:
        pass
    Logger.Log("<---- RunRemoteStageSelect End", LogLevel.DEBUG)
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
    if gameState.GetQuickFarm():
        rows.append({"label": "Quick Farm", "value": "Enabled"})
    team = TeamSetup.WantedTeam()
    if team != 0:
        rows.append({"label": Locale.Get("battle.team"), "value": str(team)})
    support = SupportSetup.Describe()
    if support != "":
        rows.append({"label": Locale.Get("battle.support"), "value": support})
    details = {
        "image": image,
        "heading": stageDB.GetNameByID(stageTypeID, stageID),
        "subheading": stageTypeDB.GetNameByID(stageTypeID),
        "rows": rows,
    }
    return GuiBridge.Confirm("", "", 0, "", details)
