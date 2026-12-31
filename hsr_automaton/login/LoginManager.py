from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickUntil, ClickWhile
from automaton_commons.screen.capture.LibOCR import LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import LOAD_TIMEOUT_MS, UI_TIMEOUT_MS, IsInScreen, WaitGone
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.LoginCore import LoginCore
from hsr_automaton.login.LoginProgress import LoginProgress, LoginStopped
from hsr_automaton.screen.Offset import Offset
from yorha import Checkpoint, Sleep, TickCount
from yorha.vision.PixelGroup import AllOf, AnyOf


# The login screens fade by a few shades (behind an error message, while the title appears).
class Near(AllOf):
    TOLERANCE = 6

    def Wait(self, timeout=50, variation=0, log=True) -> bool:
        return super().Wait(timeout, max(variation, self.TOLERANCE), log)


# =======================================
# LoginManager
# -
# The flow lives in commons LoginCore; this class answers its hooks.
# =======================================


class LoginManager(LoginCore):
    # how long the error message of a refused login is looked for after pressing Start game
    NOTICE_MS = 1500
    EMAIL_SETTLE_MS = 300
    FOCUS_VARIATION = 40
    LOGOUT_MS = 40000
    LOGOUT_STEP_MS = 10000
    # the title screen takes at least 12 s to load after leaving the world
    LEAVE_QUIET_MS = 10000

    # Title screens, told apart by the height of the Exit icon: "Start Game" has one icon less than "Click to Start".
    # Two points of it, the stem and the bottom of the ring: other menus have white text there.
    START_EXIT = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "Login.START_EXIT", {
        Resolution.FHD: [2468, 353, Offset.NONE],
        Resolution.WUXGA: [2468, 353, Offset.NONE],
        Resolution.QHD: [3318, 471, Offset.NONE],
        Resolution.WQXGA: [3318, 471, Offset.NONE]
    })
    START_EXIT_RING = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "Login.START_EXIT_RING", {
        Resolution.FHD: [2468, 375, Offset.NONE],
        Resolution.WUXGA: [2468, 375, Offset.NONE],
        Resolution.QHD: [3318, 500, Offset.NONE],
        Resolution.WQXGA: [3318, 500, Offset.NONE]
    })
    CLICK_EXIT = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "Login.CLICK_EXIT", {
        Resolution.FHD: [2468, 449, Offset.NONE],
        Resolution.WUXGA: [2468, 449, Offset.NONE],
        Resolution.QHD: [3318, 599, Offset.NONE],
        Resolution.WQXGA: [3318, 599, Offset.NONE]
    })
    CLICK_EXIT_RING = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "Login.CLICK_EXIT_RING", {
        Resolution.FHD: [2468, 471, Offset.NONE],
        Resolution.WUXGA: [2468, 471, Offset.NONE],
        Resolution.QHD: [3318, 628, Offset.NONE],
        Resolution.WQXGA: [3318, 628, Offset.NONE]
    })
    # logged out: one icon less again, Log In in place of Log Out
    LOGGED_OUT_EXIT = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "Login.LOGGED_OUT_EXIT", {
        Resolution.FHD: [2468, 257, Offset.NONE],
        Resolution.WUXGA: [2468, 257, Offset.NONE],
        Resolution.QHD: [3318, 343, Offset.NONE],
        Resolution.WQXGA: [3318, 343, Offset.NONE]
    })
    LOGGED_OUT_EXIT_RING = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "Login.LOGGED_OUT_EXIT_RING", {
        Resolution.FHD: [2468, 279, Offset.NONE],
        Resolution.WUXGA: [2468, 279, Offset.NONE],
        Resolution.QHD: [3318, 372, Offset.NONE],
        Resolution.WQXGA: [3318, 372, Offset.NONE]
    })
    START_LOG_OUT = PixelDef("", Position.R, AspectRatio.U, "Login.START_LOG_OUT", {
        Resolution.FHD: [2468, 264, Offset.NONE],
        Resolution.WUXGA: [2468, 264, Offset.NONE],
        Resolution.QHD: [3318, 352, Offset.NONE],
        Resolution.WQXGA: [3318, 352, Offset.NONE]
    })
    CLICK_LOG_OUT = PixelDef("", Position.R, AspectRatio.U, "Login.CLICK_LOG_OUT", {
        Resolution.FHD: [2468, 360, Offset.NONE],
        Resolution.WUXGA: [2468, 360, Offset.NONE],
        Resolution.QHD: [3318, 480, Offset.NONE],
        Resolution.WQXGA: [3318, 480, Offset.NONE]
    })
    LOG_IN = PixelDef("", Position.R, AspectRatio.U, "Login.LOG_IN", {
        Resolution.FHD: [2468, 167, Offset.NONE],
        Resolution.WUXGA: [2468, 167, Offset.NONE],
        Resolution.QHD: [3318, 223, Offset.NONE],
        Resolution.WQXGA: [3318, 223, Offset.NONE]
    })
    VCR = PixelDef("", Position.C, AspectRatio.U, "Login.VCR", {
        Resolution.FHD: [1280, 800, Offset.NONE],
        Resolution.QHD: [1720, 1100, Offset.NONE]
    })

    # Login form
    SOCIAL_ICON = PixelDef("0x1878F2", Position.C, AspectRatio.U, "Login.SOCIAL_ICON", {
        Resolution.FHD: [1220, 754, Offset.NONE],
        Resolution.WUXGA: [1213, 838, Offset.NONE],
        Resolution.QHD: [1640, 1005, Offset.NONE],
        Resolution.WQXGA: [1631, 1117, Offset.NONE]
    })
    APPLE_ICON = PixelDef("0x000000", Position.C, AspectRatio.U, "Login.APPLE_ICON", {
        Resolution.FHD: [1381, 757, Offset.NONE],
        Resolution.WUXGA: [1392, 841, Offset.NONE],
        Resolution.QHD: [1855, 1009, Offset.NONE],
        Resolution.WQXGA: [1870, 1121, Offset.NONE]
    })
    # empty spot of the form's header: a click there takes the focus off the fields
    EMAIL_HEADER = PixelDef("", Position.C, AspectRatio.U, "Login.EMAIL_HEADER", {
        Resolution.FHD: [1040, 352, Offset.NONE],
        Resolution.WUXGA: [1013, 392, Offset.NONE],
        Resolution.QHD: [1400, 470, Offset.NONE],
        Resolution.WQXGA: [1364, 522, Offset.NONE]
    })
    EMAIL_FIELD = PixelDef("", Position.C, AspectRatio.U, "Login.EMAIL_FIELD", {
        Resolution.FHD: [1280, 440, Offset.NONE],
        Resolution.WUXGA: [1280, 489, Offset.NONE],
        Resolution.QHD: [1720, 587, Offset.NONE],
        Resolution.WQXGA: [1720, 652, Offset.NONE]
    })
    # the golden border of the field that has the focus
    EMAIL_FOCUSED = PixelDef("0xF8C06E", Position.C, AspectRatio.U, "Login.EMAIL_FOCUSED", {
        Resolution.FHD: [1280, 406, 1283, 411, Offset.NONE],
        Resolution.WUXGA: [1280, 451, 1283, 457, Offset.NONE],
        Resolution.QHD: [1720, 541, 1724, 548, Offset.NONE],
        Resolution.WQXGA: [1720, 601, 1724, 609, Offset.NONE]
    })
    PASSWORD_FIELD = PixelDef("", Position.C, AspectRatio.U, "Login.PASSWORD_FIELD", {
        Resolution.FHD: [1280, 524, Offset.NONE],
        Resolution.WUXGA: [1280, 582, Offset.NONE],
        Resolution.QHD: [1720, 698, Offset.NONE],
        Resolution.WQXGA: [1720, 776, Offset.NONE]
    })
    PASSWORD_FOCUSED = PixelDef("0xF8C06E", Position.C, AspectRatio.U, "Login.PASSWORD_FOCUSED", {
        Resolution.FHD: [1280, 490, 1283, 495, Offset.NONE],
        Resolution.WUXGA: [1280, 544, 1283, 550, Offset.NONE],
        Resolution.QHD: [1720, 653, 1724, 660, Offset.NONE],
        Resolution.WQXGA: [1720, 726, 1724, 733, Offset.NONE]
    })
    START_GAME = PixelDef("", Position.C, AspectRatio.U, "Login.START_GAME", {
        Resolution.FHD: [1280, 671, Offset.NONE],
        Resolution.WUXGA: [1280, 746, Offset.NONE],
        Resolution.QHD: [1720, 895, Offset.NONE],
        Resolution.WQXGA: [1720, 994, Offset.NONE]
    })
    # the grey message over the password field that says why a login was refused
    LOGIN_NOTICE = PixelDef("", Position.C, AspectRatio.U, "Login.LOGIN_NOTICE", {
        Resolution.FHD: [1025, 514, 1535, 566, Offset.NONE],
        Resolution.WUXGA: [997, 572, 1563, 628, Offset.NONE],
        Resolution.QHD: [1380, 686, 2060, 754, Offset.NONE],
        Resolution.WQXGA: [1342, 762, 2098, 838, Offset.NONE]
    })

    # Saved account box: its white field spans the gap between the form's two fields. Not its button, which can
    # change under the cursor.
    SAVED_FIELD_TOP = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Login.SAVED_FIELD_TOP", {
        Resolution.FHD: [1415, 484, Offset.NONE],
        Resolution.WUXGA: [1430, 538, Offset.NONE],
        Resolution.QHD: [1900, 645, Offset.NONE],
        Resolution.WQXGA: [1920, 717, Offset.NONE]
    })
    SAVED_FIELD_BOTTOM = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Login.SAVED_FIELD_BOTTOM", {
        Resolution.FHD: [1415, 501, Offset.NONE],
        Resolution.WUXGA: [1430, 557, Offset.NONE],
        Resolution.QHD: [1900, 668, Offset.NONE],
        Resolution.WQXGA: [1920, 742, Offset.NONE]
    })
    SAVED_LOGO = PixelDef("0x000000", Position.C, AspectRatio.U, "Login.SAVED_LOGO", {
        Resolution.FHD: [1146, 398, Offset.NONE],
        Resolution.WUXGA: [1132, 442, Offset.NONE],
        Resolution.QHD: [1542, 530, Offset.NONE],
        Resolution.WQXGA: [1522, 589, Offset.NONE]
    })
    START_SAVED_GAME = PixelDef("", Position.C, AspectRatio.U, "Login.START_SAVED_GAME", {
        Resolution.FHD: [1280, 631, Offset.NONE],
        Resolution.WUXGA: [1280, 701, Offset.NONE],
        Resolution.QHD: [1720, 841, Offset.NONE],
        Resolution.WQXGA: [1720, 934, Offset.NONE]
    })

    ANOTHER_ACCOUNT = PixelDef("", Position.C, AspectRatio.U, "Login.ANOTHER_ACCOUNT", {
        Resolution.FHD: [1280, 708, Offset.NONE],
        Resolution.WUXGA: [1280, 787, Offset.NONE],
        Resolution.QHD: [1720, 944, Offset.NONE],
        Resolution.WQXGA: [1720, 1049, Offset.NONE]
    })

    # Dialogs of a logout, recognised by the white Cancel button and the panel next to it: OK can change under the
    # cursor. "Do you want to exit?" looks the same but closes the game: its Cancel button ends above this spot.
    SWITCH_CANCEL = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Login.SWITCH_CANCEL", {
        Resolution.FHD: [1055, 619, Offset.NONE],
        Resolution.WUXGA: [1030, 688, Offset.NONE],
        Resolution.QHD: [1420, 825, Offset.NONE],
        Resolution.WQXGA: [1386, 917, Offset.NONE]
    })
    SWITCH_PANEL = PixelDef("0xF0F0F1", Position.C, AspectRatio.U, "Login.SWITCH_PANEL", {
        Resolution.FHD: [1280, 592, Offset.NONE],
        Resolution.WUXGA: [1280, 658, Offset.NONE],
        Resolution.QHD: [1720, 790, Offset.NONE],
        Resolution.WQXGA: [1720, 878, Offset.NONE]
    })
    # above the saved account box's Start game, which can open right under the cursor
    SWITCH_OK = PixelDef("", Position.C, AspectRatio.U, "Login.SWITCH_OK", {
        Resolution.FHD: [1475, 578, Offset.NONE],
        Resolution.WUXGA: [1496, 642, Offset.NONE],
        Resolution.QHD: [1980, 770, Offset.NONE],
        Resolution.WQXGA: [2008, 856, Offset.NONE]
    })
    CLEAR_CANCEL = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Login.CLEAR_CANCEL", {
        Resolution.FHD: [1055, 712, Offset.NONE],
        Resolution.WUXGA: [1030, 792, Offset.NONE],
        Resolution.QHD: [1420, 950, Offset.NONE],
        Resolution.WQXGA: [1386, 1056, Offset.NONE]
    })
    CLEAR_PANEL = PixelDef("0xF0F0F0", Position.C, AspectRatio.U, "Login.CLEAR_PANEL", {
        Resolution.FHD: [1280, 688, Offset.NONE],
        Resolution.WUXGA: [1280, 765, Offset.NONE],
        Resolution.QHD: [1720, 918, Offset.NONE],
        Resolution.WQXGA: [1720, 1020, Offset.NONE]
    })
    # below the login form's Start game
    CLEAR_OK = PixelDef("", Position.C, AspectRatio.U, "Login.CLEAR_OK", {
        Resolution.FHD: [1475, 712, Offset.NONE],
        Resolution.WUXGA: [1496, 792, Offset.NONE],
        Resolution.QHD: [1980, 950, Offset.NONE],
        Resolution.WQXGA: [2008, 1056, Offset.NONE]
    })

    # Phone menu and its "Return to login page?" dialog
    POWER_BUTTON = PixelDef("", Position.R, AspectRatio.U, "Login.POWER_BUTTON", {
        Resolution.FHD: [2508, 982, Offset.NONE],
        Resolution.QHD: [3371, 1310, Offset.NONE]
    })
    RETURN_FOOTER = PixelDef("0x262626", Position.C, AspectRatio.U, "Login.RETURN_FOOTER", {
        Resolution.FHD: [830, 634, Offset.NONE],
        Resolution.QHD: [1120, 845, Offset.NONE]
    })
    RETURN_BUTTON = PixelDef("0xE3E3E2", Position.C, AspectRatio.U, "Login.RETURN_BUTTON", {
        Resolution.FHD: [1377, 672, Offset.NONE],
        Resolution.QHD: [1850, 896, Offset.NONE]
    })
    RETURN_CONFIRM = PixelDef("", Position.C, AspectRatio.U, "Login.RETURN_CONFIRM", {
        Resolution.FHD: [1487, 672, Offset.NONE],
        Resolution.QHD: [1997, 896, Offset.NONE]
    })

    # Popups
    PUZZLE_STRIP = PixelDef("0x5381FD", Position.C, AspectRatio.U, "Login.PUZZLE_STRIP", {
        Resolution.FHD: [1280, 284, Offset.NONE],
        Resolution.QHD: [1720, 379, Offset.NONE]
    })
    # its white card over and under the picture: a blue event popup matches the strip alone
    PUZZLE_HEADER = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Login.PUZZLE_HEADER", {
        Resolution.FHD: [1452, 322, Offset.NONE],
        Resolution.QHD: [1950, 430, Offset.NONE]
    })
    PUZZLE_BOTTOM = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Login.PUZZLE_BOTTOM", {
        Resolution.FHD: [1340, 750, Offset.NONE],
        Resolution.QHD: [1800, 1000, Offset.NONE]
    })
    # the dark footer that the game's own dialogs share, whatever they say
    DIALOG_FOOTER = PixelDef("0x262626", Position.C, AspectRatio.U, "Login.DIALOG_FOOTER", {
        Resolution.FHD: [830, 701, Offset.NONE],
        Resolution.QHD: [1120, 935, Offset.NONE]
    })
    DIALOG_TEXT = PixelDef("", Position.C, AspectRatio.U, "Login.DIALOG_TEXT", {
        Resolution.FHD: [838, 472, 1722, 592, Offset.NONE],
        Resolution.QHD: [1130, 630, 2310, 790, Offset.NONE]
    })
    DIALOG_CONFIRM = PixelDef("", Position.C, AspectRatio.U, "Login.DIALOG_CONFIRM", {
        Resolution.FHD: [1488, 732, Offset.NONE],
        Resolution.QHD: [1998, 976, Offset.NONE]
    })

    # Daily Express Supply: flat spots of its emblem, the locomotive's lamp and two reds
    SUPPLY_LAMP = PixelDef("0xB2DCEB", Position.C, AspectRatio.U, "Login.SUPPLY_LAMP", {
        Resolution.FHD: [1187, 617, Offset.NONE],
        Resolution.QHD: [1596, 823, Offset.NONE]
    })
    SUPPLY_RED_TOP = PixelDef("0xBA311F", Position.C, AspectRatio.U, "Login.SUPPLY_RED_TOP", {
        Resolution.FHD: [1314, 430, Offset.NONE],
        Resolution.QHD: [1766, 574, Offset.NONE]
    })
    SUPPLY_RED_SIDE = PixelDef("0x8F2118", Position.C, AspectRatio.U, "Login.SUPPLY_RED_SIDE", {
        Resolution.FHD: [1398, 564, Offset.NONE],
        Resolution.QHD: [1878, 752, Offset.NONE]
    })
    # its second step, a card with the Stellar Jade: the crystal, the outer stars and the bar behind the amount
    SUPPLY_JADE = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Login.SUPPLY_JADE", {
        Resolution.FHD: [1287, 499, Offset.NONE],
        Resolution.QHD: [1729, 665, Offset.NONE]
    })
    SUPPLY_STAR_LEFT = PixelDef("0xFFCF70", Position.C, AspectRatio.U, "Login.SUPPLY_STAR_LEFT", {
        Resolution.FHD: [1246, 575, Offset.NONE],
        Resolution.QHD: [1675, 766, Offset.NONE]
    })
    SUPPLY_STAR_RIGHT = PixelDef("0xFFCF70", Position.C, AspectRatio.U, "Login.SUPPLY_STAR_RIGHT", {
        Resolution.FHD: [1313, 575, Offset.NONE],
        Resolution.QHD: [1764, 767, Offset.NONE]
    })
    SUPPLY_AMOUNT_BAR = PixelDef("0x404040", Position.C, AspectRatio.U, "Login.SUPPLY_AMOUNT_BAR", {
        Resolution.FHD: [1253, 589, Offset.NONE],
        Resolution.QHD: [1684, 785, Offset.NONE]
    })

    START_SCREEN = Near(START_EXIT, START_EXIT_RING)
    CLICK_SCREEN = Near(CLICK_EXIT, CLICK_EXIT_RING)
    LOGGED_OUT_SCREEN = Near(LOGGED_OUT_EXIT, LOGGED_OUT_EXIT_RING)
    LOGIN_FORM = Near(SOCIAL_ICON, APPLE_ICON)
    SAVED_LOGIN_BOX = Near(SAVED_FIELD_TOP, SAVED_FIELD_BOTTOM, SAVED_LOGO)
    SWITCH_DIALOG = Near(SWITCH_CANCEL, SWITCH_PANEL)
    CLEAR_DIALOG = Near(CLEAR_CANCEL, CLEAR_PANEL)
    RETURN_DIALOG = Near(RETURN_FOOTER, RETURN_BUTTON)
    PUZZLE_POPUP = Near(PUZZLE_STRIP, PUZZLE_HEADER, PUZZLE_BOTTOM)
    DIALOG = Near(DIALOG_FOOTER)
    SUPPLY_EMBLEM = Near(SUPPLY_LAMP, SUPPLY_RED_TOP, SUPPLY_RED_SIDE)
    SUPPLY_REWARD = Near(SUPPLY_JADE, SUPPLY_STAR_LEFT, SUPPLY_STAR_RIGHT, SUPPLY_AMOUNT_BAR)

    TITLE_SCREENS = (START_SCREEN, CLICK_SCREEN, LOGGED_OUT_SCREEN)
    SUPPLY_SCREENS = (SUPPLY_EMBLEM, SUPPLY_REWARD)
    # what to click on each screen between a title screen and the empty login form
    LOGOUT_STEPS = (
        (SAVED_LOGIN_BOX, ANOTHER_ACCOUNT),
        (SWITCH_DIALOG, SWITCH_OK),
        (CLEAR_DIALOG, CLEAR_OK),
        (START_SCREEN, START_LOG_OUT),
        (CLICK_SCREEN, CLICK_LOG_OUT),
        (LOGGED_OUT_SCREEN, LOG_IN),
    )

    progress = LoginProgress()

    @classmethod
    def _LoginScreens(cls) -> AnyOf:
        return AnyOf(cls.LOGIN_FORM, cls.SAVED_LOGIN_BOX, *cls.TITLE_SCREENS)

    @classmethod
    def IsInLoginScreen(cls, delay: int) -> bool:
        return AnyOf(*cls._LoginScreens().members, cls.SWITCH_DIALOG, cls.CLEAR_DIALOG).Wait(delay)

    @classmethod
    def InGameScreen(cls):
        from hsr_automaton.ui_navigation.Game import Game
        return Game.UI.CHARA_ICON

    # In game must be detected twice, 1s apart, to count (a loading transition can look like the open world for a moment)
    @classmethod
    def IsInGame(cls, delay: int) -> bool:
        from hsr_automaton.battle.OrnamentArena import OrnamentArena
        if not IsInScreen(cls.InGameScreen(), delay):
            return False
        Sleep(1000)
        # the arena has the same icon, but no way to log out
        return IsInScreen(cls.InGameScreen(), 500) and (not OrnamentArena.IsShown())

    # The menu slides in and drops clicks until it settles: click until the dialog shows.
    @classmethod
    def LeaveToLoginScreen(cls) -> None:
        from hsr_automaton.ui_navigation.Game import Game
        Game.OpenPhone()
        ClickUntil(cls.POWER_BUTTON, cls.RETURN_DIALOG, 1000, 0, UI_TIMEOUT_MS)
        ClickWhile(cls.RETURN_CONFIRM, cls.RETURN_DIALOG, timeout=UI_TIMEOUT_MS, retryMs=1000)
        cls.LeftWorld()
        Sleep(cls.LEAVE_QUIET_MS)
        cls._LoginScreens().WaitError(LOAD_TIMEOUT_MS)

    # Which dialogs come, and in which order, depends on how the account was logged in: answer whichever shows until
    # the empty form does. A screen that is none of them, such as the one that closes the game, is never clicked.
    @classmethod
    def SwitchSavedAccount(cls) -> None:
        steps = dict(cls.LOGOUT_STEPS)
        screens = AnyOf(cls.LOGIN_FORM, *steps)
        deadline = TickCount() + cls.LOGOUT_MS
        while TickCount() < deadline:
            Checkpoint()
            screens.WaitError(cls.LOGOUT_STEP_MS)
            if screens.matched is cls.LOGIN_FORM:
                return
            ClickWhile(steps[screens.matched], screens.matched, timeout=cls.LOGOUT_STEP_MS, retryMs=1000)
        raise RuntimeError(f"The login form did not open within {cls.LOGOUT_MS} ms")

    @classmethod
    def IsLoginReloaded(cls) -> bool:
        return AnyOf(cls.SAVED_LOGIN_BOX, cls.LOGIN_FORM).Wait(50)

    @classmethod
    def LoginBox(cls):
        return cls.LOGIN_FORM

    @classmethod
    def PuzzlePopup(cls):
        return cls.PUZZLE_POPUP

    # A border that never matches is no reason to give up: the field was clicked all the same.
    @classmethod
    def FocusEmailField(cls) -> None:
        Click(cls.EMAIL_HEADER)
        ClickUntil(cls.EMAIL_FIELD, cls.EMAIL_FOCUSED, 250, cls.FOCUS_VARIATION, 1500, raiseOnTimeout=False)

    @classmethod
    def FocusPasswordField(cls) -> None:
        super().FocusPasswordField()
        if not cls.PASSWORD_FOCUSED.Wait(250, cls.FOCUS_VARIATION):
            ClickUntil(cls.PASSWORD_FIELD, cls.PASSWORD_FOCUSED, 250, cls.FOCUS_VARIATION, 1500, raiseOnTimeout=False)

    @classmethod
    def ClickStartGame(cls) -> None:
        if not cls.LOGIN_FORM.Wait(50):
            return
        Click(cls.START_GAME)
        deadline = TickCount() + cls.NOTICE_MS
        while (TickCount() < deadline) and cls.LOGIN_FORM.Wait(50):
            cls.StopIfLoginLimited()
            cls._StopIfLoginRefused()
            Sleep(100)

    # Pressing Start game again with a wrong password only brings the login limit closer.
    @classmethod
    def _StopIfLoginRefused(cls) -> None:
        if cls._Reads(cls.LOGIN_NOTICE, "screen.wrong_password"):
            raise LoginStopped(Locale.Get("login.stopped.wrong_password"))

    @staticmethod
    def _Reads(area, *textIds: str) -> str:
        result = LibOCR.FromArea(area)
        text = LibOCR.NormalizeName(result.text) if result else ""
        for textId in textIds:
            if LibOCR.NormalizeName(Locale.Get(textId)) in text:
                return textId
        return ""

    @classmethod
    def BeginLogin(cls) -> bool:
        deadline = TickCount() + cls.LOGIN_SCREEN_MS
        ready = AnyOf(cls.PUZZLE_POPUP, *cls._LoginScreens().members, *cls.SUPPLY_SCREENS, cls.DIALOG)
        while (TickCount() < deadline) and ready.Wait(deadline - TickCount()):
            if ready.matched is not cls.DIALOG:
                if ready.matched in cls.TITLE_SCREENS:
                    Click(cls.VCR)
                return True
            cls.AcceptUpdateNotice()
            Sleep(500)
        return False

    @classmethod
    def _ContinueLogin(cls, triedCredentials: bool) -> bool:
        cls.progress = LoginProgress()
        return super()._ContinueLogin(triedCredentials)

    @classmethod
    def AdvanceLogin(cls) -> None:
        screens = AnyOf(*cls._LoginScreens().members, *cls.SUPPLY_SCREENS)
        screens.Wait(50, 0, False)
        cls.progress.Check(screens.matched)
        if screens.matched is cls.SAVED_LOGIN_BOX:
            Click(cls.START_SAVED_GAME)
        elif screens.matched is not cls.LOGIN_FORM:
            if screens.matched in cls.SUPPLY_SCREENS:
                Logger.Log("Claiming the daily Express Supply", LogLevel.DEBUG)
            Click(cls.VCR)

    # The dialogs share their look: only the text tells an update for the launcher from a download to retry.
    @classmethod
    def AcceptUpdateNotice(cls) -> None:
        if not cls.DIALOG.Wait(50):
            return
        found = cls._Reads(cls.DIALOG_TEXT, "screen.version_update", "screen.download_failed")
        if found == "screen.version_update":
            raise LoginStopped(Locale.Get("login.stopped.version_update"))
        if found == "screen.download_failed":
            Logger.Log("Resource download failed, trying again", LogLevel.WARN)
            Click(cls.DIALOG_CONFIRM)

    # The first sighting of the HUD does not count while a popup can still cover it: the login loop clicks it away.
    @classmethod
    def AnswerWorldPopup(cls, waitMs: int) -> bool:
        return (waitMs > 0) and WaitGone(cls.InGameScreen(), waitMs)

    # The world may have been loaded already; anything else that is not a login screen is one we do not know.
    @classmethod
    def LoginScreenMissing(cls) -> bool:
        if IsInScreen(cls.InGameScreen(), 500):
            return True
        cls.ExitIfGameClosed()
        cls.progress.StopOnUnknownScreen()
        return False
