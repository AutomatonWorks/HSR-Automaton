from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# Relic Details > Enhance tab: F clicks the Enhance button.
class EnhanceScreen:

    # Reroll has the same button, so the border of Auto-Add must show too. Its right end stays clear of item tooltips.
    AUTO_ADD_TOP = PixelDef("0x7D8797", Position.R, AspectRatio.U, "EnhanceScreen.AUTO_ADD_TOP", {
        Resolution.FHD: [2497, 637, 2499, 645, Offset.NONE], Resolution.WUXGA: [2497, 745, 2499, 753, Offset.NONE],
        Resolution.QHD: [3356, 849, 3359, 860, Offset.NONE], Resolution.WQXGA: [3356, 993, 3359, 1004, Offset.NONE],
    })
    AUTO_ADD_BOTTOM = PixelDef("0x7D8797", Position.R, AspectRatio.U, "EnhanceScreen.AUTO_ADD_BOTTOM", {
        Resolution.FHD: [2497, 667, 2499, 675, Offset.NONE], Resolution.WUXGA: [2497, 775, 2499, 783, Offset.NONE],
        Resolution.QHD: [3356, 889, 3359, 900, Offset.NONE], Resolution.WQXGA: [3356, 1033, 3359, 1044, Offset.NONE],
    })
    # Above and below the label, halfway between its grey and the white it has under the mouse.
    BUTTON_TOP = PixelDef("0xF0F0F0", Position.R, AspectRatio.U, "EnhanceScreen.BUTTON_TOP", {
        Resolution.FHD: [2420, 973, Offset.NONE], Resolution.WUXGA: [2420, 1081, Offset.NONE],
        Resolution.QHD: [3253, 1297, Offset.NONE], Resolution.WQXGA: [3253, 1441, Offset.NONE],
    })
    BUTTON_BOTTOM = PixelDef("0xF0F0F0", Position.R, AspectRatio.U, "EnhanceScreen.BUTTON_BOTTOM", {
        Resolution.FHD: [2330, 1017, Offset.NONE], Resolution.WUXGA: [2330, 1125, Offset.NONE],
        Resolution.QHD: [3133, 1356, Offset.NONE], Resolution.WQXGA: [3133, 1500, Offset.NONE],
    })
    BUTTON = PixelDef("", Position.R, AspectRatio.U, "EnhanceScreen.BUTTON", {
        Resolution.FHD: [2326, 992, Offset.NONE], Resolution.WUXGA: [2326, 1100, Offset.NONE],
        Resolution.QHD: [3127, 1319, Offset.NONE], Resolution.WQXGA: [3127, 1463, Offset.NONE],
    })
    # Straddles the button's bottom-left corner.
    HINT = PixelDef("", Position.R, AspectRatio.U, "EnhanceScreen.HINT", {
        Resolution.FHD: [2146, 1011, Offset.NONE], Resolution.WUXGA: [2146, 1119, Offset.NONE],
        Resolution.QHD: [2889, 1347, Offset.NONE], Resolution.WQXGA: [2889, 1491, Offset.NONE],
    })

    MARKER = PixelMarker([AUTO_ADD_TOP, AUTO_ADD_BOTTOM, BUTTON_TOP, BUTTON_BOTTOM], 32)

    # AHK built KEYS once at load; it reads the QoL keys, so All() builds it after each settings save.
    @classmethod
    def All(cls) -> list:
        keys = ButtonKeys("Enhance key", cls.MARKER, {
            QoLKey.MainAction: cls.BUTTON,
        }, KeyCaps.CORNER, {
            QoLKey.MainAction: cls.HINT,
        })
        return [keys]
