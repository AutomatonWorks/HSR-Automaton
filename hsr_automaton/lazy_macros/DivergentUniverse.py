from automaton_commons.LibCommon import Click
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics import Logger as LoggerModule
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset


class DU:
    EQ = PixelDef("0x6DE5A7", Position.C, AspectRatio.U, "DU.EQ", {
        Resolution.FHD: [515, 225, 2015, 300, Offset.NONE],
        Resolution.QHD: [700, 300, 2700, 400, Offset.NONE],
    })
    FULL_EQ = PixelDef("0x56ECE9", Position.C, AspectRatio.U, "DU.FULL_EQ", {
        Resolution.FHD: [515, 225, 2015, 300, Offset.NONE],
        Resolution.QHD: [700, 300, 2700, 400, Offset.NONE],
    })
    CONFIRM_1 = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "DU.CONFIRM_1", {
        Resolution.FHD: [2337, 961, Offset.NONE],
        Resolution.QHD: [3129, 1281, Offset.NONE],
    })

    @classmethod
    def Contextual(cls):
        Logger.Log("Contextual DU", LogLevel.INFO)
        Click(cls.CONFIRM_1)

    @classmethod
    def OnEquation(cls):
        clickThere = cls.EQ.Wait(25, 5, LoggerModule.LOG_WAIT)
        if clickThere:
            Click(clickThere)
            Click(cls.CONFIRM_1)
            return True
        return False
