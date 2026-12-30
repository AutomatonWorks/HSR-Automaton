import numpy as np

from automaton_commons.LibCommon import MouseWheel
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from yorha import Checkpoint, MouseMove, Sleep, TickCount

# =======================================
# The list of support characters: finds a row and scrolls to it. A row stands for the y of its white "..." button.
# =======================================


class SupportList:
    SHOW_TIMEOUT_MS = 3000
    MOVE_TIMEOUT_MS = 1500
    POLL_MS = 100
    NOTCH_DELAY_MS = 20
    # less than one row, so the rows tell how far the list really moved
    STEP_NOTCHES = 4
    # one row less than the places where a swap icon is found, so no row is skipped
    SEARCH_NOTCHES = 14
    # brightness: the list after a scroll that did not move it, measured 0 on lists like this one
    SAME_PICTURE = 10
    TOLERANCE = 6

    MENU_MIN = 235
    # of the button's height
    MENU_HEIGHTS = (0.85, 1.15)
    # blue, green, red of the swap icon on the characters that are in the team
    SWAP_COLOR = (56, 158, 242)
    SWAP_VARIATION = 25
    SWAP_SHARE = 0.4

    FIRST_ROW = PixelDef("", Position.L, AspectRatio.U, "SupportList.FIRST_ROW", {
        Resolution.FHD: [225, 295, Offset.NONE],
        Resolution.QHD: [300, 393, Offset.NONE],
    })
    # The list's full height, as wide as the part of the "..." button between two dots
    MENU_STRIP = PixelDef("", Position.L, AspectRatio.U, "SupportList.MENU_STRIP", {
        Resolution.FHD: [487, 188, 491, 938, Offset.NONE],
        Resolution.QHD: [650, 250, 654, 1250, Offset.NONE],
    })
    # The last place where a row is not faded out yet
    LAST_ROW = PixelDef("", Position.L, AspectRatio.U, "SupportList.LAST_ROW", {
        Resolution.FHD: [225, 855, Offset.NONE],
        Resolution.QHD: [300, 1140, Offset.NONE],
    })
    SWAP_LEFT = PixelDef("", Position.L, AspectRatio.U, "SupportList.SWAP_LEFT", {
        Resolution.FHD: [128, 295, Offset.NONE],
        Resolution.QHD: [170, 393, Offset.NONE],
    })

    # The list opens at its top
    def __init__(self) -> None:
        self._scrolled = 0

    # While the list appears its rows are not in their places yet
    def WaitForRows(self) -> bool:
        start = TickCount()
        rows = []
        while (TickCount() - start) < self.SHOW_TIMEOUT_MS:
            lastRows = rows
            rows = self._Rows()
            if rows and (rows == lastRows) and (abs(rows[0] - self._Y(self.FIRST_ROW)) <= self.TOLERANCE):
                return True
            Sleep(self.POLL_MS)
        Logger.Log(f"The support list did not settle, rows at {rows}", LogLevel.DEBUG)
        return False

    # None when the list is shorter
    def FindNumber(self, number: int):
        rowInList = self._Y(self.FIRST_ROW) + ((number - 1) * Offset.SUPPORT_ROW.Get())
        while ((rowInList - self._scrolled) > self._Y(self.LAST_ROW)) and self._ScrollStep():
            pass
        wanted = rowInList - self._scrolled
        rows = self._Rows()
        for row in rows:
            if abs(row - wanted) <= self.TOLERANCE:
                return row
        Logger.Log(f"No support at y={wanted}, rows at {rows}", LogLevel.DEBUG)
        return None

    # The first character that is also in the team, None without one
    def FindSwap(self):
        while True:
            Checkpoint()
            for row in self._Rows():
                if self.IsSwap(row):
                    return row
            before = self._Picture()
            self._Scroll(self.SEARCH_NOTCHES)
            if (not self._SettledRows()) or (np.abs(self._Picture() - before).mean() < self.SAME_PICTURE):
                Logger.Log("The end of the support list is reached", LogLevel.DEBUG)
                return None

    def IsSwap(self, row: int) -> bool:
        size = Offset.SUPPORT_SWAP_SIZE.Get()
        top = row - Offset.SUPPORT_SWAP_TOP.Get()
        if top < self.MENU_STRIP.Require().GetTopLeftCoords()[1]:
            return False
        pixels = ScreenSnapshot.AreaPixels(self.SWAP_LEFT.Require().GetCoords()[0], top, size, size)[:, :, :3]
        isSwapColor = np.abs(pixels.astype(int) - self.SWAP_COLOR).max(axis=2) < self.SWAP_VARIATION
        return bool(isSwapColor.mean() >= self.SWAP_SHARE)

    # Where a click picks the row, clear of its "..." button
    def ClickSpot(self, row: int) -> list[int]:
        return [self.FIRST_ROW.Require().GetCoords()[0], row - Offset.SUPPORT_CLICK.Get()]

    # False at the end of the list
    def _ScrollStep(self) -> bool:
        before = self._Rows()
        if not before:
            return False
        self._Scroll(self.STEP_NOTCHES)
        after = self._SettledRows()
        if not after:
            return False
        rowHeight = Offset.SUPPORT_ROW.Get()
        moved = (before[0] - after[0]) % rowHeight
        if (moved <= self.TOLERANCE) or (moved >= (rowHeight - self.TOLERANCE)):
            Logger.Log("The end of the support list is reached", LogLevel.DEBUG)
            return False
        self._scrolled += moved
        Logger.Log(f"Support list scrolled by {moved}, {self._scrolled} in all", LogLevel.VERBOSE)
        return True

    def _Scroll(self, notches: int) -> None:
        spot = self.LAST_ROW.Require().GetCoords()
        MouseMove(int(spot[0]), int(spot[1]), 0)
        for _ in range(notches):
            MouseWheel("WheelDown", 1)
            Sleep(self.NOTCH_DELAY_MS)

    def _Picture(self) -> np.ndarray:
        left = self.SWAP_LEFT.Require().GetCoords()[0]
        strip = self.MENU_STRIP.Require()
        top = strip.GetTopLeftCoords()[1]
        right, bottom = strip.GetBottomRightCoords()
        return ScreenSnapshot.AreaPixels(left, top, right - left, bottom - top)[:, :, :3].astype(int)

    # Once two reads in a row agree
    def _SettledRows(self) -> list[int]:
        start = TickCount()
        rows = None
        while (TickCount() - start) < self.MOVE_TIMEOUT_MS:
            Sleep(self.POLL_MS)
            lastRows = rows
            rows = self._Rows()
            if rows and (rows == lastRows):
                return rows
        return rows or []

    # The rows whose "..." button is fully in view
    def _Rows(self) -> list[int]:
        strip = self.MENU_STRIP.Require()
        left, top = strip.GetTopLeftCoords()
        right, bottom = strip.GetBottomRightCoords()
        isWhite = (ScreenSnapshot.AreaPixels(left, top, right - left, bottom - top)[:, :, :3] > self.MENU_MIN).all(axis=(1, 2))
        edges = np.flatnonzero(np.diff(np.concatenate(([0], isWhite.astype(int), [0])))).tolist()
        lowest, highest = (share * Offset.SUPPORT_MENU.Get() for share in self.MENU_HEIGHTS)
        return [top + ((start + end) // 2) for start, end in zip(edges[::2], edges[1::2]) if lowest <= (end - start) <= highest]

    @staticmethod
    def _Y(pixelDef) -> int:
        return pixelDef.Require().GetCoords()[1]
