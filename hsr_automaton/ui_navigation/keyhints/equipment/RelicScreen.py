from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


class RelicScreen:

    TITLE = PixelDef("", Position.L, AspectRatio.U, "RelicScreen.TITLE", {
        Resolution.FHD: [98, 37, 315, 68, Offset.NONE],
        Resolution.QHD: [130, 50, 420, 90, Offset.NONE],
    })

    LOCK_ICON = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.LOCK_ICON", {
        Resolution.FHD: [2502, 202, Offset.NONE],
        Resolution.QHD: [3363, 269, Offset.NONE],
    })
    DISCARD_ICON = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.DISCARD_ICON", {
        Resolution.FHD: [2502, 252, Offset.NONE],
        Resolution.QHD: [3363, 336, Offset.NONE],
    })
    # Enhance, or Reroll once the relic is maxed: same button.
    ACTION_BUTTON = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.ACTION_BUTTON", {
        Resolution.FHD: [2428, 991, Offset.NONE],
        Resolution.QHD: [3264, 1321, Offset.NONE],
    })

    # Icons sit at the right screen edge, so their caps go to the left; the button's straddles its bottom-left corner.
    LOCK_HINT = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.LOCK_HINT", {
        Resolution.FHD: [2470, 202, Offset.NONE],
        Resolution.QHD: [3320, 269, Offset.NONE],
    })
    DISCARD_HINT = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.DISCARD_HINT", {
        Resolution.FHD: [2470, 252, Offset.NONE],
        Resolution.QHD: [3320, 336, Offset.NONE],
    })
    ACTION_HINT = PixelDef("", Position.R, AspectRatio.U, "RelicScreen.ACTION_HINT", {
        Resolution.FHD: [2353, 1010, Offset.NONE],
        Resolution.QHD: [3164, 1346, Offset.NONE],
    })

    # AHK built ICON_KEYS and ACTION_KEYS once at load; they read the QoL keys, so All() builds them after each
    # settings save.
    @classmethod
    def All(cls) -> list:
        iconKeys = ButtonKeys("Relic icon keys", OcrMarker(cls.TITLE, "screen.relic_switch"), {
            QoLKey.SecondAction: cls.DISCARD_ICON,
            QoLKey.ThirdAction: cls.LOCK_ICON,
        }, KeyCaps.DARK, {
            QoLKey.SecondAction: cls.DISCARD_HINT,
            QoLKey.ThirdAction: cls.LOCK_HINT,
        })
        actionKeys = ButtonKeys("Relic action key", OcrMarker(cls.TITLE, "screen.relic_switch"), {
            QoLKey.MainAction: cls.ACTION_BUTTON,
        }, KeyCaps.CORNER, {
            QoLKey.MainAction: cls.ACTION_HINT,
        })
        return [iconKeys, actionKeys]
