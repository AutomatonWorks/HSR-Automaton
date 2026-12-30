from automaton_commons.screen.capture.LibScreen import AspectRatio, IsUltrawide, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.screen.input.GameInput import MouseClick, MouseMove
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.character.DetailsMenus import DetailsMenus
from hsr_automaton.ui_navigation.keyhints.character.SideMenu import SideMenu
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps
from yorha import MouseGetPos, Sleep


# Q and E on the character screens (Details, Light Cone, Traces, Relics, Eidolons, Information):
# click the previous or next character bubble, one pitch from the selected one with the thick ring.
class CharacterSwitch:
    # (blue, green, red) and variation: 5-star characters have a gold ring, 4-star ones a purple one.
    RINGS = (((0x62, 0xA5, 0xDE), 32), ((0xB3, 0x42, 0x72), 16))
    SLOTS_FROM_2_TO_16 = 14
    # The rest in bubble pitches. The top of the ring is one run of this width; a dot circling it and the
    # other bubbles only give short ones.
    RING_WIDTH = 0.27
    MIN_RING_WIDTH = 0.15
    # Cut off by an end of the bar, less of the ring is enough.
    MIN_CUT_RING_WIDTH = 0.06
    # The bar fades out at its ends, the ring's color stops matching this close to them.
    FADE = 0.1
    # Closer to an end of the bar than this, a bubble is cut off.
    EDGE = 0.35
    DRAG_PITCHES = 4
    DRAG_STEPS = 8
    DRAG_STEP_MS = 10
    # Released sooner after the last move, the bar keeps rolling.
    DRAG_HOLD_MS = 200
    SETTLE_POLL_MS = 40
    SETTLE_MAX_POLLS = 20

    def __init__(self, name: str, marker, bar, barWide, slot2, slot16, qHint, eHint) -> None:
        self.name = name
        self.marker = marker
        self.bar = bar
        self.barWide = barWide
        self.slot2 = slot2
        self.slot16 = slot16
        self._hints = [
            {"rows": [[QoLKey.Cap(QoLKey.Previous)]], "at": qHint, "style": KeyCaps.BUBBLE},
            {"rows": [[QoLKey.Cap(QoLKey.Next)]], "at": eHint, "style": KeyCaps.BUBBLE},
        ]

    def Hints(self) -> list:
        return self._hints

    def IsOnScreen(self):
        return self.marker.IsOnScreen()

    def Keys(self) -> dict:
        return {
            QoLKey.Previous: lambda: self.Move(-1),
            QoLKey.Next: lambda: self.Move(1),
        }

    def Move(self, step: int) -> None:
        slot2 = self.slot2.GetCoords()
        pitch = (self.slot16.GetCoords()[0] - slot2[0]) / CharacterSwitch.SLOTS_FROM_2_TO_16
        left, right = self._BarEnds()
        ring = self._RingX(pitch)
        if ring is None:
            Logger.Log(f"{self.name}: selected bubble not visible", LogLevel.VERYVERBOSE)
            return
        mouseX, mouseY = MouseGetPos()
        margin = CharacterSwitch.EDGE * pitch
        target = ring + (step * pitch)
        if not ((left + margin) <= target <= (right - margin)):
            Logger.Log(f"{self.name}: ring at {ring}, the next bubble is past the bar, dragging it", LogLevel.VERYVERBOSE)
            self._DragBar(step, (left + right) / 2, slot2[1], pitch)
            ring = self._SettledRingX(pitch)
            target = None if ring is None else (ring + (step * pitch))
        if (target is not None) and ((left + margin) <= target <= (right - margin)):
            Logger.Log(f"{self.name}: ring at {ring}, pitch {pitch}, clicking {target},{slot2[1]}", LogLevel.VERYVERBOSE)
            MouseClick("left", target, slot2[1], 1, 0)
            Sleep(SideMenu.CURSOR_BACK_MS)
        MouseMove(mouseX, mouseY, 0)

    def _Bar(self):
        return self.bar if IsUltrawide() else self.barWide

    def _BarEnds(self) -> tuple[int, int]:
        bar = self._Bar().Require()
        return bar.GetTopLeftCoords()[0], bar.GetBottomRightCoords()[0]

    # Middle of the selected bubble's ring, None when it is not in the bar.
    def _RingX(self, pitch: float) -> float | None:
        bar = self._Bar().Require()
        left, top = bar.GetTopLeftCoords()
        right, bottom = bar.GetBottomRightCoords()
        pixels = ScreenSnapshot.AreaPixels(left, top, (right - left) + 1, (bottom - top) + 1)[:, :, :3].astype("int16")
        rings = []
        for color, variation in CharacterSwitch.RINGS:
            distance = abs(pixels - color).max(axis=2)
            rings.append((distance <= variation).any(axis=0).nonzero()[0].tolist())
        runs = [CharacterSwitch._Runs(columns) for columns in rings]
        for colorRuns in runs:
            start, length = max(colorRuns, key=lambda run: run[1], default=(0, 0))
            if length >= (CharacterSwitch.MIN_RING_WIDTH * pitch):
                return left + start + ((length - 1) / 2)
        # Cut off by an end of the bar, only the other side of the ring shows.
        halfRing = (CharacterSwitch.RING_WIDTH * pitch) / 2
        fade = CharacterSwitch.FADE * pitch
        for start, length in [run for colorRuns in runs for run in colorRuns]:
            if length < (CharacterSwitch.MIN_CUT_RING_WIDTH * pitch):
                continue
            end = start + length - 1
            if start <= fade:
                return left + end - halfRing
            if end >= ((right - left) - fade):
                return left + start + halfRing
        return None

    @staticmethod
    def _Runs(columns: list[int]) -> list[tuple[int, int]]:
        """The start and length of each run of neighbouring columns."""
        runs = []
        for column in columns:
            if runs and (column == sum(runs[-1])):
                runs[-1] = (runs[-1][0], runs[-1][1] + 1)
            else:
                runs.append((column, 1))
        return runs

    def _SettledRingX(self, pitch: float) -> float | None:
        ring = self._RingX(pitch)
        for _ in range(CharacterSwitch.SETTLE_MAX_POLLS):
            Sleep(CharacterSwitch.SETTLE_POLL_MS)
            previous = ring
            ring = self._RingX(pitch)
            if ring == previous:
                break
        return ring

    # The wheel zooms the character here, only a drag moves the bar.
    def _DragBar(self, step: int, middle: float, y: int, pitch: float) -> None:
        distance = -step * CharacterSwitch.DRAG_PITCHES * pitch
        start = middle - (distance / 2)
        MouseClick("left", start, y, 1, 0, "D")
        try:
            for index in range(1, CharacterSwitch.DRAG_STEPS + 1):
                Sleep(CharacterSwitch.DRAG_STEP_MS)
                MouseMove(start + ((distance * index) / CharacterSwitch.DRAG_STEPS), y, 0)
            Sleep(CharacterSwitch.DRAG_HOLD_MS)
        finally:
            MouseClick("left", None, None, 1, 0, "U")


