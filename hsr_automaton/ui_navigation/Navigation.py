from automaton_commons.LibCommon import SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, ScreenNavError
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game


# Quick Esc spam inside the menus: running out of loops here is expected, the call after it is the real back-out
def LeaveMenus():
    try:
        BackToScreen(Game.UI.CHARA_ICON, 2, 200, 400)
    except ScreenNavError:
        pass
    BackToScreen(Game.UI.CHARA_ICON, 10, 500, 400)


class Back:
    # Top right X button
    NORMAL = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "Back.NORMAL", {
        Resolution.FHD: [2411, 31, Offset.NONE],
        Resolution.QHD: [3134, 40, Offset.NONE],
    })

    # Specific functions only for the most used BACK's
    @classmethod
    def WaitForBackNormalButton(cls, delay=20000):
        return cls.NORMAL.Wait(delay, 0, LoggerModule.LOG_WAIT)

    @staticmethod
    def Once():
        Logger.Log("Pressing back button once", LogLevel.VERYVERBOSE)
        SendKey("esc")


# AHK names 1_OPTIONS and 2_OPTIONS are not valid Python identifiers
class Confirm:
    OPTIONS_1 = PixelDef("0x313131", Position.C, AspectRatio.U, "Confirm.1_OPTIONS", {
        Resolution.FHD: [1143, 904, Offset.NONE],
        Resolution.QHD: [1486, 1175, Offset.NONE],
    })
    OPTIONS_2 = PixelDef("0x313131", Position.C, AspectRatio.U, "Confirm.2_OPTIONS", {
        Resolution.FHD: [1330, 742, Offset.NONE],
        Resolution.QHD: [1729, 965, Offset.NONE],
    })

    # BOTTOM OF THE SCREEN
    # - bottom right
    BOTTOM_RIGHT = PixelDef("0xECE5D8", Position.R, AspectRatio.U, "Confirm.BOTTOM_RIGHT", {
        Resolution.FHD: [2300, 1000, Offset.NONE],
        Resolution.QHD: [2990, 1300, Offset.NONE],
    })


class Cancel:
    OPTIONS_2 = PixelDef("0x313131", Position.C, AspectRatio.U, "Cancel.2_OPTIONS", {
        Resolution.FHD: [922, 742, Offset.NONE],
        Resolution.QHD: [1199, 965, Offset.NONE],
    })

    MW_2_OPTIONS = PixelDef("0xFAFBFC", Position.C, AspectRatio.U, "Cancel.MW_2_OPTIONS", {
        Resolution.FHD: [1000, 880, Offset.NONE],
        Resolution.QHD: [1300, 1144, Offset.NONE],
    })
