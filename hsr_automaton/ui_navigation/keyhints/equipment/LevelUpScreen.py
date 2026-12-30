from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# Relic level-up result: R and T act on the lock and trash icons left of the relic.
class LevelUpScreen:

    # The two lines that frame the banner: the title between them moves with the number of stats.
    TOP_LINE = PixelDef("0x367581", Position.C, AspectRatio.U, "LevelUpScreen.TOP_LINE", {
        Resolution.FHD: [1295, 324, Offset.NONE],
        Resolution.QHD: [1740, 433, Offset.NONE],
    })
    BOTTOM_LINE = PixelDef("0x367581", Position.C, AspectRatio.U, "LevelUpScreen.BOTTOM_LINE", {
        Resolution.FHD: [1820, 754, Offset.NONE],
        Resolution.QHD: [2440, 1006, Offset.NONE],
    })

    LOCK_ICON = PixelDef("", Position.L, AspectRatio.U, "LevelUpScreen.LOCK_ICON", {
        Resolution.FHD: [447, 415, Offset.LEVEL_UP_ICONS],
        Resolution.QHD: [602, 554, Offset.LEVEL_UP_ICONS],
    })
    DISCARD_ICON = PixelDef("", Position.L, AspectRatio.U, "LevelUpScreen.DISCARD_ICON", {
        Resolution.FHD: [447, 477, Offset.LEVEL_UP_ICONS],
        Resolution.QHD: [602, 637, Offset.LEVEL_UP_ICONS],
    })

    LOCK_HINT = PixelDef("", Position.L, AspectRatio.U, "LevelUpScreen.LOCK_HINT", {
        Resolution.FHD: [414, 415, Offset.LEVEL_UP_ICONS],
        Resolution.QHD: [558, 554, Offset.LEVEL_UP_ICONS],
    })
    DISCARD_HINT = PixelDef("", Position.L, AspectRatio.U, "LevelUpScreen.DISCARD_HINT", {
        Resolution.FHD: [414, 477, Offset.LEVEL_UP_ICONS],
        Resolution.QHD: [558, 637, Offset.LEVEL_UP_ICONS],
    })

    MARKER = PixelMarker([TOP_LINE, BOTTOM_LINE], 16)

    # AHK built KEYS once at load; it reads the QoL keys, so All() builds it after each settings save.
    @classmethod
    def All(cls) -> list:
        keys = ButtonKeys("Level up keys", cls.MARKER, {
            QoLKey.SecondAction: cls.DISCARD_ICON,
            QoLKey.ThirdAction: cls.LOCK_ICON,
        }, KeyCaps.DARK, {
            QoLKey.SecondAction: cls.DISCARD_HINT,
            QoLKey.ThirdAction: cls.LOCK_HINT,
        })
        return [keys]