class CharacterBubbles:

    # From end to end of the bar, at the top of the selected bubble's ring: the other bubbles start lower.
    BAR = PixelDef("", Position.L, AspectRatio.U, "CharacterBubbles.BAR", {
        Resolution.FHD: [420, 27, 2114, 32, Offset.NONE], Resolution.WUXGA: [420, 39, 2114, 44, Offset.NONE],
        Resolution.QHD: [560, 36, 2845, 43, Offset.NONE], Resolution.WQXGA: [560, 52, 2845, 59, Offset.NONE],
    })
    # The bar is shorter at 16:9 and 16:10.
    BAR_WIDE = PixelDef("", Position.L, AspectRatio.U, "CharacterBubbles.BAR_WIDE", {
        Resolution.FHD: [420, 27, 1474, 32, Offset.NONE], Resolution.WUXGA: [420, 39, 1474, 44, Offset.NONE],
        Resolution.QHD: [560, 36, 1965, 43, Offset.NONE], Resolution.WQXGA: [560, 52, 1965, 59, Offset.NONE],
    })
    # Centers of the 2nd and 16th slots; the pitch is their distance over 14.
    SLOT_2 = PixelDef("", Position.L, AspectRatio.U, "CharacterBubbles.SLOT_2", {
        Resolution.FHD: [606, 67, Offset.NONE], Resolution.WUXGA: [606, 79, Offset.NONE],
        Resolution.QHD: [808, 89, Offset.NONE], Resolution.WQXGA: [808, 105, Offset.NONE],
    })
    SLOT_16 = PixelDef("", Position.L, AspectRatio.U, "CharacterBubbles.SLOT_16", {
        Resolution.FHD: [2118, 67, Offset.NONE], Resolution.WUXGA: [2118, 79, Offset.NONE],
        Resolution.QHD: [2824, 89, Offset.NONE], Resolution.WQXGA: [2824, 105, Offset.NONE],
    })
    Q_HINT = PixelDef("", Position.L, AspectRatio.U, "CharacterBubbles.Q_HINT", {
        Resolution.FHD: [460, 67, Offset.NONE], Resolution.WUXGA: [460, 79, Offset.NONE],
        Resolution.QHD: [612, 89, Offset.NONE], Resolution.WQXGA: [612, 105, Offset.NONE],
    })
    E_HINT = PixelDef("", Position.R, AspectRatio.U, "CharacterBubbles.E_HINT", {
        Resolution.FHD: [2145, 67, Offset.NONE], Resolution.WUXGA: [2145, 79, Offset.NONE],
        Resolution.QHD: [2886, 89, Offset.NONE], Resolution.WQXGA: [2886, 105, Offset.NONE],
    })

    # AHK built KEYS once at load; it reads the QoL keys, so All() builds it after each settings save.
    @classmethod
    def All(cls) -> list:
        keys = CharacterSwitch("Character switch", DetailsMenus.CHARACTER_MARKER,
                               cls.BAR, cls.BAR_WIDE, cls.SLOT_2, cls.SLOT_16, cls.Q_HINT, cls.E_HINT)
        return [keys]
