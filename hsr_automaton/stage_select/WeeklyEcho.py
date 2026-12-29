"""WeeklyEcho: the account's switch that lets the preset run spend the week's Echo of War attempts first."""

from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.login.AccountSettings import AccountSettings
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.utils.locks.Lock import Lock


class WeeklyEcho:
    KEY = "WeeklyEcho"
    STAGE_KEY = "WeeklyEchoStageID"

    # The lock opens with the Monday reset and closes with the last attempt, so a missed day is caught up on
    @classmethod
    def IsDue(cls) -> bool:
        return bool(IniValidator.ValidateBool(AccountSettings.Read(cls.KEY, 0))) and Lock.IsUnlocked(Lock.ECHO_OF_WAR)

    # 0 when none is chosen
    @classmethod
    def StageID(cls) -> int:
        stageCount = StageDatabase.GetInstance().CountByTypeID(StageType.ECHO_OF_WAR)
        return IniValidator.ValidateNumberOption(AccountSettings.Read(cls.STAGE_KEY, 0), stageCount)
