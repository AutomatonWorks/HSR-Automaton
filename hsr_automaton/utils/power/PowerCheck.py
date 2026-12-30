import re
from collections import Counter

import numpy as np

from automaton_commons.libs.Ocr import OCR
from automaton_commons.screen.capture.LibOCR import SCAN_TRANSFORMS, LibOCR
from automaton_commons.screen.capture.LibScreen import (
    AspectRatio,
    GetGameClientOrigin,
    Position,
    Resolution,
    ScreenScale,
)
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.LastCounts import LastCounts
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
    MIN_VOTES = 3
    # The coupon areas are measured with a power of three digits
    COUPON_POWER_DIGITS = 3

    RESERVE_PATTERN = r"(?<!\d)([1-9]\d{0,3}|0)\W{0,2}\s+"
    # the slash behind the power, which is known by then, may read as a 1
    RESERVE_END_PATTERN = r"\s*[/1]\s*\d{3}(?!\d)"
    # letters a lone 1 or 0 reads as
    LOOKALIKES = str.maketrans("lIoO", "1100")
    RESERVE_CAP = 2400
    RESERVE_TRANSFORMS = tuple({"scale": scale, **look} for scale in (1, 2, 3, 4) for look in ({}, {"invertcolors": True}))

    # A lit column is brighter than the background by this much, an icon's colours differ by that much
    LIT_MIN = 50
    ICON_SATURATION = 60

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
        return cls._ReadCurrent(cls.POWER_PATTERN, "Power")[0]

    @classmethod
    def ReadPowerBar(cls):
        """(power, Reserved Trailblaze Power) from the guide's Survival Index, each None when unread."""
        Logger.Log("+=+=+ ReadPowerBar +=+=+", LogLevel.VERBOSE)
        power, span = cls._ReadCurrent(cls.POWER_PATTERN, "Power")
        return power, (None if (span is None) else cls._ReadReserve(power, span))

    # The OCR skips a short number that stands alone, and the icon between them breaks up the line. So the reserve is
    # joined to the power without the icon and read as one line. powerSpan: the client x where the power starts and ends.
    @classmethod
    def _ReadReserve(cls, power, powerSpan):
        area = cls.COUPON_AREA_LOW.Get()
        if not area:
            return None
        left = powerSpan[0] - Offset.RESERVE_LEFT.Get()
        right = powerSpan[0] - Offset.RESERVE_RIGHT.Get()
        powerLeft = powerSpan[0] - Offset.POWER_PAD_LEFT.Get()
        powerRight = powerSpan[1] + Offset.POWER_PAD_RIGHT.Get()
        top = area.GetTopLeftCoords()[1]
        bar = ScreenSnapshot.AreaPixels(left, top, powerRight - left, area.GetBottomRightCoords()[1] - top)
        joined = np.hstack([bar[:, :(right - left)], bar[:, (powerLeft - left):]])
        votes = Counter()
        for line in (read for pixels in cls._ClearLines(joined) for read in cls._LineReads(pixels)):
            count = re.search(cls.RESERVE_PATTERN + str(power) + cls.RESERVE_END_PATTERN, line.translate(cls.LOOKALIKES))
            if count and (int(count.group(1)) <= cls.RESERVE_CAP):
                votes[int(count.group(1))] += 1
        Logger.Log(f">>> Reserve votes at x={left}: {dict(votes)}", LogLevel.VERBOSE)
        reserve = cls._Winner(votes)
        Logger.Log(f">>> Reserve parsed: {reserve}", LogLevel.ERROR if (reserve is None) else LogLevel.DEBUG)
        return reserve

    # Two versions to vote on: white digits on plain black with a margin, and the same tighter and twice in a row. The
    # darkest channel drops the coloured rim of the power's icon, which can stick into the line.
    @classmethod
    def _ClearLines(cls, pixels) -> list:
        height = pixels.shape[0]
        clear = np.pad(cls._Clear(pixels), ((height // 4,) * 2, (height // 2,) * 2))
        lines = [clear]
        lit = np.flatnonzero((clear > 90).any(axis=0))
        if len(lit) > 0:
            tight = np.pad(clear[:, lit[0]:lit[-1] + 1], ((0, 0), (height // 2,) * 2))
            lines.append(np.tile(np.clip((tight - 60) * 1.4, 0, 255), (1, 2)))
        return [cls._ToPixels(line) for line in lines]

    # The brightness of light text, stretched to 0 for its background and 255 for the text
    @staticmethod
    def _Clear(pixels):
        light = pixels[:, :, :3].min(axis=2).astype(float)
        dark, bright = np.median(light), np.percentile(light, 99)
        return np.clip((light - dark) / max(1, bright - dark), 0, 1) * 255

    @staticmethod
    def _ToPixels(brightness):
        return np.dstack([brightness, brightness, brightness, np.full_like(brightness, 255)]).astype(np.uint8)

    @classmethod
    def _LineReads(cls, pixels) -> list[str]:
        reads = []
        for transform in cls.RESERVE_TRANSFORMS:
            options = {**transform, "scale": transform["scale"] / ScreenScale()}
            reads.append(OCR.Recognize(OCR.PrepareImage(pixels, 0, 0, pixels.shape[1], pixels.shape[0], options)).text)
        return reads

    @classmethod
    def VoteNumbers(cls, pixels):
        """The numbers of one line of pixels as a tuple, None when the reads do not agree."""
        votes = Counter(numbers for numbers in (tuple(map(int, re.findall(r"\d+", line))) for line in cls._LineReads(pixels))
                        if numbers)
        Logger.Log(f">>> Number votes: {dict(votes)}", LogLevel.VERBOSE)
        return cls._Winner(votes)

    @classmethod
    def ReadIconLine(cls, pixels, word, wordPattern):
        """(how many numbers, all their digits in a row) of a line with an icon before each number, None when unread.
        `word` is a text of the same screen that reads as wordPattern: next to it the OCR no longer skips a short number."""
        numbers = cls._NumbersBetweenIcons(pixels)
        # while the line is not there yet, whatever stands in its place is far wider than numbers
        if (not numbers) or (sum(number.shape[1] for number in numbers) > (pixels.shape[1] // 3)):
            return None
        height = max(pixels.shape[0], word.shape[0])
        gap = np.tile(pixels[0, 0], (pixels.shape[0], Offset.DIGIT_GAP.Get(), 1))
        digits = cls._Centered(cls._Clear(np.hstack([gap, *(part for number in numbers for part in (number, gap))])), height)
        space = np.zeros((height, height // 4))
        votes = Counter()
        for repeats in (1, 2):
            line = np.hstack([space, cls._Centered(cls._Clear(word), height), *([space, digits] * repeats), space])
            for text in cls._LineReads(cls._ToPixels(line)):
                match = re.search(wordPattern + r"((?:\s*\d)+)\s*$", text, re.IGNORECASE)
                read = re.sub(r"\s", "", match.group(1)) if match else ""
                once = read[:len(read) // repeats]
                if once and (read == (once * repeats)):
                    votes[once] += 1
        Logger.Log(f">>> Icon line votes ({len(numbers)} numbers): {dict(votes)}", LogLevel.VERBOSE)
        digitsRead = cls._Winner(votes)
        return None if (digitsRead is None) else (len(numbers), digitsRead)

    @staticmethod
    def _Centered(brightness, height):
        above = (height - brightness.shape[0]) // 2
        return np.pad(brightness, ((above, height - brightness.shape[0] - above), (0, 0)))

    # The numbers are grey on a plain background and the icons coloured. The OCR skips numbers this short and far apart,
    # so they are cut out here and read as one long number.
    @classmethod
    def _NumbersBetweenIcons(cls, pixels) -> list:
        colors = pixels[:, :, :3].astype(int)
        isLit = (colors.max(axis=2) > (int(pixels[0, 0, :3].max()) + cls.LIT_MIN)).any(axis=0)
        edges = np.flatnonzero(np.diff(np.concatenate(([0], isLit.astype(int), [0]))))
        spans = []
        isNewNumber = True
        for start, end in zip(edges[::2], edges[1::2]):
            shape = colors[:, start:end]
            if (shape.max(axis=2) - shape.min(axis=2)).max() > cls.ICON_SATURATION:
                isNewNumber = True
            elif isNewNumber:
                spans.append([start, end])
                isNewNumber = False
            else:
                spans[-1][1] = end
        return [pixels[:, start:end] for start, end in spans]

    # The + next to the power, None when the power is unread
    @classmethod
    def LocateRefillButton(cls):
        span = cls._ReadCurrent(cls.POWER_PATTERN, "Power")[1]
        if span is None:
            return None
        area = cls.POWER_AREA.Require()
        top = area.GetTopLeftCoords()[1]
        return [span[1] + Offset.POWER_REFILL.Get(), (top + area.GetBottomRightCoords()[1]) // 2]

    @classmethod
    def ReadImmersifiers(cls, mustShow=True):
        """The current Immersifiers as an int, None when unread. Only Build Target and Ornament Extraction show them:
        mustShow False is a single quick look."""
        Logger.Log("+=+=+ ReadImmersifiers +=+=+", LogLevel.VERBOSE)
        immersifiers = cls._ReadCurrent(cls.IMMERSIFIER_PATTERN, "Immersifiers", mustShow)[0]
        if immersifiers is not None:
            LastCounts.Record("immersifiers", immersifiers)
        return immersifiers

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

    @classmethod
    def _VoteCoupons(cls, areaDefs, shift):
        votes = Counter(count for areaDef in areaDefs for count in cls._CouponReads(areaDef, shift))
        Logger.Log(f">>> Coupons votes: {dict(votes)}", LogLevel.VERBOSE)
        return cls._Winner(votes)

    # The count most reads agree on, None without a clear winner.
    @classmethod
    def _Winner(cls, votes):
        best = votes.most_common(2)
        if (not best) or (best[0][1] < cls.MIN_VOTES):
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

    # The current amount and where its fraction starts and ends (client x), None for what is unread
    @classmethod
    def _ReadCurrent(cls, pattern: str, name: str, mustShow: bool = True) -> tuple:
        area = cls.POWER_AREA.Get()
        if not area:
            Logger.Log(f">>> {name}: game window unavailable.", LogLevel.ERROR)
            return None, None

        c1 = area.GetTopLeftCoords()
        c2 = area.GetBottomRightCoords()
        x = c1[0]
        y = c1[1]
        w = c2[0] - c1[0]
        h = c2[1] - c1[1]
        Logger.Log(f">>> {name} OCR band: [{x},{y}] {w}x{h}", LogLevel.VERBOSE)
        # LibOCR.Highlight(x, y, w, h, 250, "Red", 1)

        transforms = cls.POWER_TRANSFORMS if mustShow else cls.POWER_TRANSFORMS[:1]
        result = LibOCR.Scan(x, y, w, h, pattern, transforms)
        if result:
            Logger.Log(f">>> {name} OCR raw: '{result.text}'", LogLevel.VERBOSE)
            m = re.search(pattern, result.text)
            if m:
                current = int(m.group(1))
                Logger.Log(f">>> {name} parsed: {current}", LogLevel.DEBUG)
                return current, cls._Span(result, m)
        if mustShow:
            Logger.Log(f">>> OCR Read {name} error!!!", LogLevel.ERROR)
        else:
            Logger.Log(f">>> No {name} on this screen", LogLevel.DEBUG)
        return None, None

    # None when the match starts inside a word
    @staticmethod
    def _Span(result, match):
        originX = GetGameClientOrigin()[0]
        left = right = None
        start = 0
        for word in result.words:
            start = result.text.index(word.text, start)
            if start == match.start():
                left = word.boundingRect.x - originX
            if start < match.end():
                right = word.boundingRect.x + word.boundingRect.w - originX
            start += len(word.text)
        return None if (left is None) else (left, right)
