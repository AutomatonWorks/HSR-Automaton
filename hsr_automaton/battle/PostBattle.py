from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import ClickWhile
from automaton_commons.screen.capture.LibOCR import LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from hsr_automaton.battle.BattleScreen import BattleScreen
from hsr_automaton.screen.Offset import Offset
from yorha import Sleep, TickCount

# =======================================
# The screens after a fight: "Challenge Completed" and "DEFEAT"
# =======================================


class PostBattle:
    CHECK_MS = 25
    DEFEAT_VARIATION = 12
    # An attack in a fight can match the marks for a moment
    DEFEAT_HOLD_MS = 1000
    DEFEAT_POLL_MS = 50

    EXIT_BTN = PixelDef("0xE4E4E4", Position.C, AspectRatio.U, "PostBattle.EXIT_BTN", {
        Resolution.FHD: [890, 974, Offset.NONE],
        Resolution.QHD: [1200, 1298, Offset.NONE],
    })
    # Starts another run with as many attempts as the last one
    ONE_MORE_TIME_BTN = PixelDef("0xE4E4E4", Position.C, AspectRatio.U, "PostBattle.ONE_MORE_TIME_BTN", {
        Resolution.FHD: [1685, 974, Offset.NONE],
        Resolution.QHD: [2260, 1298, Offset.NONE],
    })
    # The more rows of rewards, the higher the title. The clear time below it is inside too.
    TITLE_AREA = PixelDef("", Position.C, AspectRatio.U, "PostBattle.TITLE_AREA", {
        Resolution.FHD: [928, 105, 1632, 330, Offset.NONE],
        Resolution.QHD: [1250, 140, 2190, 440, Offset.NONE],
    })

    # The same for every stage type. It has no button to try again.
    class Defeat:
        # The red moon under the title and the dots beside it
        DOT_LEFT = PixelDef("0xDA4738", Position.C, AspectRatio.U, "Defeat.DOT_LEFT", {
            Resolution.FHD: [1244, 378, Offset.NONE],
            Resolution.QHD: [1672, 504, Offset.NONE],
        })
        DOT_RIGHT = PixelDef("0xDA4738", Position.C, AspectRatio.U, "Defeat.DOT_RIGHT", {
            Resolution.FHD: [1316, 378, Offset.NONE],
            Resolution.QHD: [1768, 504, Offset.NONE],
        })
        MOON = PixelDef("0xDA4738", Position.C, AspectRatio.U, "Defeat.MOON", {
            Resolution.FHD: [1280, 385, Offset.NONE],
            Resolution.QHD: [1720, 514, Offset.NONE],
        })
        # The dark part of the moon: a red flash fills it too
        MOON_DARK = PixelDef("0xDA4738", Position.C, AspectRatio.U, "Defeat.MOON_DARK", {
            Resolution.FHD: [1275, 372, Offset.NONE],
            Resolution.QHD: [1714, 496, Offset.NONE],
        })
        # Between "Go to Character Guide" and "Click anywhere in the blank area to continue"
        BLANK = PixelDef("", Position.C, AspectRatio.U, "Defeat.BLANK", {
            Resolution.FHD: [1280, 900, Offset.NONE],
            Resolution.QHD: [1720, 1200, Offset.NONE],
        })

    # The screen stays until it is clicked
    @classmethod
    def IsDefeatScreen(cls) -> bool:
        start = TickCount()
        while cls._IsDefeatShown():
            if (TickCount() - start) >= cls.DEFEAT_HOLD_MS:
                return True
            Sleep(cls.DEFEAT_POLL_MS)
        return False

    @classmethod
    def _IsDefeatShown(cls) -> bool:
        isRed = all(mark.Wait(cls.CHECK_MS, cls.DEFEAT_VARIATION, False)
                    for mark in (cls.Defeat.DOT_LEFT, cls.Defeat.DOT_RIGHT, cls.Defeat.MOON))
        return isRed and (not cls.Defeat.MOON_DARK.Wait(cls.CHECK_MS, cls.DEFEAT_VARIATION, False))

    # Leads back to the stage screen. Esc does nothing here.
    @classmethod
    def LeaveDefeat(cls) -> None:
        ClickWhile(cls.Defeat.BLANK, cls.Defeat.DOT_LEFT, 100, cls.DEFEAT_VARIATION, BattleScreen.LEAVE_TIMEOUT_MS,
                   retryMs=BattleScreen.RETRY_MS)

    # One button is enough, the mouse may be on the other. The title is read too: a white flash in a fight matches them.
    @classmethod
    def IsResultScreen(cls) -> bool:
        isButtonShown = (cls.EXIT_BTN.Wait(cls.CHECK_MS, BattleScreen.BUTTON_VARIATION, False)
                         or cls.ONE_MORE_TIME_BTN.Wait(cls.CHECK_MS, BattleScreen.BUTTON_VARIATION, False))
        return bool(isButtonShown and cls._IsTitleShown())

    @classmethod
    def _IsTitleShown(cls) -> bool:
        try:
            result = LibOCR.FromArea(cls.TITLE_AREA, background=True)
        except OSError:
            return False
        title = Locale.Get("ocr.challenge_completed")
        return bool(result) and any(LibOCR.NameMatches(line.text, title) for line in result.lines)

    # Leads back to the stage screen
    @classmethod
    def Exit(cls) -> None:
        cls._Leave(cls.EXIT_BTN)

    @classmethod
    def OneMoreTime(cls) -> None:
        cls._Leave(cls.ONE_MORE_TIME_BTN)

    @classmethod
    def _Leave(cls, button) -> None:
        # the buttons fade in
        Sleep(500)
        BattleScreen.Press(button)
