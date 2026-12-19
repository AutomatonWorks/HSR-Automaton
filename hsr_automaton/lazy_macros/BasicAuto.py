from automaton_commons.gui.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.GameInput import SendInput
from automaton_commons.utils.BasicAutoCore import BasicAutoCore
from automaton_commons.utils.Logger import Logger, LogLevel
from hsr_automaton.utils.Key import Key
from yorha import GetKeyState, Sleep


class BasicAuto(BasicAutoCore):

    TOGGLE_WALK = False

    # Auto walk. Press hotkey to toggle, or press Move forward physically to cancel.
    @classmethod
    def AutoWalk(cls):
        cls.TOGGLE_WALK = not cls.TOGGLE_WALK
        msg = "Enabled AutoWalk!" if cls.TOGGLE_WALK else "Disabled AutoWalk!"
        Logger.Log(msg, LogLevel.DEBUG)

        if not cls.TOGGLE_WALK:
            return
        StatusOverlay.Step(Locale.Get("basicauto.step_walking"))

        SendInput("{" + Key.MoveForward + " down}")
        while True:
            if (not cls.TOGGLE_WALK) or GetKeyState(Key.MoveForward, "P"):
                cls.TOGGLE_WALK = False
                SendInput("{" + Key.MoveForward + " up}")
                break
            Sleep(100)
