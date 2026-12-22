"""AccountDetails: what the account selector shows under each HSR account: its preset stage."""

from automaton_commons.gui.ConfigPayloadCore import StageIcon
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.AccountSettings import AccountSettings
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase


def AccountDetails(slot: int) -> dict | None:
    typeID = int(AccountSettings.Read("PresetModeStageTypeID", 0, slot) or 0)
    stageID = int(AccountSettings.Read("PresetModeStageID", 0, slot) or 0)
    if (typeID == 0) or (stageID == 0):
        return None
    # a stage dropped from the database must not keep the selector from opening
    try:
        stageDB = StageDatabase.GetInstance()
        return {"lines": [], "image": StageIcon(stageDB.GetImageByIDs(typeID, stageID)),
                "caption": [StageTypeDatabase.GetInstance().GetNameByID(typeID), stageDB.GetNameByID(typeID, stageID)]}
    except Exception as error:
        Logger.Log(f"Account {slot}: preset stage {typeID}/{stageID} not shown: {error}", LogLevel.WARN)
        return None
