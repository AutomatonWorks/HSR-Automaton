from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.screen.navigation.ItemGrid import ItemGrid
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.equipment.SalvageGrid import SalvageGrid
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# Inventory > Salvage Relic: WASD walks the relic list, R and T act on the lock and trash icons of the relic card.
class SalvageScreen:

    # The inventory has the same title icon, but not the Smart Discard button.
    TITLE_ICON = PixelDef("0xF4DAA2", Position.L, AspectRatio.U, "SalvageScreen.TITLE_ICON", {
        Resolution.FHD: [62, 81, Offset.NONE], Resolution.WUXGA: [62, 93, Offset.NONE],
        Resolution.QHD: [83, 108, Offset.NONE], Resolution.WQXGA: [83, 124, Offset.NONE],
    })
    SMART_DISCARD = PixelDef("0xE1E1E2", Position.L, AspectRatio.U, "SalvageScreen.SMART_DISCARD", {
        Resolution.FHD: [640, 968, Offset.NONE], Resolution.WUXGA: [640, 1076, Offset.NONE],
        Resolution.QHD: [853, 1291, Offset.NONE], Resolution.WQXGA: [853, 1435, Offset.NONE],
    })
    # The round set icon on the relic card, which is empty while nothing is selected.
    SET_ICON = PixelDef("0xE0E0E1", Position.L, AspectRatio.U, "SalvageScreen.SET_ICON", {
        Resolution.FHD: [439, 129, Offset.NONE], Resolution.WUXGA: [439, 141, Offset.NONE],
        Resolution.QHD: [585, 172, Offset.NONE], Resolution.WQXGA: [585, 188, Offset.NONE],
    })
    # The chosen one of the two options. Their labels place them, so where it is depends on the language.
    CHOSEN_OPTION = PixelDef("0xFFC870", Position.R, AspectRatio.U, "SalvageScreen.CHOSEN_OPTION", {
        Resolution.FHD: [1640, 811, 2340, 813, Offset.NONE], Resolution.WUXGA: [1640, 919, 2340, 921, Offset.NONE],
        Resolution.QHD: [2213, 1082, 3147, 1084, Offset.NONE], Resolution.WQXGA: [2213, 1226, 3147, 1228, Offset.NONE],
    })

    FIRST_TILE = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.FIRST_TILE", {
        Resolution.FHD: [578, 313, Offset.NONE], Resolution.WUXGA: [578, 325, Offset.NONE],
        Resolution.QHD: [771, 417, Offset.NONE], Resolution.WQXGA: [771, 433, Offset.NONE],
    })
    # Last column of the 4th row, as it is with no options bar.
    LAST_TILE = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.LAST_TILE", {
        Resolution.FHD: [2325, 759, Offset.SALVAGE_GRID_COLUMNS], Resolution.WUXGA: [2325, 771, Offset.SALVAGE_GRID_COLUMNS],
        Resolution.QHD: [3267, 1012, Offset.SALVAGE_GRID_COLUMNS], Resolution.WQXGA: [3267, 1028, Offset.SALVAGE_GRID_COLUMNS],
    })
    # Right of the Smart Discard button.
    WASD_AT = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.WASD_AT", {
        Resolution.FHD: [900, 984, Offset.NONE], Resolution.WUXGA: [900, 1092, Offset.NONE],
        Resolution.QHD: [1204, 1311, Offset.NONE], Resolution.WQXGA: [1204, 1455, Offset.NONE],
    })

    LOCK_ICON = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.LOCK_ICON", {
        Resolution.FHD: [438, 268, Offset.NONE], Resolution.WUXGA: [438, 280, Offset.NONE],
        Resolution.QHD: [584, 358, Offset.NONE], Resolution.WQXGA: [584, 374, Offset.NONE],
    })
    DISCARD_ICON = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.DISCARD_ICON", {
        Resolution.FHD: [438, 326, Offset.NONE], Resolution.WUXGA: [438, 338, Offset.NONE],
        Resolution.QHD: [584, 435, Offset.NONE], Resolution.WQXGA: [584, 451, Offset.NONE],
    })

    LOCK_HINT = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.LOCK_HINT", {
        Resolution.FHD: [407, 268, Offset.NONE], Resolution.WUXGA: [407, 280, Offset.NONE],
        Resolution.QHD: [543, 358, Offset.NONE], Resolution.WQXGA: [543, 374, Offset.NONE],
    })
    DISCARD_HINT = PixelDef("", Position.L, AspectRatio.U, "SalvageScreen.DISCARD_HINT", {
        Resolution.FHD: [407, 326, Offset.NONE], Resolution.WUXGA: [407, 338, Offset.NONE],
        Resolution.QHD: [543, 435, Offset.NONE], Resolution.WQXGA: [543, 451, Offset.NONE],
    })

    SCREEN_MARKER = PixelMarker([TITLE_ICON, SMART_DISCARD], 32)
    CARD_MARKER = PixelMarker(SET_ICON, 32)
    OPTIONS_MARKER = PixelMarker(CHOSEN_OPTION, 3)

    # AHK built GRID and KEYS once at load; they read the QoL keys, so All() builds them after each settings save.
    @classmethod
    def All(cls) -> list:
        grid = SalvageGrid("Salvage list", cls.SCREEN_MARKER, cls.FIRST_TILE, cls.LAST_TILE,
                           cls.OPTIONS_MARKER, cls.CARD_MARKER,
                           KeyCaps.WasdHint(cls.WASD_AT), ItemGrid.LEARN_WHEEL_NOTCHES)
        keys = ButtonKeys("Salvage keys", AllMarkers(cls.SCREEN_MARKER, cls.CARD_MARKER), {
            QoLKey.SecondAction: cls.DISCARD_ICON,
            QoLKey.ThirdAction: cls.LOCK_ICON,
        }, KeyCaps.DARK, {
            QoLKey.SecondAction: cls.DISCARD_HINT,
            QoLKey.ThirdAction: cls.LOCK_HINT,
        })
        return [grid, keys]
