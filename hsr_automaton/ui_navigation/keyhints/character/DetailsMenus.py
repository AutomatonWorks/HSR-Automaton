from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.types.PixelDef import PixelDef
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.character.SideMenu import SideMenu


# The left menus of Relic Details (Details / Enhance / Reroll) and Character Details
# (Details / Light Cone / Traces / Relics / Eidolons / Information / Outfits).
class DetailsMenus:

    GOLD = SideMenu.SELECTED_GOLD

    # ---- Relic Details ----
    # "Reroll" only appears in this menu.
    RELIC_MARKER_AREA = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.RELIC_MARKER_AREA", {
        Resolution.FHD: [90, 326, 188, 360, Offset.NONE],
        Resolution.QHD: [120, 435, 250, 480, Offset.NONE],
    })
    RELIC_DETAILS_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.RELIC_DETAILS_CLICK", {
        Resolution.FHD: [142, 154, Offset.NONE],
        Resolution.QHD: [190, 205, Offset.NONE],
    })
    RELIC_ENHANCE_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.RELIC_ENHANCE_CLICK", {
        Resolution.FHD: [142, 248, Offset.NONE],
        Resolution.QHD: [190, 330, Offset.NONE],
    })
    RELIC_REROLL_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.RELIC_REROLL_CLICK", {
        Resolution.FHD: [142, 341, Offset.NONE],
        Resolution.QHD: [190, 454, Offset.NONE],
    })
    RELIC_DETAILS_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.RELIC_DETAILS_LABEL", {
        Resolution.FHD: [98, 142, 180, 167, Offset.NONE],
        Resolution.QHD: [131, 190, 240, 222, Offset.NONE],
    })
    RELIC_ENHANCE_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.RELIC_ENHANCE_LABEL", {
        Resolution.FHD: [98, 237, 203, 260, Offset.NONE],
        Resolution.QHD: [131, 316, 270, 346, Offset.NONE],
    })
    RELIC_REROLL_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.RELIC_REROLL_LABEL", {
        Resolution.FHD: [98, 330, 173, 353, Offset.NONE],
        Resolution.QHD: [131, 440, 230, 470, Offset.NONE],
    })
    # W over S in one column left of the icons, like Genshin's.
    RELIC_HINT = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.RELIC_HINT", {
        Resolution.FHD: [23, 154, Offset.NONE],
        Resolution.QHD: [30, 205, Offset.NONE],
    })

    # ---- Character Details ----
    # "Information" only appears in this menu.
    CHARACTER_MARKER_AREA = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_MARKER_AREA", {
        Resolution.FHD: [210, 604, 368, 641, Offset.NONE],
        Resolution.QHD: [280, 805, 490, 855, Offset.NONE],
    })
    CHARACTER_DETAILS_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_DETAILS_CLICK", {
        Resolution.FHD: [255, 154, Offset.NONE],
        Resolution.QHD: [340, 205, Offset.NONE],
    })
    CHARACTER_LIGHT_CONE_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_LIGHT_CONE_CLICK", {
        Resolution.FHD: [255, 248, Offset.NONE],
        Resolution.QHD: [340, 330, Offset.NONE],
    })
    CHARACTER_TRACES_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_TRACES_CLICK", {
        Resolution.FHD: [255, 341, Offset.NONE],
        Resolution.QHD: [340, 454, Offset.NONE],
    })
    CHARACTER_RELICS_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_RELICS_CLICK", {
        Resolution.FHD: [255, 435, Offset.NONE],
        Resolution.QHD: [340, 580, Offset.NONE],
    })
    CHARACTER_EIDOLONS_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_EIDOLONS_CLICK", {
        Resolution.FHD: [255, 527, Offset.NONE],
        Resolution.QHD: [340, 703, Offset.NONE],
    })
    CHARACTER_INFORMATION_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_INFORMATION_CLICK", {
        Resolution.FHD: [255, 622, Offset.NONE],
        Resolution.QHD: [340, 829, Offset.NONE],
    })
    CHARACTER_OUTFITS_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_OUTFITS_CLICK", {
        Resolution.FHD: [255, 715, Offset.NONE],
        Resolution.QHD: [340, 953, Offset.NONE],
    })
    CHARACTER_DETAILS_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_DETAILS_LABEL", {
        Resolution.FHD: [218, 142, 308, 167, Offset.NONE],
        Resolution.QHD: [291, 190, 410, 222, Offset.NONE],
    })
    CHARACTER_LIGHT_CONE_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_LIGHT_CONE_LABEL", {
        Resolution.FHD: [218, 236, 345, 260, Offset.NONE],
        Resolution.QHD: [291, 315, 460, 347, Offset.NONE],
    })
    CHARACTER_TRACES_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_TRACES_LABEL", {
        Resolution.FHD: [218, 329, 304, 353, Offset.NONE],
        Resolution.QHD: [291, 439, 405, 471, Offset.NONE],
    })
    CHARACTER_RELICS_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_RELICS_LABEL", {
        Resolution.FHD: [218, 424, 293, 448, Offset.NONE],
        Resolution.QHD: [291, 565, 390, 597, Offset.NONE],
    })
    CHARACTER_EIDOLONS_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_EIDOLONS_LABEL", {
        Resolution.FHD: [218, 516, 319, 540, Offset.NONE],
        Resolution.QHD: [291, 688, 425, 720, Offset.NONE],
    })
    CHARACTER_INFORMATION_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_INFORMATION_LABEL", {
        Resolution.FHD: [218, 611, 356, 635, Offset.NONE],
        Resolution.QHD: [291, 814, 475, 846, Offset.NONE],
    })
    CHARACTER_OUTFITS_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_OUTFITS_LABEL", {
        Resolution.FHD: [218, 704, 308, 728, Offset.NONE],
        Resolution.QHD: [291, 938, 410, 970, Offset.NONE],
    })
    CHARACTER_HINT = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_HINT", {
        Resolution.FHD: [129, 154, Offset.NONE],
        Resolution.QHD: [172, 205, Offset.NONE],
    })

    RELIC_MARKER = OcrMarker(RELIC_MARKER_AREA, "screen.reroll")
    CHARACTER_MARKER = OcrMarker(CHARACTER_MARKER_AREA, "screen.information")

    # AHK built RELIC_MENU and CHARACTER_MENU once at load; they read the QoL keys, so these build them after
    # each settings save.
    @classmethod
    def RelicMenu(cls) -> SideMenu:
        return SideMenu("Relic details menu", cls.RELIC_MARKER, [
            {"click": cls.RELIC_DETAILS_CLICK, "label": cls.RELIC_DETAILS_LABEL},
            {"click": cls.RELIC_ENHANCE_CLICK, "label": cls.RELIC_ENHANCE_LABEL},
            {"click": cls.RELIC_REROLL_CLICK, "label": cls.RELIC_REROLL_LABEL},
        ], cls.RELIC_HINT)

    @classmethod
    def CharacterMenu(cls) -> SideMenu:
        return SideMenu("Character details menu", cls.CHARACTER_MARKER, [
            {"click": cls.CHARACTER_DETAILS_CLICK, "label": cls.CHARACTER_DETAILS_LABEL},
            {"click": cls.CHARACTER_LIGHT_CONE_CLICK, "label": cls.CHARACTER_LIGHT_CONE_LABEL},
            {"click": cls.CHARACTER_TRACES_CLICK, "label": cls.CHARACTER_TRACES_LABEL},
            {"click": cls.CHARACTER_RELICS_CLICK, "label": cls.CHARACTER_RELICS_LABEL},
            {"click": cls.CHARACTER_EIDOLONS_CLICK, "label": cls.CHARACTER_EIDOLONS_LABEL},
            {"click": cls.CHARACTER_INFORMATION_CLICK, "label": cls.CHARACTER_INFORMATION_LABEL},
            {"click": cls.CHARACTER_OUTFITS_CLICK, "label": cls.CHARACTER_OUTFITS_LABEL},
        ], cls.CHARACTER_HINT)

    @classmethod
    def All(cls) -> list:
        return [cls.RelicMenu(), cls.CharacterMenu()]
