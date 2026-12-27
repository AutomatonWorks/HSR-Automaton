from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.capture.LibOCR import LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from hsr_automaton.battle.BattleScreen import BattleScreen
from hsr_automaton.screen.Offset import Offset
from yorha import Sleep

# =======================================
# "Challenge Completed", the screen after a won fight
# =======================================


class PostBattle:
    CHECK_MS = 25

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
