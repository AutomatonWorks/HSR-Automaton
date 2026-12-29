from automaton_commons.LibCommon import Click, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.battle.LibBattle import LibBattle
from hsr_automaton.screen.Offset import Offset
from yorha import Sleep, TickCount

# =======================================
# "Battle Paused", which Esc opens in a fight
# =======================================


class PauseMenu:
    CHECK_MS = 25
    POLL_MS = 200
    # Esc closes it again, so it gets time to open
    OPEN_MS = 3000
    # Animations hid the bar for up to 13.5 s, and Esc does nothing then
    TIMEOUT_MS = 60000

    # Under the first tab
    TAB_LINE = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "PauseMenu.TAB_LINE", {
        Resolution.FHD: [1136, 105, Offset.NONE],
        Resolution.QHD: [1528, 140, Offset.NONE],
    })
    # Lets some of the fight through
    CONTINUE_BTN = PixelDef("0xE5E5E5", Position.R, AspectRatio.U, "PauseMenu.CONTINUE_BTN", {
        Resolution.FHD: [2125, 983, Offset.NONE],
        Resolution.QHD: [2860, 1311, Offset.NONE],
    })
    RETREAT_BTN = PixelDef("", Position.R, AspectRatio.U, "PauseMenu.RETREAT_BTN", {
        Resolution.FHD: [1862, 983, Offset.NONE],
        Resolution.QHD: [2510, 1311, Offset.NONE],
    })

    @classmethod
    def IsShown(cls) -> bool:
        return bool(cls.TAB_LINE.Wait(cls.CHECK_MS, 5, False) and cls.CONTINUE_BTN.Wait(cls.CHECK_MS, 16, False))

    # Leads to the stage screen without a question and costs nothing. Returns whether the fight was left.
    # Challenge stands where Retreat was, so it is clicked only while the menu shows.
    @classmethod
    def Retreat(cls) -> bool:
        hasClicked = False
        start = TickCount()
        while (TickCount() - start) < cls.TIMEOUT_MS:
            if cls.IsShown():
                Click(cls.RETREAT_BTN)
                hasClicked = True
                cls._WaitWhile(True)
            elif hasClicked:
                Logger.Log("Retreated from the fight", LogLevel.INFO)
                return True
            elif LibBattle.IsBarShown():
                SendKey("Esc")
                cls._WaitWhile(False)
            Sleep(cls.POLL_MS)
        Logger.Log("The fight could not be left", LogLevel.ERROR)
        return False

    @classmethod
    def _WaitWhile(cls, isShown) -> None:
        start = TickCount()
        while (cls.IsShown() == isShown) and ((TickCount() - start) < cls.OPEN_MS):
            Sleep(cls.POLL_MS)
