from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.hotkeys.Key import Key
from yorha import TickCount

# =======================================
# The bar at the top right of a fight: speed, auto and pause
# =======================================


class LibBattle:
    CHECK_MS = 25
    MARK_VARIATION = 12

    # The two strokes of the pause icon and the gap between them: a white flash fills all three
    PAUSE_LEFT = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "LibBattle.PAUSE_LEFT", {
        Resolution.FHD: [2495, 47, Offset.NONE],
        Resolution.QHD: [3354, 63, Offset.NONE],
    })
    PAUSE_GAP = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "LibBattle.PAUSE_GAP", {
        Resolution.FHD: [2501, 47, Offset.NONE],
        Resolution.QHD: [3362, 63, Offset.NONE],
    })
    PAUSE_RIGHT = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "LibBattle.PAUSE_RIGHT", {
        Resolution.FHD: [2507, 47, Offset.NONE],
        Resolution.QHD: [3370, 63, Offset.NONE],
    })
    # The gold mark under an icon that is on
    SPEED_ON = PixelDef("0xF1D599", Position.R, AspectRatio.U, "LibBattle.SPEED_ON", {
        Resolution.FHD: [2301, 64, Offset.NONE],
        Resolution.QHD: [3095, 85, Offset.NONE],
    })
    AUTO_ON = PixelDef("0xF1D599", Position.R, AspectRatio.U, "LibBattle.AUTO_ON", {
        Resolution.FHD: [2402, 64, Offset.NONE],
        Resolution.QHD: [3229, 85, Offset.NONE],
    })
    # The stroke through the speed icon is brighter than the icon's edge, a normal icon has only background there
    SPEED_STROKE = PixelDef("", Position.R, AspectRatio.U, "LibBattle.SPEED_STROKE", {
        Resolution.FHD: [2296, 41, Offset.NONE],
        Resolution.QHD: [3088, 54, Offset.NONE],
    })
    SPEED_EDGE = PixelDef("", Position.R, AspectRatio.U, "LibBattle.SPEED_EDGE", {
        Resolution.FHD: [2285, 47, Offset.NONE],
        Resolution.QHD: [3073, 63, Offset.NONE],
    })

    # False while the bar is hidden, sliding or fading: nothing else on it counts then
    @classmethod
    def IsBarShown(cls) -> bool:
        return bool(cls.PAUSE_LEFT.Wait(cls.CHECK_MS, 5, False) and cls.PAUSE_RIGHT.Wait(cls.CHECK_MS, 5, False)
                    and (not cls.PAUSE_GAP.Wait(cls.CHECK_MS, 5, False)))

    @classmethod
    def IsAutoOff(cls) -> bool:
        return not cls.AUTO_ON.Wait(cls.CHECK_MS, cls.MARK_VARIATION, False)

    # A struck through icon has no mark either, but the speed is not off then
    @classmethod
    def IsSpeedOff(cls) -> bool:
        if cls.SPEED_ON.Wait(cls.CHECK_MS, cls.MARK_VARIATION, False):
            return False
        return cls._Brightness(cls.SPEED_STROKE) < cls._Brightness(cls.SPEED_EDGE)

    @staticmethod
    def _Brightness(pixelDef) -> float:
        coords = pixelDef.Require().GetCoords()
        color = ScreenSnapshot.PixelGetColor(coords[0], coords[1])
        return (0.299 * (color >> 16)) + (0.587 * ((color >> 8) & 0xFF)) + (0.114 * (color & 0xFF))


# Turns one of the settings back on once it was seen off for OFF_MS without a break
class BattleSetting:
    # Off shows for up to 100 ms when a struck through speed icon becomes normal again
    OFF_MS = 500
    MAX_PRESSES = 5

    def __init__(self, name: str, isOff, getKey) -> None:
        self.name = name
        self._isOff = isOff
        self._getKey = getKey
        self._offSince = None
        self._presses = 0

    def Unseen(self) -> None:
        self._offSince = None

    # False once the key was pressed MAX_PRESSES times without effect
    def KeepOn(self) -> bool:
        if not self._isOff():
            self._offSince = None
            self._presses = 0
            return True
        now = TickCount()
        if self._offSince is None:
            self._offSince = now
        if (now - self._offSince) < self.OFF_MS:
            return True
        if self._presses >= self.MAX_PRESSES:
            return False
        self._presses += 1
        # the key fades the mark in, so the time starts again
        self._offSince = None
        Logger.Log(f"{self.name} is off: switching it on (try {self._presses})", LogLevel.INFO)
        SendKey(self._getKey())
        return True


# Auto and x2 speed of one fight. The game keeps both from fight to fight, so there is rarely anything to do.
class BattleSettings:
    def __init__(self) -> None:
        self._auto = BattleSetting("Auto", LibBattle.IsAutoOff, lambda: Key.BattleAuto)
        self._speed = BattleSetting("x2 speed", LibBattle.IsSpeedOff, lambda: Key.BattleSpeed)
        self._speedGivenUp = False

    # Returns whether the bar is on screen
    def KeepOn(self) -> bool:
        if not LibBattle.IsBarShown():
            self._auto.Unseen()
            self._speed.Unseen()
            return False
        # without auto the fight stands still for good, at normal speed it only takes longer
        if not self._auto.KeepOn():
            raise RuntimeError(Locale.Get("battle.auto_stays_off"))
        if (not self._speedGivenUp) and (not self._speed.KeepOn()):
            self._speedGivenUp = True
            Logger.Log("x2 speed stays off, is Battle speed in the game keys right?", LogLevel.WARN)
        return True
