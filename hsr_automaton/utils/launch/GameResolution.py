"""GameResolution: the size HSR keeps for itself and opens at, whatever size the launch arguments ask for."""

import json
import ntpath
import winreg

from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.launch.LaunchDisplay import LaunchDisplay


class GameResolution:
    # Unity appends a hash of the name
    VALUE = "GraphicsSettings_PCResolution_h431323223"

    # Before the game starts: it reads the value then. "Last used" leaves it alone.
    @classmethod
    def Apply(cls, gameExe: str) -> None:
        size = LaunchDisplay.Resolution()
        if size is None:
            return
        try:
            with open(ntpath.splitext(gameExe)[0] + "_Data\\app.info", encoding="utf-8-sig") as file:
                company, product = file.read().splitlines()[:2]
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"Software\\{company}\\{product}", 0,
                                winreg.KEY_READ | winreg.KEY_WRITE) as key:
                saved, kind = winreg.QueryValueEx(key, cls.VALUE)
                stored = json.loads(saved.rstrip(b"\0"))
                wanted = {**stored, "width": size[0], "height": size[1], "isFullScreen": cls._IsFullScreen(size, stored)}
                if wanted != stored:
                    winreg.SetValueEx(key, cls.VALUE, 0, kind, json.dumps(wanted, separators=(",", ":")).encode() + b"\0")
                    Logger.Log(f"Launch resolution: the game had {stored}, now {wanted}", LogLevel.DEBUG)
        except (OSError, ValueError) as error:
            # a game that never ran has nothing stored
            Logger.Log(f"Launch resolution: the game's own size was not changed: {error}", LogLevel.WARN)

    # Fullscreen would stretch a smaller size over the monitor
    @staticmethod
    def _IsFullScreen(size, stored) -> bool:
        if size == LaunchDisplay._MonitorSize():
            return True
        return (not LaunchDisplay.Borderless()) and bool(stored.get("isFullScreen"))
