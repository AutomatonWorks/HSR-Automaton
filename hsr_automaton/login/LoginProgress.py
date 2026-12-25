import os

from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.capture.LibScreen import GetGameClientSize
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.storage.FileHelper import FileHelper
from yorha import TickCount


# The login cannot go on by itself; the message says why.
class LoginStopped(RuntimeError):
    pass


# Ends a login that reaches no new screen for too long, keeping a picture of what it was stuck on.
class LoginProgress:
    STUCK_MS = 600000
    # a round that waited for a person counts as this much at most
    ROUND_MAX_MS = 5000
    PICTURE = "login_stopped.png"

    def __init__(self) -> None:
        self._seenScreens = []
        self._stuckMs = 0
        self._roundAt = TickCount()

    def Check(self, screen) -> None:
        now = TickCount()
        roundMs = min(now - self._roundAt, self.ROUND_MAX_MS)
        self._roundAt = now
        if screen not in self._seenScreens:
            self._seenScreens.append(screen)
            self._stuckMs = 0
            return
        self._stuckMs += roundMs
        if self._stuckMs >= self.STUCK_MS:
            self.StopOnUnknownScreen()

    @classmethod
    def StopOnUnknownScreen(cls) -> None:
        raise LoginStopped(Locale.Get("login.stopped.unknown_screen").replace("{path}", cls._KeepPicture()))

    @classmethod
    def _KeepPicture(cls) -> str:
        from PySide6.QtGui import QImage

        width, height = GetGameClientSize()
        frame = ScreenSnapshot.LiveArea(0, 0, width, height)
        path = os.path.join(os.path.dirname(FileHelper.GetLogFileLocation()), cls.PICTURE)
        QImage(frame.pixels.tobytes(), frame.width, frame.height, frame.width * 4, QImage.Format.Format_RGB32).save(path)
        Logger.Log(f"Unknown screen during the login: {path}", LogLevel.ERROR)
        return path
