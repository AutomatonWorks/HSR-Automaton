from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


class RelicScreen:

    # The light cone list has the same back arrow, but not the two keys around the slot tabs.
    BACK_ARROW = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "RelicScreen.BACK_ARROW", {
        Resolution.FHD: [2493, 80, Offset.NONE], Resolution.WUXGA: [2493, 92, Offset.NONE],
        Resolution.QHD: [3351, 107, Offset.NONE], Resolution.WQXGA: [3351, 123, Offset.NONE],
    })
    PREVIOUS_SLOT = PixelDef("0x99835A", Position.L, AspectRatio.U, "RelicScreen.PREVIOUS_SLOT", {
        Resolution.FHD: [46, 142, 50, 145, Offset.NONE], Resolution.WUXGA: [46, 154, 50, 157, Offset.NONE],
        Resolution.QHD: [61, 189, 67, 193, Offset.NONE], Resolution.WQXGA: [61, 205, 67, 209, Offset.NONE],
    })
    NEXT_SLOT = PixelDef("0x99835A", Position.L, AspectRatio.U, "RelicScreen.NEXT_SLOT", {
        Resolution.FHD: [549, 142, 554, 145, Offset.NONE], Resolution.WUXGA: [549, 154, 554, 157, Offset.NONE],
        Resolution.QHD: [732, 189, 739, 193, Offset.NONE], Resolution.WQXGA: [732, 205, 739, 209, Offset.NONE],
    })

    LOCK_ICON = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.LOCK_ICON", {
        Resolution.FHD: [2502, 202, Offset.NONE], Resolution.WUXGA: [2502, 214, Offset.NONE],
        Resolution.QHD: [3363, 269, Offset.NONE], Resolution.WQXGA: [3363, 285, Offset.NONE],
    })
    DISCARD_ICON = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.DISCARD_ICON", {
        Resolution.FHD: [2502, 252, Offset.NONE], Resolution.WUXGA: [2502, 264, Offset.NONE],
        Resolution.QHD: [3363, 336, Offset.NONE], Resolution.WQXGA: [3363, 352, Offset.NONE],
    })
    # Enhance, or Reroll once the relic is maxed: same button.
    ACTION_BUTTON = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.ACTION_BUTTON", {
        Resolution.FHD: [2428, 991, Offset.NONE], Resolution.WUXGA: [2428, 1099, Offset.NONE],
        Resolution.QHD: [3264, 1321, Offset.NONE], Resolution.WQXGA: [3264, 1465, Offset.NONE],
    })

    # Icons sit at the right screen edge, so their caps go to the left; the button's straddles its bottom-left corner.
    LOCK_HINT = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.LOCK_HINT", {
        Resolution.FHD: [2470, 202, Offset.NONE], Resolution.WUXGA: [2470, 214, Offset.NONE],
        Resolution.QHD: [3320, 269, Offset.NONE], Resolution.WQXGA: [3320, 285, Offset.NONE],
    })
    DISCARD_HINT = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.DISCARD_HINT", {
        Resolution.FHD: [2470, 252, Offset.NONE], Resolution.WUXGA: [2470, 264, Offset.NONE],
        Resolution.QHD: [3320, 336, Offset.NONE], Resolution.WQXGA: [3320, 352, Offset.NONE],
    })
    ACTION_HINT = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.ACTION_HINT", {
        Resolution.FHD: [2353, 1010, Offset.NONE], Resolution.WUXGA: [2353, 1118, Offset.NONE],
        Resolution.QHD: [3164, 1346, Offset.NONE], Resolution.WQXGA: [3164, 1490, Offset.NONE],
    })

    MARKER = PixelMarker([BACK_ARROW, PREVIOUS_SLOT, NEXT_SLOT], 24)

    # AHK built ICON_KEYS and ACTION_KEYS once at load; they read the QoL keys, so All() builds them after each
    # settings save.
    @classmethod
    def All(cls) -> list:
        iconKeys = ButtonKeys("Relic icon keys", cls.MARKER, {
            QoLKey.SecondAction: cls.DISCARD_ICON,
            QoLKey.ThirdAction: cls.LOCK_ICON,
        }, KeyCaps.DARK, {
            QoLKey.SecondAction: cls.DISCARD_HINT,
            QoLKey.ThirdAction: cls.LOCK_HINT,
        })
        actionKeys = ButtonKeys("Relic action key", cls.MARKER, {
            QoLKey.MainAction: cls.ACTION_BUTTON,
        }, KeyCaps.CORNER, {
            QoLKey.MainAction: cls.ACTION_HINT,
        })
        return [iconKeys, actionKeys]
