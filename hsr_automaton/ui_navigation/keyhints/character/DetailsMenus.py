from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.markers.PixelMarker import PixelMarker
from automaton_commons.types.PixelDef import PixelDef
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.keyhints.character.SideMenu import SideMenu


# The left menus of Relic Details (Details / Enhance / Reroll) and Character Details
# (Details / Light Cone / Traces / Relics / Eidolons / Information / Outfits).
class DetailsMenus:

    GOLD = SideMenu.SELECTED_GOLD

    # ---- Relic Details ----
    # The Reroll icon: only this menu has it. Halfway between white and the gold it has while selected.
    REROLL_ICON = PixelDef("0xFFEDC8", Position.L, AspectRatio.U, "DetailsMenus.REROLL_ICON", {
        Resolution.FHD: [59, 343, Offset.NONE], Resolution.WUXGA: [59, 355, Offset.NONE],
        Resolution.QHD: [79, 457, Offset.NONE], Resolution.WQXGA: [79, 473, Offset.NONE],
    })
    # The dark gap in that icon, so a white screen is not taken for it.
    REROLL_GAP = PixelDef("0x2A2530", Position.L, AspectRatio.U, "DetailsMenus.REROLL_GAP", {
        Resolution.FHD: [69, 343, 71, 345, Offset.NONE], Resolution.WUXGA: [69, 355, 71, 357, Offset.NONE],
        Resolution.QHD: [92, 457, 95, 460, Offset.NONE], Resolution.WQXGA: [92, 473, 95, 476, Offset.NONE],
    })
    RELIC_DETAILS_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.RELIC_DETAILS_CLICK", {
        Resolution.FHD: [142, 154, Offset.NONE], Resolution.WUXGA: [142, 166, Offset.NONE],
        Resolution.QHD: [190, 205, Offset.NONE], Resolution.WQXGA: [190, 221, Offset.NONE],
    })
    RELIC_ENHANCE_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.RELIC_ENHANCE_CLICK", {
        Resolution.FHD: [142, 248, Offset.NONE], Resolution.WUXGA: [142, 260, Offset.NONE],
        Resolution.QHD: [190, 330, Offset.NONE], Resolution.WQXGA: [190, 346, Offset.NONE],
    })
    RELIC_REROLL_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.RELIC_REROLL_CLICK", {
        Resolution.FHD: [142, 341, Offset.NONE], Resolution.WUXGA: [142, 353, Offset.NONE],
        Resolution.QHD: [190, 454, Offset.NONE], Resolution.WQXGA: [190, 470, Offset.NONE],
    })
    RELIC_DETAILS_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.RELIC_DETAILS_LABEL", {
        Resolution.FHD: [98, 142, 180, 167, Offset.NONE], Resolution.WUXGA: [98, 154, 180, 179, Offset.NONE],
        Resolution.QHD: [131, 190, 240, 222, Offset.NONE], Resolution.WQXGA: [131, 206, 240, 238, Offset.NONE],
    })
    RELIC_ENHANCE_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.RELIC_ENHANCE_LABEL", {
        Resolution.FHD: [98, 237, 203, 260, Offset.NONE], Resolution.WUXGA: [98, 249, 203, 272, Offset.NONE],
        Resolution.QHD: [131, 316, 270, 346, Offset.NONE], Resolution.WQXGA: [131, 332, 270, 362, Offset.NONE],
    })
    RELIC_REROLL_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.RELIC_REROLL_LABEL", {
        Resolution.FHD: [98, 330, 173, 353, Offset.NONE], Resolution.WUXGA: [98, 342, 173, 365, Offset.NONE],
        Resolution.QHD: [131, 440, 230, 470, Offset.NONE], Resolution.WQXGA: [131, 456, 230, 486, Offset.NONE],
    })
    # W over S in one column left of the icons, like Genshin's.
    RELIC_HINT = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.RELIC_HINT", {
        Resolution.FHD: [23, 154, Offset.NONE], Resolution.WUXGA: [23, 166, Offset.NONE],
        Resolution.QHD: [30, 205, Offset.NONE], Resolution.WQXGA: [30, 221, Offset.NONE],
    })

    # ---- Character Details ----
    # Two edges of the Information icon: only this menu has it, white or gold like the Reroll icon.
    INFORMATION_LEFT = PixelDef("0xFFEDC8", Position.L, AspectRatio.U, "DetailsMenus.INFORMATION_LEFT", {
        Resolution.FHD: [166, 624, Offset.NONE], Resolution.WUXGA: [166, 636, Offset.NONE],
        Resolution.QHD: [221, 832, Offset.NONE], Resolution.WQXGA: [221, 848, Offset.NONE],
    })
    INFORMATION_TOP = PixelDef("0xFFEDC8", Position.L, AspectRatio.U, "DetailsMenus.INFORMATION_TOP", {
        Resolution.FHD: [182, 610, Offset.NONE], Resolution.WUXGA: [182, 622, Offset.NONE],
        Resolution.QHD: [243, 813, Offset.NONE], Resolution.WQXGA: [243, 829, Offset.NONE],
    })
    # The gold title icon, so a white screen is not taken for the menu.
    TITLE_ICON = PixelDef("0xE5CA94", Position.L, AspectRatio.U, "DetailsMenus.TITLE_ICON", {
        Resolution.FHD: [70, 46, Offset.NONE], Resolution.WUXGA: [70, 58, Offset.NONE],
        Resolution.QHD: [93, 61, Offset.NONE], Resolution.WQXGA: [93, 77, Offset.NONE],
    })
    CHARACTER_DETAILS_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_DETAILS_CLICK", {
        Resolution.FHD: [255, 154, Offset.NONE], Resolution.WUXGA: [255, 166, Offset.NONE],
        Resolution.QHD: [340, 205, Offset.NONE], Resolution.WQXGA: [340, 221, Offset.NONE],
    })
    CHARACTER_LIGHT_CONE_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_LIGHT_CONE_CLICK", {
        Resolution.FHD: [255, 248, Offset.NONE], Resolution.WUXGA: [255, 260, Offset.NONE],
        Resolution.QHD: [340, 330, Offset.NONE], Resolution.WQXGA: [340, 346, Offset.NONE],
    })
    CHARACTER_TRACES_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_TRACES_CLICK", {
        Resolution.FHD: [255, 341, Offset.NONE], Resolution.WUXGA: [255, 353, Offset.NONE],
        Resolution.QHD: [340, 454, Offset.NONE], Resolution.WQXGA: [340, 470, Offset.NONE],
    })
    CHARACTER_RELICS_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_RELICS_CLICK", {
        Resolution.FHD: [255, 435, Offset.NONE], Resolution.WUXGA: [255, 447, Offset.NONE],
        Resolution.QHD: [340, 580, Offset.NONE], Resolution.WQXGA: [340, 596, Offset.NONE],
    })
    CHARACTER_EIDOLONS_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_EIDOLONS_CLICK", {
        Resolution.FHD: [255, 527, Offset.NONE], Resolution.WUXGA: [255, 539, Offset.NONE],
        Resolution.QHD: [340, 703, Offset.NONE], Resolution.WQXGA: [340, 719, Offset.NONE],
    })
    CHARACTER_INFORMATION_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_INFORMATION_CLICK", {
        Resolution.FHD: [255, 622, Offset.NONE], Resolution.WUXGA: [255, 634, Offset.NONE],
        Resolution.QHD: [340, 829, Offset.NONE], Resolution.WQXGA: [340, 845, Offset.NONE],
    })
    CHARACTER_OUTFITS_CLICK = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_OUTFITS_CLICK", {
        Resolution.FHD: [255, 715, Offset.NONE], Resolution.WUXGA: [255, 727, Offset.NONE],
        Resolution.QHD: [340, 953, Offset.NONE], Resolution.WQXGA: [340, 969, Offset.NONE],
    })
    CHARACTER_DETAILS_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_DETAILS_LABEL", {
        Resolution.FHD: [218, 142, 308, 167, Offset.NONE], Resolution.WUXGA: [218, 154, 308, 179, Offset.NONE],
        Resolution.QHD: [291, 190, 410, 222, Offset.NONE], Resolution.WQXGA: [291, 206, 410, 238, Offset.NONE],
    })
    CHARACTER_LIGHT_CONE_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_LIGHT_CONE_LABEL", {
        Resolution.FHD: [218, 236, 345, 260, Offset.NONE], Resolution.WUXGA: [218, 248, 345, 272, Offset.NONE],
        Resolution.QHD: [291, 315, 460, 347, Offset.NONE], Resolution.WQXGA: [291, 331, 460, 363, Offset.NONE],
    })
    CHARACTER_TRACES_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_TRACES_LABEL", {
        Resolution.FHD: [218, 329, 304, 353, Offset.NONE], Resolution.WUXGA: [218, 341, 304, 365, Offset.NONE],
        Resolution.QHD: [291, 439, 405, 471, Offset.NONE], Resolution.WQXGA: [291, 455, 405, 487, Offset.NONE],
    })
    CHARACTER_RELICS_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_RELICS_LABEL", {
        Resolution.FHD: [218, 424, 293, 448, Offset.NONE], Resolution.WUXGA: [218, 436, 293, 460, Offset.NONE],
        Resolution.QHD: [291, 565, 390, 597, Offset.NONE], Resolution.WQXGA: [291, 581, 390, 613, Offset.NONE],
    })
    CHARACTER_EIDOLONS_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_EIDOLONS_LABEL", {
        Resolution.FHD: [218, 516, 319, 540, Offset.NONE], Resolution.WUXGA: [218, 528, 319, 552, Offset.NONE],
        Resolution.QHD: [291, 688, 425, 720, Offset.NONE], Resolution.WQXGA: [291, 704, 425, 736, Offset.NONE],
    })
    CHARACTER_INFORMATION_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_INFORMATION_LABEL", {
        Resolution.FHD: [218, 611, 356, 635, Offset.NONE], Resolution.WUXGA: [218, 623, 356, 647, Offset.NONE],
        Resolution.QHD: [291, 814, 475, 846, Offset.NONE], Resolution.WQXGA: [291, 830, 475, 862, Offset.NONE],
    })
    CHARACTER_OUTFITS_LABEL = PixelDef(GOLD, Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_OUTFITS_LABEL", {
        Resolution.FHD: [218, 704, 308, 728, Offset.NONE], Resolution.WUXGA: [218, 716, 308, 740, Offset.NONE],
        Resolution.QHD: [291, 938, 410, 970, Offset.NONE], Resolution.WQXGA: [291, 954, 410, 986, Offset.NONE],
    })
    CHARACTER_HINT = PixelDef("", Position.L, AspectRatio.U, "DetailsMenus.CHARACTER_HINT", {
        Resolution.FHD: [129, 154, Offset.NONE], Resolution.WUXGA: [129, 166, Offset.NONE],
        Resolution.QHD: [172, 205, Offset.NONE], Resolution.WQXGA: [172, 221, Offset.NONE],
    })

    RELIC_MARKER = AllMarkers(PixelMarker(REROLL_ICON, 62), PixelMarker(REROLL_GAP, 40))
    CHARACTER_MARKER = AllMarkers(PixelMarker([INFORMATION_LEFT, INFORMATION_TOP], 62), PixelMarker(TITLE_ICON, 24))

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
