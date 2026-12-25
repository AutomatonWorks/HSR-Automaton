import re

from automaton_commons.screen.capture.LibOCR import SCAN_TRANSFORMS, LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset


class PowerCheck:
    # The readout digits are tried at their own size first, the usual sweep is the fallback.
    POWER_TRANSFORMS = ({"scale": 1},) + SCAN_TRANSFORMS

    # Three digits after the slash: the Immersifiers ("4/12") stand in the same band.
    POWER_PATTERN = r"(?<!\d)(\d{1,4})\s*/\s*\d{3}(?!\d)"

    # Color is unused (OCR, not PixelSearch). The band takes in both places of the readout: the Immersifiers push it
    # to the left on the options that show them. The FHD row is the QHD one scaled from the right edge.
    POWER_AREA = PixelDef("", Position.R, AspectRatio.U, "PowerCheck.POWER_AREA", {
        Resolution.FHD: [2035, 50, 2400, 82, Offset.NONE],
        Resolution.QHD: [2740, 67, 3227, 109, Offset.NONE],
    })

    @classmethod
    def ReadPower(cls):
        """The current power as an int, None when unread."""
        Logger.Log("+=+=+ ReadPower +=+=+", LogLevel.DEBUG)
        area = cls.POWER_AREA.Get()
        if not area:
            Logger.Log(">>> Power: game window unavailable.", LogLevel.ERROR)
            return None

        c1 = area.GetTopLeftCoords()
        c2 = area.GetBottomRightCoords()
        x = c1[0]
        y = c1[1]
        w = c2[0] - c1[0]
        h = c2[1] - c1[1]
        Logger.Log(f">>> Power OCR band: [{x},{y}] {w}x{h}", LogLevel.DEBUG)
        # LibOCR.Highlight(x, y, w, h, 250, "Red", 1)

        result = LibOCR.Scan(x, y, w, h, cls.POWER_PATTERN, cls.POWER_TRANSFORMS)
        if result:
            Logger.Log(f">>> Power OCR raw: '{result.text}'", LogLevel.DEBUG)
            m = re.search(cls.POWER_PATTERN, result.text)
            if m:
                power = int(m.group(1))
                Logger.Log(f">>> Power parsed: {power}", LogLevel.DEBUG)
                return power
        # No leftmost-number fallback like ZZZ has: a lost slash merges both numbers ("208300"),
        # so a guess would be wrong without any sign of it.
        Logger.Log(">>> OCR Read Power error!!!", LogLevel.ERROR)
        return None
