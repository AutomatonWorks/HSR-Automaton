import numpy as np

from automaton_commons.LibCommon import MouseWheel
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.battle.BattleScreen import BattleScreen
from hsr_automaton.screen.Offset import Offset
from yorha import Checkpoint, MouseMove, Sleep, TickCount

# =======================================
# The Preset Lineup list of Ornament Extraction: finds a lineup and scrolls to it. A lineup stands for the y of the top
# of its card.
# =======================================


class LineupList:
    SHOW_TIMEOUT_MS = 3000
    MOVE_TIMEOUT_MS = 1500
    POLL_MS = 100
    NOTCH_DELAY_MS = 20
    # less than one card, so the cards tell whether the first one is still the same
    STEP_NOTCHES = 4
    TOLERANCE = 6
    HEIGHT_TOLERANCE = 3
    # the distance between two cards is not a whole number of pixels
    CARD_ERROR = 3
    # how much brighter a card is than the page left of it, measured 22
    CARD_CONTRAST = 12
    # a lost scroll looks like the end of the list
    END_STEPS = 2

    # The name of the first lineup
    FIRST_LINEUP = PixelDef("", Position.L, AspectRatio.U, "LineupList.FIRST_LINEUP", {
        Resolution.FHD: [375, 154, Offset.NONE],
        Resolution.QHD: [500, 206, Offset.NONE],
    })
    # The gold "Enabled" in the corner of the lineup that fights, here of the first one
    ENABLED = PixelDef("0x997843", Position.L, AspectRatio.U, "LineupList.ENABLED", {
        Resolution.FHD: [469, 154, Offset.NONE],
        Resolution.QHD: [625, 206, Offset.NONE],
    })
    # The list's full height, in the margin of the cards left of the portraits
    CARD_STRIP = PixelDef("", Position.L, AspectRatio.U, "LineupList.CARD_STRIP", {
        Resolution.FHD: [41, 113, 43, 1000, Offset.NONE],
        Resolution.QHD: [54, 150, 58, 1334, Offset.NONE],
    })
    PAGE = PixelDef("", Position.L, AspectRatio.U, "LineupList.PAGE", {
        Resolution.FHD: [29, 154, Offset.NONE],
        Resolution.QHD: [38, 206, Offset.NONE],
    })

    # The right end of the dark bar with the game's message, free of its text, and the page right of it
    MESSAGE = PixelDef("", Position.C, AspectRatio.U, "LineupList.MESSAGE", {
        Resolution.FHD: [1640, 285, 1707, 315, Offset.NONE],
        Resolution.QHD: [2200, 380, 2290, 420, Offset.NONE],
    })
    BESIDE_MESSAGE = PixelDef("", Position.C, AspectRatio.U, "LineupList.BESIDE_MESSAGE", {
        Resolution.FHD: [1723, 285, 1790, 315, Offset.NONE],
        Resolution.QHD: [2310, 380, 2400, 420, Offset.NONE],
    })
    # of the page's brightness, measured 0.49
    MESSAGE_SHARE = 0.7

    # The list always opens at its top
    def __init__(self) -> None:
        self._firstNumber = 1

    # While the list appears its cards are not in their places yet
    def WaitForCards(self) -> bool:
        firstTop = self._FirstTop()
        start = TickCount()
        cards = []
        while (TickCount() - start) < self.SHOW_TIMEOUT_MS:
            lastCards = cards
            cards = self._Cards()
            if cards and (cards == lastCards) and (abs(cards[0] - firstTop) <= self.TOLERANCE):
                return True
            Sleep(self.POLL_MS)
        Logger.Log(f"The preset lineups did not settle, cards at {cards}", LogLevel.DEBUG)
        return False

    # None when the list is shorter
    def FindNumber(self, number: int):
        stillSteps = 0
        while True:
            Checkpoint()
            cards = self._Cards()
            index = number - self._firstNumber
            if index < len(cards):
                return cards[index]
            stillSteps = 0 if self._ScrollStep(cards) else (stillSteps + 1)
            if stillSteps == self.END_STEPS:
                Logger.Log(f"No lineup {number}, the last one is {self._firstNumber + len(cards) - 1}", LogLevel.DEBUG)
                return None

    def ClickSpot(self, card: int) -> list[int]:
        return [self.FIRST_LINEUP.Require().GetCoords()[0], card + Offset.LINEUP_NAME.Get()]

    def IsEnabled(self, card: int) -> bool:
        enabled = self.ENABLED.Require()
        color = int(enabled.color, 16)
        wanted = np.array((color & 255, (color >> 8) & 255, color >> 16))
        top = card + Offset.LINEUP_NAME.Get() - self.CARD_ERROR
        pixels = ScreenSnapshot.AreaPixels(enabled.GetCoords()[0], top, 1, (2 * self.CARD_ERROR) + 1)[:, 0, :3]
        return bool((np.abs(pixels.astype(int) - wanted).max(axis=1) <= BattleScreen.BUTTON_VARIATION).any())

    # "Lineup Enabled". It comes without the gold tag when the Trailblazer is on another path than in the lineup.
    @classmethod
    def IsMessageShown(cls) -> bool:
        return cls._Brightness(cls.MESSAGE) < (cls.MESSAGE_SHARE * cls._Brightness(cls.BESIDE_MESSAGE))

    @staticmethod
    def _Brightness(pixelDef) -> float:
        left, top = pixelDef.Require().GetTopLeftCoords()
        right, bottom = pixelDef.Require().GetBottomRightCoords()
        return float(ScreenSnapshot.AreaPixels(left, top, right - left, bottom - top)[:, :, :3].mean())

    # False when nothing moved
    def _ScrollStep(self, before: list[int]) -> bool:
        spot = self.FIRST_LINEUP.Require().GetCoords()
        MouseMove(int(spot[0]), int(spot[1]), 0)
        for _ in range(self.STEP_NOTCHES):
            MouseWheel("WheelDown", 1)
            Sleep(self.NOTCH_DELAY_MS)
        BattleScreen.MouseAway()
        after = self._SettledCards()
        if (not before) or (not after) or (abs(after[0] - before[0]) <= self.TOLERANCE):
            return False
        # lower than before: it is the next card, the first one went out of view
        if after[0] > before[0]:
            self._firstNumber += 1
        Logger.Log(f"Lineup {self._firstNumber} is the first in view, cards at {after}", LogLevel.VERBOSE)
        return True

    # Once two reads in a row agree
    def _SettledCards(self) -> list[int]:
        start = TickCount()
        cards = None
        while (TickCount() - start) < self.MOVE_TIMEOUT_MS:
            Sleep(self.POLL_MS)
            lastCards = cards
            cards = self._Cards()
            if cards and (cards == lastCards):
                return cards
        return cards or []

    @classmethod
    def _FirstTop(cls) -> int:
        return cls.FIRST_LINEUP.Require().GetCoords()[1] - Offset.LINEUP_NAME.Get()

    # The cards that are fully in view. One with a frame has another height and the enabled one is as dark as the page:
    # both are found by their distance to the others.
    def _Cards(self) -> list[int]:
        strip = self.CARD_STRIP.Require()
        left, top = strip.GetTopLeftCoords()
        right, bottom = strip.GetBottomRightCoords()
        page = self.PAGE.Require().GetCoords()[0]
        pixels = ScreenSnapshot.AreaPixels(page, top, right - page, bottom - top)[:, :, :3].astype(int)
        contrast = pixels[:, left - page:].min(axis=1) - pixels[:, 0]
        isCard = contrast.min(axis=1) > self.CARD_CONTRAST
        edges = np.flatnonzero(np.diff(np.concatenate(([0], isCard.astype(int), [0])))).tolist()
        height = Offset.LINEUP_CARD.Get()
        plainCards = [start for start, end in zip(edges[::2], edges[1::2])
                      if abs((end - start) - height) <= self.HEIGHT_TOLERANCE]
        if not plainCards:
            # the only lineup, and it is enabled
            return [self._FirstTop()] if self.IsEnabled(self._FirstTop()) else []
        pitch = Offset.LINEUP_PITCH.Get()
        places = range(plainCards[0] % pitch, (len(isCard) - height) + 1, pitch)
        margin = self.TOLERANCE
        return [top + place for place in places
                if isCard[place + margin:place + height - margin].all() or self.IsEnabled(top + place)]
