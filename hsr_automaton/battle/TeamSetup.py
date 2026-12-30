import numpy as np

from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.AccountSettings import AccountSettings
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from hsr_automaton.utils.reporting.ScreenPicture import KeepPicture
from yorha import Sleep, TickCount

# =======================================
# The team setup between Challenge and Start Challenge: selects the account's team
# =======================================


class TeamSetup:
    KEY = "DefaultTeam"
    MAX_TEAM = 12
    PICTURE = "team_unread.png"
    READ_TIMEOUT_MS = 3000
    STEP_CLICKS = 3
    POLL_MS = 100
    SETTLE_MS = 300

    UNDERLINE_MIN = 225
    # The digits are gold, the star next to them has hardly any blue
    DIGIT_RED_MIN = 190
    DIGIT_BLUE_MIN = 110
    # of the row's height
    DIGIT_MIN_HEIGHT = 0.45
    DIGIT_MAX_WIDTH = 0.46
    # of its height: a 1 is narrower than this, every other digit wider
    ONE_MAX_WIDTH = 0.45
    REPEATS = 4

    # The numbers of the teams. Their places shift, only the underline tells the selected one.
    TABS_AREA = PixelDef("", Position.C, AspectRatio.U, "TeamSetup.TABS_AREA", {
        Resolution.FHD: [630, 44, 1965, 92, Offset.NONE],
        Resolution.QHD: [840, 58, 2620, 122, Offset.NONE],
    })
    UNDERLINE_AREA = PixelDef("", Position.C, AspectRatio.U, "TeamSetup.UNDERLINE_AREA", {
        Resolution.FHD: [630, 96, 1965, 107, Offset.NONE],
        Resolution.QHD: [840, 128, 2620, 143, Offset.NONE],
    })
    NEXT_BTN = PixelDef("", Position.R, AspectRatio.U, "TeamSetup.NEXT_BTN", {
        Resolution.FHD: [2481, 520, Offset.NONE],
        Resolution.QHD: [3335, 694, Offset.NONE],
    })

    # 0 keeps the team the game has selected
    @classmethod
    def WantedTeam(cls) -> int:
        return IniValidator.ValidateNumberOption(AccountSettings.Read(cls.KEY, 0), cls.MAX_TEAM)

    # Steps through the teams with the arrow, which starts over after the last one
    @classmethod
    def Select(cls) -> None:
        wantedTeam = cls.WantedTeam()
        if wantedTeam == 0:
            Logger.Log("No team is set: the one selected in the game fights", LogLevel.DEBUG)
            return
        StatusOverlay.Step(Locale.Get("battle.step_team"))
        team = cls._WaitForTeam()
        seenTeams = set()
        while team != wantedTeam:
            if team in seenTeams:
                raise RuntimeError(Locale.Get("battle.team_missing").replace("{team}", str(wantedTeam)))
            seenTeams.add(team)
            team = cls._NextTeam(team)
        Logger.Log(f"Team {wantedTeam} is selected", LogLevel.INFO)

    @classmethod
    def _NextTeam(cls, team) -> int:
        for _ in range(cls.STEP_CLICKS):
            Click(cls.NEXT_BTN)
            nextTeam = cls._WaitForTeam(team)
            if nextTeam != team:
                return nextTeam
            Logger.Log(f"Still on team {team}, clicking again", LogLevel.DEBUG)
        cls._StopUnread()

    # The selected team once two reads agree, unread frames in between do not count: sparks of the background cross the
    # number. Waits for another one than oldTeam and returns that when none comes.
    @classmethod
    def _WaitForTeam(cls, oldTeam=None) -> int:
        start = TickCount()
        lastRead = None
        while (TickCount() - start) < cls.READ_TIMEOUT_MS:
            team = cls.ReadTeam()
            if (team is not None) and (team != oldTeam):
                if team == lastRead:
                    return team
                Sleep(cls.SETTLE_MS)
            else:
                Sleep(cls.POLL_MS)
            if team is not None:
                lastRead = team
        if (oldTeam is not None) and (lastRead == oldTeam):
            return oldTeam
        cls._StopUnread()

    @classmethod
    def _StopUnread(cls) -> None:
        path = KeepPicture(cls.PICTURE)
        Logger.Log(f"The selected team could not be read: {path}", LogLevel.ERROR)
        raise RuntimeError(Locale.Get("battle.team_unread").replace("{path}", path))

    @classmethod
    def ReadTeam(cls):
        """The number of the selected team, None when unread."""
        center = cls._UnderlineCenter()
        if center is None:
            return None
        halfTab = Offset.TEAM_TAB.Get() // 2
        tabs = cls._AreaPixels(cls.TABS_AREA)
        number = tabs[:, max(center - halfTab, 0):center + halfTab, :3]
        isLit = (number[:, :, 2] > cls.DIGIT_RED_MIN) & (number[:, :, 0] > cls.DIGIT_BLUE_MIN)
        team = cls._ReadDigits(cls._CutDigits(isLit))
        Logger.Log(f"Selected team read: {team}", LogLevel.VERBOSE)
        return team

    # Whatever is not as tall as a digit is a star of the background. The gold star can touch the second digit.
    @classmethod
    def _CutDigits(cls, isLit) -> list:
        digits = []
        maxWidth = round(isLit.shape[0] * cls.DIGIT_MAX_WIDTH)
        for start, end in cls._Runs(isLit.any(axis=0)):
            digit = isLit[:, start:min(end, start + maxWidth)]
            top, bottom = max(cls._Runs(digit.any(axis=1)), key=lambda run: run[1] - run[0])
            if (bottom - top) >= (isLit.shape[0] * cls.DIGIT_MIN_HEIGHT):
                digits.append((digit, top, bottom))
        if len(digits) != 2:
            return []
        top = min(digit[1] for digit in digits)
        bottom = max(digit[2] for digit in digits)
        return [cls._LargestShape(digit[0][top:bottom]) for digit in digits]

    # Without the loose sparks next to a digit, which can keep the OCR from reading it
    @staticmethod
    def _LargestShape(isLit):
        left = isLit.copy()
        largest = np.zeros_like(isLit)
        while left.sum() > largest.sum():
            shape = np.zeros_like(isLit)
            shape[tuple(np.argwhere(left)[0])] = True
            size = 0
            while shape.sum() > size:
                size = shape.sum()
                grown = np.pad(shape, 1)
                shape = left & (grown[1:-1, 1:-1] | grown[:-2, 1:-1] | grown[2:, 1:-1] | grown[1:-1, :-2] | grown[1:-1, 2:])
            left &= ~shape
            if size > largest.sum():
                largest = shape
        return largest

    # Start and end of every unbroken run of True
    @staticmethod
    def _Runs(flags) -> list[tuple[int, int]]:
        edges = np.flatnonzero(np.diff(np.concatenate(([0], flags.astype(int), [0])))).tolist()
        return list(zip(edges[::2], edges[1::2]))

    # The OCR skips two digits that stand alone, so they are repeated in a row. It reads nothing from ones alone.
    @classmethod
    def _ReadDigits(cls, digits):
        if not digits:
            return None
        height = digits[0].shape[0]
        if max(digit.shape[1] for digit in digits) <= (height * cls.ONE_MAX_WIDTH):
            return 11
        gap = np.zeros((height, Offset.DIGIT_GAP.Get()), bool)
        line = np.hstack([part for digit in digits for part in (digit, gap)] * cls.REPEATS)
        margin = height // 2
        pixels = np.full((height + (2 * margin), line.shape[1] + (2 * margin), 4), 255, np.uint8)
        pixels[margin:-margin, margin:-margin][line] = 0
        numbers = PowerCheck.VoteNumbers(pixels)
        if (numbers is None) or (len(numbers) != 1):
            return None
        text = str(numbers[0]).zfill(2 * cls.REPEATS)
        return int(text[:2]) if (text == (text[:2] * cls.REPEATS)) else None

    # Relative to the left of the area. At the ends of the row the underline fades out, so it may be shorter than a tab.
    @classmethod
    def _UnderlineCenter(cls):
        isWhite = cls._AreaPixels(cls.UNDERLINE_AREA)[:, :, :3].min(axis=2) > cls.UNDERLINE_MIN
        bestStart, bestLength = 0, 0
        for row in isWhite:
            for start, end in cls._Runs(row):
                if (end - start) > bestLength:
                    bestStart, bestLength = start, end - start
        if bestLength < (Offset.TEAM_TAB.Get() * 0.7):
            return None
        return bestStart + (bestLength // 2)

    @staticmethod
    def _AreaPixels(areaDef):
        area = areaDef.Require()
        topLeft = area.GetTopLeftCoords()
        bottomRight = area.GetBottomRightCoords()
        return ScreenSnapshot.AreaPixels(topLeft[0], topLeft[1], bottomRight[0] - topLeft[0], bottomRight[1] - topLeft[1])
