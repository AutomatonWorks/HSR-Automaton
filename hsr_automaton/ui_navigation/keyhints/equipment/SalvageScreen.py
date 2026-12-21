from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.screen.navigation.ItemGrid import ItemGrid
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.equipment.SalvageGrid import SalvageGrid
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# The title shows and the relic card on the left holds a relic: only then do its icons exist.
class SalvageCardMarker:
    def __init__(self, title, emptyCard) -> None:
        self.title = title
        self.emptyCard = emptyCard

    def IsOnScreen(self) -> bool:
        return self.title.IsOnScreen() and (not self.emptyCard.IsOnScreen())


# Inventory > Salvage Relic: WASD walks the relic list, R and T act on the lock and trash icons of the relic card.
class SalvageScreen:

    TITLE = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.TITLE", {
        Resolution.FHD: [98, 64, 275, 96, Offset.NONE],
        Resolution.QHD: [130, 86, 370, 128, Offset.NONE],
    })
    # "Select the items to salvage", shown on the card while nothing is selected.
    EMPTY_CARD = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.EMPTY_CARD", {
        Resolution.FHD: [105, 578, 413, 623, Offset.NONE],
        Resolution.QHD: [140, 770, 550, 830, Offset.NONE],
    })
    # Only the options bar has this label.
    OPTIONS_LABEL = PixelDef("", Position.R, AspectRatio.U, "SalvageScreen.OPTIONS_LABEL", {
        Resolution.FHD: [2265, 796, 2515, 838, Offset.NONE],
        Resolution.QHD: [3047, 1061, 3380, 1117, Offset.NONE],
    })

    FIRST_TILE = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.FIRST_TILE", {
        Resolution.FHD: [578, 313, Offset.NONE],
        Resolution.QHD: [771, 417, Offset.NONE],
    })
    # Last column of the 4th row, as it is with no options bar.
    LAST_TILE = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.LAST_TILE", {
        Resolution.FHD: [2325, 759, Offset.NONE],
        Resolution.QHD: [3267, 1012, Offset.NONE],
    })
    # Right of the Smart Discard button.
    WASD_AT = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.WASD_AT", {
        Resolution.FHD: [900, 984, Offset.NONE],
        Resolution.QHD: [1204, 1311, Offset.NONE],
    })

    LOCK_ICON = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.LOCK_ICON", {
        Resolution.FHD: [438, 268, Offset.NONE],
        Resolution.QHD: [584, 358, Offset.NONE],
    })
    DISCARD_ICON = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.DISCARD_ICON", {
        Resolution.FHD: [438, 326, Offset.NONE],
        Resolution.QHD: [584, 435, Offset.NONE],
    })

    LOCK_HINT = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.LOCK_HINT", {
        Resolution.FHD: [407, 268, Offset.NONE],
        Resolution.QHD: [543, 358, Offset.NONE],
    })
    DISCARD_HINT = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.DISCARD_HINT", {
        Resolution.FHD: [407, 326, Offset.NONE],
        Resolution.QHD: [543, 435, Offset.NONE],
    })

    TITLE_MARKER = OcrMarker(TITLE, "screen.salvage_relic")
    EMPTY_CARD_MARKER = OcrMarker(EMPTY_CARD, "screen.select_items_to_salvage")
    OPTIONS_MARKER = OcrMarker(OPTIONS_LABEL, "screen.relic_exp_material")

    # AHK built GRID and KEYS once at load; they read the QoL keys, so All() builds them after each settings save.
    @classmethod
    def All(cls) -> list:
        grid = SalvageGrid("Salvage list", cls.TITLE_MARKER, cls.FIRST_TILE, cls.LAST_TILE,
                           cls.OPTIONS_MARKER, cls.EMPTY_CARD_MARKER,
                           KeyCaps.WasdHint(cls.WASD_AT), ItemGrid.LEARN_WHEEL_NOTCHES)
        keys = ButtonKeys("Salvage keys", SalvageCardMarker(cls.TITLE_MARKER, cls.EMPTY_CARD_MARKER), {
            QoLKey.SecondAction: cls.DISCARD_ICON,
            QoLKey.ThirdAction: cls.LOCK_ICON,
        }, KeyCaps.DARK, {
            QoLKey.SecondAction: cls.DISCARD_HINT,
            QoLKey.ThirdAction: cls.LOCK_HINT,
        })
        return [grid, keys]
