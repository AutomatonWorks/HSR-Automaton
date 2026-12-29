from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click
from automaton_commons.screen.capture.LibScreen import GetGameCenter
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.utils.reporting.ScreenPicture import KeepPicture
from yorha import MouseMove, Sleep, TickCount
from yorha.Navigation import WaitGone

# =======================================
# What the screens before and after a fight share
# =======================================


class BattleScreen:
    PICTURE = "combat_stopped.png"
    BUTTON_VARIATION = 8
    HOVER_FADE_MS = 300
    SHOW_TIMEOUT_MS = 3000
    LEAVE_TIMEOUT_MS = 15000
    RETRY_MS = 3000

    # A button under the mouse turns white, so its colour check fails
    @classmethod
    def MouseAway(cls) -> None:
        center = GetGameCenter()
        MouseMove(int(center[0]), int(center[1]), 0)
        Sleep(cls.HOVER_FADE_MS)

    # Clicks the button until it is gone, and stops the run when it never showed or never left
    @classmethod
    def Press(cls, button) -> None:
        Logger.Log(f"Pressing {button.name}", LogLevel.DEBUG)
        cls.MouseAway()
        if not button.Wait(cls.SHOW_TIMEOUT_MS, cls.BUTTON_VARIATION):
            cls.StopOnUnknownScreen()
        start = TickCount()
        while (TickCount() - start) < cls.LEAVE_TIMEOUT_MS:
            Click(button)
            cls.MouseAway()
            if WaitGone(button, cls.RETRY_MS, cls.BUTTON_VARIATION):
                return
        cls.StopOnUnknownScreen()

    @classmethod
    def StopOnUnknownScreen(cls) -> None:
        cls.StopWithPicture("battle.unknown_screen")

    # leave runs once the picture is taken
    @classmethod
    def StopWithPicture(cls, messageKey, leave=None) -> None:
        path = KeepPicture(cls.PICTURE)
        Logger.Log(f"The combat stopped ({messageKey}): {path}", LogLevel.ERROR)
        if leave is not None:
            leave()
        raise RuntimeError(Locale.Get(messageKey).replace("{path}", path))
