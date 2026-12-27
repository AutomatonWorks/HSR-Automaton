import numpy as np

from automaton_commons.LibCommon import Click, ClickWhile
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from yorha import Sleep, TickCount

# =======================================
# "Replenish Trailblaze Power", behind the + next to the power. Only read: a run refills with the stage screen's switch.
# =======================================


class Replenish:
    OPEN_ATTEMPTS = 3
    OPEN_TIMEOUT_MS = 2000
    POLL_MS = 100

    TITLE_AREA = PixelDef("", Position.C, AspectRatio.U, "Replenish.TITLE_AREA", {
        Resolution.FHD: [1040, 330, 1520, 379, Offset.NONE],
        Resolution.QHD: [1400, 440, 2040, 505, Offset.NONE],
    })
    TITLE = OcrMarker(TITLE_AREA, "ocr.replenish_power")
    CANCEL = PixelDef("0xE2E2E2", Position.C, AspectRatio.U, "Replenish.CANCEL", {
        Resolution.FHD: [965, 731, Offset.NONE],
        Resolution.QHD: [1300, 975, Offset.NONE],
    })
    # The counts under the three ways to refill: reserve, Fuel, Stellar Jade
    COUNTS = [
        PixelDef("", Position.C, AspectRatio.U, "Replenish.RESERVED_COUNT", {
            Resolution.FHD: [1096, 549, 1196, 573, Offset.NONE],
            Resolution.QHD: [1475, 732, 1608, 764, Offset.NONE],
        }),
        PixelDef("", Position.C, AspectRatio.U, "Replenish.FUEL_COUNT", {
            Resolution.FHD: [1229, 549, 1330, 573, Offset.NONE],
            Resolution.QHD: [1652, 732, 1786, 764, Offset.NONE],
        }),
        PixelDef("", Position.C, AspectRatio.U, "Replenish.JADE_COUNT", {
            Resolution.FHD: [1363, 549, 1465, 573, Offset.NONE],
            Resolution.QHD: [1831, 732, 1966, 764, Offset.NONE],
        }),
    ]

    # Something that is used up is left out, and the other two stand closer to the middle
    COUNTS_OF_TWO = [
        PixelDef("", Position.C, AspectRatio.U, "Replenish.FIRST_OF_TWO", {
            Resolution.FHD: [1162, 549, 1263, 573, Offset.NONE],
            Resolution.QHD: [1563, 732, 1697, 764, Offset.NONE],
        }),
        PixelDef("", Position.C, AspectRatio.U, "Replenish.SECOND_OF_TWO", {
            Resolution.FHD: [1297, 549, 1397, 573, Offset.NONE],
            Resolution.QHD: [1742, 732, 1876, 764, Offset.NONE],
        }),
    ]

    # From the guide's Survival Index, and back there. None when unread. reserved: the reserve the guide shows, or None.
    @classmethod
    def ReadFuel(cls, reserved):
        Logger.Log("+=+=+ ReadFuel +=+=+", LogLevel.VERBOSE)
        openButton = PowerCheck.LocateRefillButton()
        if openButton is None:
            return None
        if not cls._Open(openButton):
            Logger.Log(">>> The Replenish dialog did not open, Fuel is unread.", LogLevel.ERROR)
            return None
        # the dialog fades in
        Sleep(300)
        fuel = cls._ReadCounts(reserved)
        ClickWhile(cls.CANCEL, cls.CANCEL, 300, retryMs=1000)
        # the guide fades back in
        Sleep(300)
        Logger.Log(f">>> Fuel parsed: {fuel}", LogLevel.ERROR if (fuel is None) else LogLevel.DEBUG)
        return fuel

    # The game can lose the click right after the picker gave it the focus back
    @classmethod
    def _Open(cls, openButton) -> bool:
        for attempt in range(1, cls.OPEN_ATTEMPTS + 1):
            Click(openButton)
            if cls._WaitForTitle():
                return True
            Logger.Log(f"The Replenish dialog did not open on click {attempt}", LogLevel.DEBUG)
        return False

    # The reserve is known, so it tells which items are shown
    @classmethod
    def _ReadCounts(cls, reserved):
        if reserved != 0:
            counts = PowerCheck.VoteNumbers(cls._JoinedCounts(cls.COUNTS)) or ()
            if (len(counts) == 3) and (reserved in (None, counts[0])):
                return counts[1]
        if reserved is None:
            return None
        counts = PowerCheck.VoteNumbers(cls._JoinedCounts(cls.COUNTS_OF_TWO)) or ()
        if len(counts) != 2:
            return None
        if reserved == 0:
            return counts[0]
        return 0 if (counts[0] == reserved) else None

    @classmethod
    def _WaitForTitle(cls) -> bool:
        start = TickCount()
        while (TickCount() - start) < cls.OPEN_TIMEOUT_MS:
            if cls.CANCEL.Wait(cls.POLL_MS) and cls.TITLE.IsOnScreen():
                return True
            Sleep(cls.POLL_MS)
        return False

    # Side by side, because the OCR skips a short number that stands alone
    @classmethod
    def _JoinedCounts(cls, countDefs):
        strips = []
        for count in countDefs:
            area = count.Require()
            left, top = area.GetTopLeftCoords()
            right, bottom = area.GetBottomRightCoords()
            strips.append(ScreenSnapshot.AreaPixels(left, top, right - left, bottom - top))
        return np.hstack([strip[:min(len(other) for other in strips)] for strip in strips])
