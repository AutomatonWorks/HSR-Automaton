from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# Relic level-up result: R and T act on the lock and trash icons left of the relic.
class LevelUpScreen:

    TITLE = PixelDef("", Position.C, AspectRatio.U, "LevelUpScreen.TITLE", {
        Resolution.FHD: [1115, 428, 1330, 485, Offset.NONE],
        Resolution.QHD: [1500, 570, 1780, 645, Offset.NONE],
    })

    LOCK_ICON = PixelDef("", Position.L, AspectRatio.U, "LevelUpScreen.LOCK_ICON", {
        Resolution.FHD: [447, 415, Offset.NONE],
        Resolution.QHD: [602, 554, Offset.NONE],
    })
    DISCARD_ICON = PixelDef("", Position.L, AspectRatio.U, "LevelUpScreen.DISCARD_ICON", {
        Resolution.FHD: [447, 477, Offset.NONE],
        Resolution.QHD: [602, 637, Offset.NONE],
    })

    LOCK_HINT = PixelDef("", Position.L, AspectRatio.U, "LevelUpScreen.LOCK_HINT", {
        Resolution.FHD: [414, 415, Offset.NONE],
        Resolution.QHD: [558, 554, Offset.NONE],
    })
    DISCARD_HINT = PixelDef("", Position.L, AspectRatio.U, "LevelUpScreen.DISCARD_HINT", {
        Resolution.FHD: [414, 477, Offset.NONE],
        Resolution.QHD: [558, 637, Offset.NONE],
    })

    # AHK built KEYS once at load; it reads the QoL keys, so All() builds it after each settings save.
    @classmethod
    def All(cls) -> list:
        keys = ButtonKeys("Level up keys", OcrMarker(cls.TITLE, "screen.level_up"), {
            QoLKey.SecondAction: cls.DISCARD_ICON,
            QoLKey.ThirdAction: cls.LOCK_ICON,
        }, KeyCaps.DARK, {
            QoLKey.SecondAction: cls.DISCARD_HINT,
            QoLKey.ThirdAction: cls.LOCK_HINT,
        })
        return [keys]
