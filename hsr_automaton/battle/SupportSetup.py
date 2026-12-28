from collections.abc import Callable

from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.AccountSettings import AccountSettings
from hsr_automaton.battle.BattleScreen import BattleScreen
from hsr_automaton.battle.SupportList import SupportList
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.reporting.Report import GlobalReport
from yorha import Sleep, TickCount

# =======================================
# Puts a friend's character into the team, on the team setup before Start Challenge
# =======================================


class SupportSetup:
    MODE_KEY = "SupportCharacter"
    NUMBER_KEY = "SupportNumber"
    NONE = 0
    REPLACE_OWN = 1
    NUMBER = 2
    MAX_NUMBER = 9

    OPEN_TIMEOUT_MS = 5000
    PICK_TIMEOUT_MS = 2000
    LEAVE_TIMEOUT_MS = 5000
    ATTEMPTS = 3
    POLL_MS = 100
    SETTLE_MS = 500

    # Green while the team has no support. With one, "Dismiss Support" stands in its place and is grey.
    SUPPORT_BTN = PixelDef("0x5CAC6D", Position.R, AspectRatio.U, "SupportSetup.SUPPORT_BTN", {
        Resolution.FHD: [1652, 968, Offset.NONE],
        Resolution.QHD: [2230, 1290, Offset.NONE],
    })
    DISMISS_AREA = PixelDef("", Position.R, AspectRatio.U, "SupportSetup.DISMISS_AREA", {
        Resolution.FHD: [1555, 964, 1750, 1005, Offset.NONE],
        Resolution.QHD: [2100, 1285, 2360, 1340, Offset.NONE],
    })
    DISMISS_TEXT = OcrMarker(DISMISS_AREA, "ocr.dismiss_support")
    TAB_AREA = PixelDef("", Position.L, AspectRatio.U, "SupportSetup.TAB_AREA", {
        Resolution.FHD: [322, 71, 532, 105, Offset.NONE],
        Resolution.QHD: [430, 95, 710, 140, Offset.NONE],
    })
    TAB_TEXT = OcrMarker(TAB_AREA, "ocr.support_character")
    # Only there once a support is picked, whatever its slot
    DETAILS_BTN = PixelDef("0xF2F3F4", Position.R, AspectRatio.U, "SupportSetup.DETAILS_BTN", {
        Resolution.FHD: [1832, 975, Offset.NONE],
        Resolution.QHD: [2470, 1300, Offset.NONE],
    })
    DETAILS_AREA = PixelDef("", Position.R, AspectRatio.U, "SupportSetup.DETAILS_AREA", {
        Resolution.FHD: [1870, 964, 2095, 1016, Offset.NONE],
        Resolution.QHD: [2520, 1285, 2820, 1355, Offset.NONE],
    })
    DETAILS_TEXT = OcrMarker(DETAILS_AREA, "ocr.support_details")
    LAST_SLOT = PixelDef("", Position.R, AspectRatio.U, "SupportSetup.LAST_SLOT", {
        Resolution.FHD: [2264, 564, Offset.NONE],
        Resolution.QHD: [3045, 752, Offset.NONE],
    })
    # Start Challenge stands on the same spot after it
    CONFIRM_BTN = PixelDef("", Position.R, AspectRatio.U, "SupportSetup.CONFIRM_BTN", {
        Resolution.FHD: [2324, 990, Offset.NONE],
        Resolution.QHD: [3125, 1320, Offset.NONE],
    })

    @classmethod
    def Mode(cls) -> int:
        return IniValidator.ValidateNumberOption(AccountSettings.Read(cls.MODE_KEY, cls.NONE), cls.NUMBER)

    # An invalid number is the first row
    @classmethod
    def Number(cls) -> int:
        return IniValidator.ValidateNumberOption(AccountSettings.Read(cls.NUMBER_KEY, 1), cls.MAX_NUMBER, 1) or 1

    @classmethod
    def Describe(cls) -> str:
        """The setting as the confirm window shows it, "" without a support."""
        mode = cls.Mode()
        if mode == cls.REPLACE_OWN:
            return Locale.Get("battle.support_replace")
        if mode == cls.NUMBER:
            return Locale.Get("battle.support_number").replace("{number}", str(cls.Number()))
        return ""

    # Without a matching character the own team fights, and the report says so
    @classmethod
    def Pick(cls, isTeamSetup: Callable[[], bool], isTeamFull: bool) -> None:
        if cls.Mode() == cls.NONE:
            return
        StatusOverlay.Step(Locale.Get("battle.step_support"))
        if (not cls._IsGreen()) and cls.DISMISS_TEXT.IsOnScreen():
            Logger.Log("The team already has a support character", LogLevel.INFO)
            return
        if not cls._Open(isTeamSetup):
            cls._FightWithout("the support list did not open")
            return
        if not cls._PickCharacter(isTeamFull):
            cls._Leave(isTeamSetup)
            cls._FightWithout("no support character was picked")
            return
        cls._Confirm(isTeamSetup)
        if cls._IsGreen():
            cls._FightWithout("the support character is not in the team")
            return
        Logger.Log("The support character is in the team", LogLevel.INFO)

    @classmethod
    def _FightWithout(cls, reason: str) -> None:
        Logger.Log(f"Fighting without a support character: {reason}", LogLevel.ERROR)
        GlobalReport.MissSupport()

    @classmethod
    def _IsGreen(cls) -> bool:
        return bool(cls.SUPPORT_BTN.Wait(cls.SETTLE_MS, BattleScreen.BUTTON_VARIATION))

    # Clicks only the green button: Dismiss Support would throw a support out again
    @classmethod
    def _Open(cls, isTeamSetup) -> bool:
        for _ in range(cls.ATTEMPTS):
            if cls._IsGreen():
                Click(cls.SUPPORT_BTN)
            if cls._WaitUntil(cls.TAB_TEXT.IsOnScreen, cls.OPEN_TIMEOUT_MS):
                return True
        if not isTeamSetup():
            BattleScreen.StopOnUnknownScreen()
        return False

    # A character of the team is replaced in its own slot, any other one needs an empty slot
    @classmethod
    def _PickCharacter(cls, isTeamFull: bool) -> bool:
        supports = SupportList()
        if not supports.WaitForRows():
            Logger.Log("The support list shows no characters", LogLevel.DEBUG)
            return False
        row = supports.FindSwap() if (cls.Mode() == cls.REPLACE_OWN) else supports.FindNumber(cls.Number())
        if row is None:
            Logger.Log("The support list has no such character", LogLevel.DEBUG)
            return False
        isSwap = supports.IsSwap(row)
        spot = supports.ClickSpot(row)
        Logger.Log(f"Picking the support at {spot}, in the team: {isSwap}", LogLevel.DEBUG)
        if isTeamFull and (not isSwap):
            Click(cls.LAST_SLOT)
            Sleep(cls.SETTLE_MS)
        Click(spot)
        return cls._IsPicked()

    @classmethod
    def _IsPicked(cls) -> bool:
        return cls._WaitUntil(cls._IsDetailsShown, cls.PICK_TIMEOUT_MS)

    @classmethod
    def _IsDetailsShown(cls) -> bool:
        return bool(cls.DETAILS_BTN.Wait(25, BattleScreen.BUTTON_VARIATION)) and cls.DETAILS_TEXT.IsOnScreen()

    # Never clicks without the support list on screen, else it would press Start Challenge
    @classmethod
    def _Confirm(cls, isTeamSetup) -> None:
        for _ in range(cls.ATTEMPTS):
            if cls.TAB_TEXT.IsOnScreen():
                Click(cls.CONFIRM_BTN)
                BattleScreen.MouseAway()
            if cls._WaitUntil(isTeamSetup, cls.LEAVE_TIMEOUT_MS):
                Sleep(cls.SETTLE_MS)
                return
        BattleScreen.StopOnUnknownScreen()

    # Esc drops every change. On the team setup it would leave that one too.
    @classmethod
    def _Leave(cls, isTeamSetup) -> None:
        for _ in range(cls.ATTEMPTS):
            if cls.TAB_TEXT.IsOnScreen():
                SendKey("esc")
            if cls._WaitUntil(isTeamSetup, cls.LEAVE_TIMEOUT_MS):
                Sleep(cls.SETTLE_MS)
                return
        BattleScreen.StopOnUnknownScreen()

    @classmethod
    def _WaitUntil(cls, condition: Callable[[], bool], timeoutMs: int) -> bool:
        start = TickCount()
        while (TickCount() - start) < timeoutMs:
            if condition():
                return True
            Sleep(cls.POLL_MS)
        return False
