from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.window.GameFocus import KeepGameInFront
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.macros.DryRun import DryRun
from hsr_automaton.battle.BattleScreen import BattleScreen
from hsr_automaton.battle.LibBattle import BattleSettings
from hsr_automaton.battle.PauseMenu import PauseMenu
from hsr_automaton.battle.PostBattle import PostBattle
from hsr_automaton.battle.SupportSetup import SupportSetup
from hsr_automaton.battle.TeamSetup import TeamSetup
from hsr_automaton.battle.TeamSlots import TeamSlots
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.reporting.ScreenPicture import KeepPicture
from yorha import Sleep, TickCount

# =======================================
# A fight, from the stage screen to its result. The game's own auto plays it.
# =======================================


class Battle:
    DEFEAT_PICTURE = "combat_lost.png"
    TEAM_TIMEOUT_MS = 15000
    POLL_MS = 200
    # Animations hid the bar for up to 13.5 s
    LOST_MS = 120000
    # A team that neither wins nor dies would fight forever
    FIGHT_MAX_MS = 30 * 60000
    # a round that waited for the user counts as this much at most
    ROUND_MAX_MS = 1000

    CHALLENGE_BTN = PixelDef("", Position.R, AspectRatio.U, "Battle.CHALLENGE_BTN", {
        Resolution.FHD: [2418, 983, Offset.NONE],
        Resolution.QHD: [3250, 1310, Offset.NONE],
    })
    # On the team setup, which Challenge opens
    START_CHALLENGE_BTN = PixelDef("0xF2F3F4", Position.R, AspectRatio.U, "Battle.START_CHALLENGE_BTN", {
        Resolution.FHD: [2448, 983, Offset.NONE],
        Resolution.QHD: [3290, 1310, Offset.NONE],
    })
    START_CHALLENGE_AREA = PixelDef("", Position.R, AspectRatio.U, "Battle.START_CHALLENGE_AREA", {
        Resolution.FHD: [2205, 962, 2435, 1004, Offset.NONE],
        Resolution.QHD: [2966, 1283, 3273, 1338, Offset.NONE],
    })
    START_CHALLENGE_TEXT = OcrMarker(START_CHALLENGE_AREA, "ocr.start_challenge")

    # From the stage screen with its attempts set
    @classmethod
    def Start(cls) -> None:
        Logger.Log("--> Battle.Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("battle.step_starting"))
        Click(cls.CHALLENGE_BTN)
        # Start Challenge shows up under the mouse
        BattleScreen.MouseAway()
        if not cls._WaitForTeamSetup():
            BattleScreen.StopOnUnknownScreen()
        # the screen fades in
        Sleep(500)
        TeamSetup.Select()
        emptySlots = TeamSlots.WaitForCount()
        # a support fills one empty slot at most
        if (emptySlots <= 1) and (SupportSetup.Mode() != SupportSetup.NONE):
            SupportSetup.Pick(cls.IsTeamSetup, emptySlots == 0)
            # also for a full team: the pick may have emptied a slot
            emptySlots = TeamSlots.WaitForCount()
        if emptySlots > 0:
            TeamSlots.StopIncomplete(emptySlots)
        DryRun.End("start a fight that costs Trailblaze Power", cls.START_CHALLENGE_BTN)
        BattleScreen.Press(cls.START_CHALLENGE_BTN)

    # An empty team has no Start Challenge, a wider Quick Lineup stands in its place
    @classmethod
    def IsTeamSetup(cls) -> bool:
        return cls.START_CHALLENGE_TEXT.IsOnScreen() or (TeamSlots.CountEmpty() > 0)

    @classmethod
    def _WaitForTeamSetup(cls) -> bool:
        start = TickCount()
        while (TickCount() - start) < cls.TEAM_TIMEOUT_MS:
            if (cls.START_CHALLENGE_BTN.Wait(cls.POLL_MS, BattleScreen.BUTTON_VARIATION)
                    and cls.IsTeamSetup()):
                return True
            Sleep(cls.POLL_MS)
        return False

    # Keeps auto and x2 speed on until the result shows. Only the result ends a fight: animations hide everything else.
    # Returns whether the fight was won.
    @classmethod
    def WaitForResult(cls) -> bool:
        Logger.Log("--> Battle.WaitForResult", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("battle.step_fighting"))
        settings = BattleSettings()
        lostMs = 0
        fightMs = 0
        roundAt = TickCount()
        while True:
            # a window over the game would hide it from the checks
            KeepGameInFront()
            now = TickCount()
            roundMs = min(now - roundAt, cls.ROUND_MAX_MS)
            lostMs += roundMs
            fightMs += roundMs
            roundAt = now
            if settings.KeepOn():
                lostMs = 0
            elif PostBattle.IsDefeatScreen():
                path = KeepPicture(cls.DEFEAT_PICTURE)
                Logger.Log(f"<-- Battle.WaitForResult: lost, see {path}", LogLevel.WARN)
                return False
            elif PostBattle.IsResultScreen():
                Logger.Log("<-- Battle.WaitForResult: won", LogLevel.INFO)
                return True
            elif lostMs >= cls.LOST_MS:
                BattleScreen.StopOnUnknownScreen()
            if fightMs >= cls.FIGHT_MAX_MS:
                # the steps after the combat cannot start from inside a fight
                BattleScreen.StopWithPicture("battle.fight_too_long", PauseMenu.Retreat)
            Sleep(cls.POLL_MS)
