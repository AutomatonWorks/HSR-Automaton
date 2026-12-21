from automaton_commons.screen.input.GameInput import MouseClick, MouseMove
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps
from yorha import MouseGetPos


# The vertical menu on the left of Relic Details and Character Details: W and S move to the previous
# and next entry. The current entry is the one whose label is drawn in gold.
# entries: [{"click": PixelDef, "label": PixelDef of the label's area, colored gold}, ...] in menu order.
class SideMenu:
    SELECTED_GOLD = "0xF8D890"
    GOLD_VARIATION = 24
    # PixelDef.wait loops forever on 0.
    SEARCH_MS = 1

    def __init__(self, name: str, marker, entries: list, hintAt) -> None:
        self.name = name
        self.marker = marker
        self.entries = entries
        self._hints = [{"rows": [[QoLKey.Cap(QoLKey.Up)], [QoLKey.Cap(QoLKey.Down)]], "at": hintAt,
                        "style": KeyCaps.TAB, "endArrows": True}]

    def Hints(self) -> list:
        return self._hints

    def IsOnScreen(self):
        return self.marker.IsOnScreen()

    def Keys(self) -> dict:
        return {
            QoLKey.Up: lambda: self.Move(-1),
            QoLKey.Down: lambda: self.Move(1),
        }

    def Move(self, step: int) -> None:
        current = self._CurrentIndex()
        if current == -1:
            Logger.Log(f"{self.name}: no gold label found, not moving", LogLevel.VERYVERBOSE)
            return
        target = current + step
        if (target < 0) or (target >= len(self.entries)):
            return
        mouseX, mouseY = MouseGetPos()
        coords = self.entries[target]["click"].GetCoords()
        MouseClick("left", coords[0], coords[1], 1, 0)
        MouseMove(mouseX, mouseY, 0)

    def _CurrentIndex(self) -> int:
        for index, entry in enumerate(self.entries):
            if entry["label"].Wait(SideMenu.SEARCH_MS, SideMenu.GOLD_VARIATION, False):
                return index
        return -1
