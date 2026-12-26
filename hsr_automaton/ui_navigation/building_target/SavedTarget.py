import os
import zipfile

import numpy as np

from automaton_commons.LibCommon import ServerTime
from automaton_commons.screen.capture.LibScreen import GetGameClientSize
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.AccountSettings import AccountSettings
from automaton_commons.utils.storage.FileHelper import FileHelper
from yorha import FormatTime


class SavedTarget:
    """The building target a run removed, on disk per account until it is set again."""

    # the account whose target this run removed: its file counts even when the run crosses the daily reset
    _openAccount = None

    def __init__(self, portrait, x: int, names: list[str]) -> None:
        self.portrait = portrait
        self.x = x
        self.names = names

    @staticmethod
    def _Path() -> str:
        return os.path.join(FileHelper.dataDir, f"BuildingTarget-{AccountSettings.GetActive()}.npz")

    def Save(self) -> None:
        path = self._Path()
        temporary = path + ".tmp"
        with open(temporary, "wb") as file:
            np.savez(file, portrait=self.portrait, x=self.x, names=np.array(self.names, dtype=str), size=GetGameClientSize(),
                     savedAt=FormatTime("", "yyyyMMddHHmmss"))
        os.replace(temporary, path)
        SavedTarget._openAccount = AccountSettings.GetActive()

    @classmethod
    def Delete(cls) -> None:
        if os.path.exists(cls._Path()):
            os.remove(cls._Path())

    # None without a usable one; an outdated or broken file is deleted
    @classmethod
    def Load(cls) -> SavedTarget | None:
        isFromThisRun = (cls._openAccount == AccountSettings.GetActive())
        cls._openAccount = None
        if not os.path.exists(cls._Path()):
            return None
        try:
            with np.load(cls._Path(), allow_pickle=False) as data:
                saved = cls(data["portrait"], int(data["x"]), data["names"].tolist())
                size = data["size"].tolist()
                savedAt = str(data["savedAt"])
        except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile) as error:
            cls._Discard(f"unreadable ({error})")
            return None
        if size != list(GetGameClientSize()):
            cls._Discard("from another resolution")
            return None
        if (not isFromThisRun) and (FormatTime("", "yyyyMMddHHmmss") >= ServerTime.NextReset(savedAt)):
            cls._Discard("from before the daily reset")
            return None
        return saved

    @classmethod
    def _Discard(cls, reason: str) -> None:
        Logger.Log(f"The saved Building Target is {reason}, dropping it.", LogLevel.WARN)
        cls.Delete()
