from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.input.GameInput import MouseClick, MouseMove
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.character.DetailsMenus import DetailsMenus
from hsr_automaton.ui_navigation.keyhints.character.SideMenu import SideMenu
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps
from yorha import MouseGetPos, Sleep
from yorha import Win32Api as api


def _Round(value: float) -> int:
    """AHK Round: halves go away from zero."""
    return int(value + 0.5) if (value >= 0) else -int(-value + 0.5)


# Q and E on the character screens (Details, Light Cone, Traces, Relics, Eidolons, Information):
# click the previous or next character bubble. The selected bubble is the one with the orange ring,
# and the bubbles of the others sit on a fixed grid of slots.
class CharacterSwitch:
    # PixelDef.wait loops forever on 0.
    SEARCH_MS = 1
    RING_VARIATION = 32
    SLOTS = 16
    MOUSEEVENTF_WHEEL = 0x0800
    WHEEL_DELTA = 120
    # Notches per press and which way E scrolls (1 = wheel down, -1 = wheel up).
    WHEEL_NOTCHES = 1
    WHEEL_DIRECTION = 1

    def __init__(self, name: str, marker, ring, ringFirst, slot2, slot16, qHint, eHint) -> None:
        self.name = name
        self.marker = marker
        self.ring = ring
        self.ringFirst = ringFirst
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
        hit = self.ring.Wait(CharacterSwitch.SEARCH_MS, CharacterSwitch.RING_VARIATION, False)
        slot2 = self.slot2.GetCoords()
        if not hit:
            Logger.Log(f"{self.name}: selected bubble not visible, scrolling the bar", LogLevel.VERYVERBOSE)
            self.ScrollBar(step, slot2)
            return
        pitch = (self.slot16.GetCoords()[0] - slot2[0]) / (CharacterSwitch.SLOTS - 2)
        first = self.ringFirst.GetCoords()
        target = _Round((hit[0] - first[0]) / pitch) + 1 + step
        if (target < 1) or (target > CharacterSwitch.SLOTS):
            Logger.Log(f"{self.name}: ring at {hit[0]},{hit[1]}, slot {target} is past the bar, scrolling it",
                       LogLevel.VERYVERBOSE)
            self.ScrollBar(step, slot2)
            return
        clickX = slot2[0] + ((target - 2) * pitch)
        Logger.Log(f"{self.name}: ring at {hit[0]},{hit[1]}, pitch {pitch}, clicking slot {target} at "
                   f"{_Round(clickX)},{slot2[1]}", LogLevel.VERYVERBOSE)
        mouseX, mouseY = MouseGetPos()
        MouseClick("left", clickX, slot2[1], 1, 0)
        Sleep(SideMenu.CURSOR_BACK_MS)
        MouseMove(mouseX, mouseY, 0)

    # Wheel over the bar slides it. Q wheels up, E wheels down; flip WHEEL_DIRECTION if the game does the opposite.
    def ScrollBar(self, step: int, slot2) -> None:
        mouseX, mouseY = MouseGetPos()
        MouseMove(slot2[0], slot2[1], 0)
        delta = -step * CharacterSwitch.WHEEL_DIRECTION * CharacterSwitch.WHEEL_DELTA * CharacterSwitch.WHEEL_NOTCHES
        api.mouseEvent(CharacterSwitch.MOUSEEVENTF_WHEEL, 0, 0, delta & 0xFFFFFFFF, 0)
        Sleep(SideMenu.CURSOR_BACK_MS)
        MouseMove(mouseX, mouseY, 0)


class CharacterBubbles:

    # Only the selected bubble has this orange ring, above the top of the others.
    RING = PixelDef("0xDEA562", Position.L, AspectRatio.U, "CharacterBubbles.RING", {
        Resolution.FHD: [420, 27, 2175, 32, Offset.NONE],
        Resolution.QHD: [560, 36, 2900, 43, Offset.NONE],
    })
    # Left end of that ring when the first bubble is the selected one.
    RING_FIRST = PixelDef("", Position.L, AspectRatio.U, "CharacterBubbles.RING_FIRST", {
        Resolution.FHD: [495, 67, Offset.NONE],
        Resolution.QHD: [660, 89, Offset.NONE],
    })
    # Centers of the 2nd and 16th slots; the pitch is their distance over 14.
    SLOT_2 = PixelDef("", Position.L, AspectRatio.U, "CharacterBubbles.SLOT_2", {
        Resolution.FHD: [606, 67, Offset.NONE],
        Resolution.QHD: [808, 89, Offset.NONE],
    })
    SLOT_16 = PixelDef("", Position.L, AspectRatio.U, "CharacterBubbles.SLOT_16", {
        Resolution.FHD: [2118, 67, Offset.NONE],
        Resolution.QHD: [2824, 89, Offset.NONE],
    })
    Q_HINT = PixelDef("", Position.L, AspectRatio.U, "CharacterBubbles.Q_HINT", {
        Resolution.FHD: [460, 67, Offset.NONE],
        Resolution.QHD: [612, 89, Offset.NONE],
    })
    E_HINT = PixelDef("", Position.R, AspectRatio.U, "CharacterBubbles.E_HINT", {
        Resolution.FHD: [2145, 67, Offset.NONE],
        Resolution.QHD: [2886, 89, Offset.NONE],
    })

    # AHK built KEYS once at load; it reads the QoL keys, so All() builds it after each settings save.
    @classmethod
    def All(cls) -> list:
        keys = CharacterSwitch("Character switch", DetailsMenus.CHARACTER_MARKER,
                               cls.RING, cls.RING_FIRST, cls.SLOT_2, cls.SLOT_16, cls.Q_HINT, cls.E_HINT)
        return [keys]
