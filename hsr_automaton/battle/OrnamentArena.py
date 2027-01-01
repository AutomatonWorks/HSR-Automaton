from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.input.GameInput import SendInput
from automaton_commons.screen.navigation.ScreenNav import ScreenNavError
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.battle.BattleScreen import BattleScreen
from hsr_automaton.battle.LibBattle import LibBattle
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.hotkeys.Key import Key
from hsr_automaton.utils.reporting.Report import GlobalReport
from yorha import Sleep, TickCount

# =======================================
# Ornament Extraction from Start Challenge to the first turn: the boss waits in a small arena and has to be attacked
# =======================================


class OrnamentArena:
    TEAM_SIZE = 4
    LOAD_TIMEOUT_MS = 60000
    FIGHT_TIMEOUT_MS = 20000
    POLL_MS = 100
    SETTLE_MS = 1000
    WALK_MS = 1500
    SWITCH_MS = 600
    TECHNIQUE_MS = 1500
    # The HUD is away for longer than this only when the fight begins
    GONE_MS = 1500
    MAX_ATTACKS = 10
    # a little closer after each attack that hit nothing
    STEP_MS = 400
    LEAVE_BOX_MS = 3000

    # A fight was started here and nothing has left the arena since
    _mayBeInside = False

    # "There are no Save Files. Start combat anyway?": the Confirm button and the dark icon in it. "Leave the current
    # area?" has both in the same place.
    class NoSaveFile:
        CONFIRM = PixelDef("0xE2E2E2", Position.C, AspectRatio.U, "NoSaveFile.CONFIRM", {
            Resolution.FHD: [1640, 671, Offset.NONE],
            Resolution.QHD: [2180, 895, Offset.NONE],
        })
        ICON = PixelDef("0x0C0B07", Position.C, AspectRatio.U, "NoSaveFile.ICON", {
            Resolution.FHD: [1434, 671, Offset.NONE],
            Resolution.QHD: [1925, 895, Offset.NONE],
        })

    # The door at the top left that leaves the arena. The phone icon of the open world is white in most of the same places.
    EXIT_DOOR = PixelDef("0xF0F0F0", Position.L, AspectRatio.U, "OrnamentArena.EXIT_DOOR", {
        Resolution.FHD: [52, 82, Offset.NONE],
        Resolution.QHD: [69, 110, Offset.NONE],
    })
    EXIT_ARROW = PixelDef("0xEEEEEE", Position.L, AspectRatio.U, "OrnamentArena.EXIT_ARROW", {
        Resolution.FHD: [23, 72, Offset.NONE],
        Resolution.QHD: [30, 96, Offset.NONE],
    })

    # After Start Challenge or One More Time, until the fight runs
    @classmethod
    def StartFight(cls) -> None:
        Logger.Log("--> OrnamentArena.StartFight", LogLevel.DEBUG)
        cls._mayBeInside = True
        cls._WaitForArena()
        if LibBattle.IsBarShown():
            return
        StatusOverlay.Step(Locale.Get("battle.step_techniques"))
        Sleep(cls.SETTLE_MS)
        cls._Walk(cls.WALK_MS)
        if not cls._UseTechniques():
            cls._Attack()
        if not cls._WaitUntil(LibBattle.IsBarShown, cls.FIGHT_TIMEOUT_MS):
            BattleScreen.StopOnUnknownScreen()

    @classmethod
    def _WaitForArena(cls) -> None:
        start = TickCount()
        while (TickCount() - start) < cls.LOAD_TIMEOUT_MS:
            if cls.IsShown() or LibBattle.IsBarShown():
                return
            if cls._IsConfirmShown():
                Logger.Log("There is no save file: fighting without one", LogLevel.WARN)
                GlobalReport.MissSaveFile()
                Click(cls.NoSaveFile.CONFIRM)
                Sleep(cls.SETTLE_MS)
            Sleep(cls.POLL_MS)
        BattleScreen.StopOnUnknownScreen()

    # Leave between the parts of a run, which waits for a late exit door only after a fight in the arena
    @classmethod
    def LeaveAfterFight(cls) -> None:
        if cls._mayBeInside or cls.IsShown():
            cls.Leave()

    # Back to the open world, whose character icon the arena has too. Does nothing outside the arena.
    @classmethod
    def Leave(cls) -> None:
        # the exit door may show a moment after the character icon
        if not cls._WaitUntil(cls.IsShown, cls.SETTLE_MS):
            cls._mayBeInside = False
            return
        Logger.Log("--> OrnamentArena.Leave", LogLevel.DEBUG)
        start = TickCount()
        while (TickCount() - start) < cls.LOAD_TIMEOUT_MS:
            if cls._IsConfirmShown():
                Click(cls.NoSaveFile.CONFIRM)
                Sleep(cls.SETTLE_MS)
            elif cls.IsShown():
                SendKey("esc")
                cls._WaitUntil(cls._IsConfirmShown, cls.LEAVE_BOX_MS)
            elif cls._IsInWorld():
                # the arena's exit door may come back a moment after its character icon
                Sleep(cls.SETTLE_MS)
                if cls._IsInWorld():
                    cls._mayBeInside = False
                    return
            Sleep(cls.POLL_MS)
        raise ScreenNavError("Couldn't leave the arena of Ornament Extraction")

    @classmethod
    def _IsInWorld(cls) -> bool:
        return cls._IsLit(Game.UI.CHARA_ICON) and (not cls.IsShown())

    @classmethod
    def _IsConfirmShown(cls) -> bool:
        return cls._IsLit(cls.NoSaveFile.CONFIRM) and cls._IsLit(cls.NoSaveFile.ICON)

    @classmethod
    def IsShown(cls) -> bool:
        return cls._IsLit(cls.EXIT_DOOR) and cls._IsLit(cls.EXIT_ARROW) and cls._IsLit(Game.UI.CHARA_ICON)

    # Returns whether one of them started the fight already
    @classmethod
    def _UseTechniques(cls) -> bool:
        for slot in range(1, cls.TEAM_SIZE + 1):
            SendKey(str(slot))
            Sleep(cls.SWITCH_MS)
            SendKey(Key.Technique)
            Sleep(cls.TECHNIQUE_MS)
            if cls._IsFightStarting():
                Logger.Log(f"The technique of character {slot} started the fight", LogLevel.INFO)
                return True
        return False

    @classmethod
    def _Attack(cls) -> None:
        for _ in range(cls.MAX_ATTACKS):
            # without a move of the mouse, which would turn the camera
            SendInput("{LButton}")
            Sleep(cls.SETTLE_MS)
            if cls._IsFightStarting():
                return
            cls._Walk(cls.STEP_MS)

    @classmethod
    def _IsFightStarting(cls) -> bool:
        return LibBattle.IsBarShown() or (not cls._WaitUntil(cls.IsShown, cls.GONE_MS))

    @staticmethod
    def _Walk(walkMs) -> None:
        SendInput("{" + Key.MoveForward + " down}")
        try:
            Sleep(walkMs)
        finally:
            SendInput("{" + Key.MoveForward + " up}")

    @classmethod
    def _WaitUntil(cls, condition, timeoutMs) -> bool:
        start = TickCount()
        while (TickCount() - start) < timeoutMs:
            if condition():
                return True
            Sleep(cls.POLL_MS)
        return False

    @staticmethod
    def _IsLit(pixelDef) -> bool:
        return bool(pixelDef.Wait(25, BattleScreen.BUTTON_VARIATION, False))
