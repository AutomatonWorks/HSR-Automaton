from automaton_commons.LibCommon import MouseWheel
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.screen.input.GameInput import MouseMove
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.ui_navigation.building_target.PortraitSearch import Difference
from yorha import Sleep

NOTCH_DELAY_MS = 20
# a few to find out whether the list is at its top already, then many
FIRST_NOTCHES = 3
NOTCHES = 15
MAX_ROUNDS = 8
SETTLE_MS = 300
# between two pictures of a list that did not move
STILL_DIFFERENCE = 1


# topLeft and bottomRight frame the list, the mouse on spot decides that it is the one that scrolls
def ScrollToTop(topLeft, bottomRight, spot) -> None:
    def Picture():
        return ScreenSnapshot.AreaPixels(topLeft[0], topLeft[1], bottomRight[0] - topLeft[0],
                                         bottomRight[1] - topLeft[1])[:, :, :3]

    MouseMove(int(spot[0]), int(spot[1]), 0)
    # the row under the mouse changes its colour
    Sleep(SETTLE_MS)
    after = Picture()
    notches = FIRST_NOTCHES
    for scrolls in range(MAX_ROUNDS):
        before = after
        for _ in range(notches):
            MouseWheel("WheelUp", 1)
            Sleep(NOTCH_DELAY_MS)
        Sleep(SETTLE_MS)
        after = Picture()
        if Difference(before, after) < STILL_DIFFERENCE:
            Logger.Log(f"The list is at its top after {scrolls} scrolls", LogLevel.DEBUG)
            return
        notches = NOTCHES
    Logger.Log("The list may not be at its top", LogLevel.WARN)
