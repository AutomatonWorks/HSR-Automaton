import re
from collections import Counter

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
    IMMERSIFIER_PATTERN = r"(?<!\d)(\d{1,2})\s*/\s*\d{2}(?!\d)"

    # No leading zero: a cut off "1000" must not pass for 0.
    COUPON_PATTERN = r"(?<!\d)([1-9]\d{0,3}|0)\s*/\s*1000(?!\d)"
    COUPON_CAP = 1000
    # One read alone took 744 for 746, so the reads vote.
    COUPON_TRANSFORMS = tuple({"scale": scale, **look} for scale in (1, 2, 3, 4)
                              for look in ({}, {"invertcolors": True}, {"monochrome": 140}))
    COUPON_MIN_VOTES = 3
    # The coupon areas are measured with a power of three digits
    COUPON_POWER_DIGITS = 3

    # Color is unused (OCR, not PixelSearch). The band takes in both places of the readout: the Immersifiers push it
    # to the left on the options that show them. The FHD row is the QHD one scaled from the right edge.
    POWER_AREA = PixelDef("", Position.R, AspectRatio.U, "PowerCheck.POWER_AREA", {
        Resolution.FHD: [2035, 50, 2400, 82, Offset.NONE],
        Resolution.QHD: [2740, 67, 3227, 109, Offset.NONE],
    })
    # Only the Quick Farm window shows the coupons. The tip of their icon and the frame read as digits: keep both out.
    COUPON_AREA = PixelDef("", Position.R, AspectRatio.U, "PowerCheck.COUPON_AREA", {
        Resolution.FHD: [1922, 50, 2039, 82, Offset.NONE],
        Resolution.QHD: [2589, 67, 2745, 109, Offset.NONE],
    })
    COUPON_AREA_LOW = PixelDef("", Position.R, AspectRatio.U, "PowerCheck.COUPON_AREA_LOW", {
        Resolution.FHD: [1922, 53, 2039, 77, Offset.NONE],
        Resolution.QHD: [2589, 71, 2745, 103, Offset.NONE],
    })
    # "1000/1000" is one digit wider and has not been seen in the game
    COUPON_AREA_FULL = PixelDef("", Position.R, AspectRatio.U, "PowerCheck.COUPON_AREA_FULL", {
        Resolution.FHD: [1900, 50, 2054, 82, Offset.NONE],
        Resolution.QHD: [2560, 67, 2765, 109, Offset.NONE],
    })

    @classmethod
    def ReadPower(cls):
        """The current power as an int, None when unread."""
        Logger.Log("+=+=+ ReadPower +=+=+", LogLevel.VERBOSE)
        # No leftmost-number fallback like ZZZ has: a lost slash merges both numbers ("208300"),
        # so a guess would be wrong without any sign of it.
        return cls._ReadCurrent(cls.POWER_PATTERN, "Power")

    @classmethod
    def ReadImmersifiers(cls) -> int:
        """The current Immersifiers, 0 when unread. Only Build Target and Ornament Extraction show them."""
        Logger.Log("+=+=+ ReadImmersifiers +=+=+", LogLevel.VERBOSE)
        return cls._ReadCurrent(cls.IMMERSIFIER_PATTERN, "Immersifiers") or 0

    @classmethod
    def ReadCoupons(cls, power=None):
        """The current Quick Farm coupons as an int, None when unread. They move right when the power is short."""
        Logger.Log("+=+=+ ReadCoupons +=+=+", LogLevel.VERBOSE)
        missingDigits = 0 if (power is None) else (cls.COUPON_POWER_DIGITS - len(str(power)))
        shift = missingDigits * Offset.AMOUNT_DIGIT.Get()
        coupons = cls._VoteCoupons((cls.COUPON_AREA, cls.COUPON_AREA_LOW), shift)
        if (coupons is None) and (cls._VoteCoupons((cls.COUPON_AREA_FULL,), shift) == cls.COUPON_CAP):
            coupons = cls.COUPON_CAP
        Logger.Log(f">>> Coupons parsed: {coupons}", LogLevel.ERROR if (coupons is None) else LogLevel.DEBUG)
        return coupons

    # The count most reads agree on, None without a clear winner.
    @classmethod
    def _VoteCoupons(cls, areaDefs, shift):
        votes = Counter(count for areaDef in areaDefs for count in cls._CouponReads(areaDef, shift))
        Logger.Log(f">>> Coupons votes: {dict(votes)}", LogLevel.VERBOSE)
        best = votes.most_common(2)
        if (not best) or (best[0][1] < cls.COUPON_MIN_VOTES):
            return None
        if (len(best) > 1) and (best[0][1] < (2 * best[1][1])):
            return None
        return best[0][0]

    @classmethod
    def _CouponReads(cls, areaDef, shift) -> list[int]:
        area = areaDef.Get()
        if not area:
            Logger.Log(">>> Coupons: game window unavailable.", LogLevel.ERROR)
            return []
        x, y = area.GetTopLeftCoords()
        right, bottom = area.GetBottomRightCoords()
        reads = []
        for transform in cls.COUPON_TRANSFORMS:
            result = LibOCR.Scan(x + shift, y, right - x, bottom - y, "", (transform,))
            count = re.search(cls.COUPON_PATTERN, result.text) if result else None
            if count and (int(count.group(1)) <= cls.COUPON_CAP):
                reads.append(int(count.group(1)))
        return reads

    @classmethod
    def _ReadCurrent(cls, pattern: str, name: str):
        area = cls.POWER_AREA.Get()
        if not area:
            Logger.Log(f">>> {name}: game window unavailable.", LogLevel.ERROR)
            return None

        c1 = area.GetTopLeftCoords()
        c2 = area.GetBottomRightCoords()
        x = c1[0]
        y = c1[1]
        w = c2[0] - c1[0]
        h = c2[1] - c1[1]
        Logger.Log(f">>> {name} OCR band: [{x},{y}] {w}x{h}", LogLevel.VERBOSE)
        # LibOCR.Highlight(x, y, w, h, 250, "Red", 1)

        result = LibOCR.Scan(x, y, w, h, pattern, cls.POWER_TRANSFORMS)
        if result:
            Logger.Log(f">>> {name} OCR raw: '{result.text}'", LogLevel.VERBOSE)
            m = re.search(pattern, result.text)
            if m:
                current = int(m.group(1))
                Logger.Log(f">>> {name} parsed: {current}", LogLevel.DEBUG)
                return current
        Logger.Log(f">>> OCR Read {name} error!!!", LogLevel.ERROR)
        return None
