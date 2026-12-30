import re

from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.capture.LibOCR import SCAN_TRANSFORMS, LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.locks.Lock import Lock
from yorha import Sleep, TickCount

# =======================================
# The weekly attempts of Echo of War. The game shows what is left, the lock counts what is used.
# =======================================


class EchoAttempts:
    LEFT_PATTERN = rf"(?<!\d)([0-{Lock.ECHO_OF_WAR_MAX}])\s*/\s*{Lock.ECHO_OF_WAR_MAX}(?!\d)"
    TRANSFORMS = ({"scale": 1},) + SCAN_TRANSFORMS
    READ_TIMEOUT_MS = 10000
    POLL_MS = 250

    # "This week's reward claims: 3/3", above the stage list while that is at its top
    LIST_AREA = PixelDef("", Position.C, AspectRatio.U, "EchoAttempts.LIST_AREA", {
        Resolution.FHD: [1206, 320, 1550, 400, Offset.NONE],
        Resolution.QHD: [1621, 427, 2080, 533, Offset.NONE],
    })
    # The number while it is a red 0, which the OCR skips
    LIST_NONE_LEFT = PixelDef("0xEB4D4D", Position.C, AspectRatio.U, "EchoAttempts.LIST_NONE_LEFT", {
        Resolution.FHD: [1212, 355, 1241, 393, Offset.NONE],
        Resolution.QHD: [1630, 474, 1668, 524, Offset.NONE],
    })
    # "Remaining Echo of War attempts this week: 3/3"
    STAGE_AREA = PixelDef("", Position.R, AspectRatio.U, "EchoAttempts.STAGE_AREA", {
        Resolution.FHD: [1780, 760, 2380, 791, Offset.STAGE_PANEL_MIDDLE],
        Resolution.QHD: [2400, 1014, 3200, 1054, Offset.STAGE_PANEL_MIDDLE],
    })

    # What is left by our own count
    @staticmethod
    def Left() -> int:
        return Lock.ECHO_OF_WAR_MAX - Lock.count(Lock.ECHO_OF_WAR)

    @classmethod
    def CheckList(cls) -> int:
        return cls._Check(cls.LIST_AREA, (0,))

    # The line stands higher while the cost line of a refill shows, and lower with one attempt or none left
    @classmethod
    def CheckStage(cls) -> int:
        return cls._Check(cls.STAGE_AREA, cls._StageRaises())

    # The attempts the stage screen shows, None when that screen is not there
    @classmethod
    def ReadStage(cls):
        return cls._WaitForLeft(cls.STAGE_AREA, cls._StageRaises())

    @staticmethod
    def _StageRaises() -> tuple:
        noSlider = Offset.NO_SLIDER.Get()
        costLine = Offset.COST_LINE.Get()
        return (0, -noSlider, -Offset.NO_ATTEMPTS.Get(), costLine, costLine - noSlider)

    @classmethod
    def AddUsed(cls, attempts) -> None:
        cls._SetUsed(Lock.count(Lock.ECHO_OF_WAR) + attempts)

    # Returns what is left. The game's number replaces ours, which misses what was played by hand.
    @classmethod
    def _Check(cls, areaDef, raises) -> int:
        left = cls._WaitForLeft(areaDef, raises)
        if left is None:
            Logger.Log(f"Echo of War: the weekly attempts could not be read, ours says {cls.Left()} left", LogLevel.WARN)
            return cls.Left()
        if left != cls.Left():
            Logger.Log(f"Echo of War: the game has {left} attempts left, ours said {cls.Left()}", LogLevel.INFO)
        cls._SetUsed(Lock.ECHO_OF_WAR_MAX - left)
        return left

    @staticmethod
    def _SetUsed(used) -> None:
        Lock.SetCount(Lock.ECHO_OF_WAR, used, "run")
        Logger.Log(f"Echo of War: {Lock.count(Lock.ECHO_OF_WAR)}/{Lock.ECHO_OF_WAR_MAX} attempts used this week",
                   LogLevel.INFO)

    @classmethod
    def _WaitForLeft(cls, areaDef, raises):
        start = TickCount()
        while (TickCount() - start) < cls.READ_TIMEOUT_MS:
            for raisedBy in raises:
                left = cls._ReadLeft(areaDef, raisedBy)
                if left is not None:
                    return left
            Sleep(cls.POLL_MS)
        return None

    @classmethod
    def _ReadLeft(cls, areaDef, raisedBy):
        area = areaDef.Require()
        x1, y1 = area.GetTopLeftCoords()
        x2, y2 = area.GetBottomRightCoords()
        result = LibOCR.Scan(x1, y1 - raisedBy, x2 - x1, y2 - y1, cls.LEFT_PATTERN, cls.TRANSFORMS)
        count = re.search(cls.LEFT_PATTERN, result.text) if result else None
        if count:
            return int(count.group(1))
        isListShown = bool(result) and LibOCR.NameMatches(result.text, Locale.Get("ocr.echo_claims"))
        return 0 if (isListShown and cls.LIST_NONE_LEFT.Wait(25, 10)) else None
