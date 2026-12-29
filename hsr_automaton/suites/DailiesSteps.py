"""DailiesSteps: which optional parts of the dailies the active account wants. Started by hand they always run."""

from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.login.AccountSettings import AccountSettings


class DailiesSteps:
    ACHIEVEMENTS_KEY = "AchievementsInDailies"
    NOTICES_KEY = "NoticesInDailies"

    @classmethod
    def HasAchievements(cls) -> bool:
        return bool(IniValidator.ValidateBool(AccountSettings.Read(cls.ACHIEVEMENTS_KEY, 0)))

    @classmethod
    def HasNotices(cls) -> bool:
        return bool(IniValidator.ValidateBool(AccountSettings.Read(cls.NOTICES_KEY, 0)))
