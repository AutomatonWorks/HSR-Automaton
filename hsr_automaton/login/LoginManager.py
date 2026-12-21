from automaton_commons.LibCommon import Click
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import IsInScreen
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.login.LoginCore import LoginCore
from hsr_automaton.screen.Offset import Offset
from yorha import Sleep

# =======================================
# LoginManager (skeleton)
# -
# The flow lives in commons LoginCore; this class answers its hooks. Fill in the
# per-resolution PixelDef coordinates for the target game's launcher + login screens
# and the hooks that are still placeholders (credentials, puzzle, maintenance,
# logout). Mirrors the ZZZ LoginManager structure.
# =======================================


class LoginManager(LoginCore):
    START_CHECK = PixelDef("0xD5C29F", Position.R, AspectRatio.U, "Login.COGWHEEL", {
        Resolution.FHD: [1219, 916, Offset.NONE],
        Resolution.QHD: [1652, 1221, Offset.NONE]
    })
    VCR = PixelDef("", Position.C, AspectRatio.U, "Login.VCR", {
        Resolution.FHD: [1280, 800, Offset.NONE],
        Resolution.QHD: [1720, 1100, Offset.NONE]
    })

    # The login screen is identified by START_CHECK (the settings cogwheel in the other games).
    @classmethod
    def IsInLoginScreen(cls, delay: int) -> bool:
        return cls.START_CHECK.Wait(delay)

    @classmethod
    def InGameScreen(cls):
        from hsr_automaton.ui_navigation.Game import Game
        return Game.UI.CHARA_ICON

    # In game must be detected twice, 1s apart, to count (a loading transition can look like the open world for a moment)
    @classmethod
    def IsInGame(cls, delay: int) -> bool:
        if not IsInScreen(cls.InGameScreen(), delay):
            return False
        Sleep(1000)
        return IsInScreen(cls.InGameScreen(), 500)

    # From in-game: open the pause/more menu, find and click log out, confirm.
    @classmethod
    def LeaveToLoginScreen(cls) -> None:
        pass

    # From the login screen: open the saved-account switcher and back out to the
    # account picker so a different account can be selected.
    @classmethod
    def SwitchSavedAccount(cls) -> None:
        pass

    @classmethod
    def IsLoginReloaded(cls) -> bool:
        return False

    # The credentials form, once it has coordinates
    @classmethod
    def LoginBox(cls):
        return ""

    @classmethod
    def ClickStartGame(cls) -> None:
        pass

    @classmethod
    def OnLoginScreen(cls) -> None:
        Click(cls.VCR)

    @classmethod
    def AdvanceLogin(cls) -> None:
        Click(cls.VCR)

    # EnterGame checks the world itself, so a login screen that never shows is not an error here.
    @classmethod
    def LoginScreenMissing(cls) -> bool:
        return True
