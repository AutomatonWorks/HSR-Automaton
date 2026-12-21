from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.navigation.ButtonKeys import ButtonKeys
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


# Relic Details > Enhance tab: F clicks the Enhance button.
class EnhanceScreen:

    # The button's own label, so the Details and Reroll tabs (no such button) never arm F.
    BUTTON_LABEL = PixelDef("", Position.R, AspectRatio.U, "EnhanceScreen.BUTTON_LABEL", {
        Resolution.FHD: [2250, 972, 2400, 1012, Offset.NONE],
        Resolution.QHD: [3030, 1295, 3230, 1345, Offset.NONE],
    })
    BUTTON = PixelDef("", Position.R, AspectRatio.U, "EnhanceScreen.BUTTON", {
        Resolution.FHD: [2326, 992, Offset.NONE],
        Resolution.QHD: [3127, 1319, Offset.NONE],
    })
    # Straddles the button's bottom-left corner.
    HINT = PixelDef("", Position.R, AspectRatio.U, "EnhanceScreen.HINT", {
        Resolution.FHD: [2146, 1011, Offset.NONE],
        Resolution.QHD: [2889, 1347, Offset.NONE],
    })

    # AHK built KEYS once at load; it reads the QoL keys, so All() builds it after each settings save.
    @classmethod
    def All(cls) -> list:
        keys = ButtonKeys("Enhance key", OcrMarker(cls.BUTTON_LABEL, "screen.enhance_button"), {
            QoLKey.MainAction: cls.BUTTON,
        }, KeyCaps.CORNER, {
            QoLKey.MainAction: cls.HINT,
        })
        return [keys]
