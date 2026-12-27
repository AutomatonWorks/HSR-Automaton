import os

from automaton_commons.screen.capture.LibScreen import GetGameClientSize
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.utils.storage.FileHelper import FileHelper


# Saves what the game shows next to the log, for a macro that stops on a screen it does not know. Returns the path.
def KeepPicture(fileName: str) -> str:
    from PySide6.QtGui import QImage

    width, height = GetGameClientSize()
    frame = ScreenSnapshot.LiveArea(0, 0, width, height)
    path = os.path.join(os.path.dirname(FileHelper.GetLogFileLocation()), fileName)
    QImage(frame.pixels.tobytes(), frame.width, frame.height, frame.width * 4, QImage.Format.Format_RGB32).save(path)
    return path
