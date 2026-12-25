import re

from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.login.AccountCheckCore import AccountCheckCore
from hsr_automaton.login.LoginManager import LoginManager
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.suites.LauncherSuites import LauncherSuites
from hsr_automaton.types.LaunchOption import LaunchOption
from hsr_automaton.ui_navigation.Game import Game


class AccountCheck(AccountCheckCore):
    LAUNCHER = LauncherSuites
    LOGIN = LoginManager
    MODES = (LaunchOption.LAUNCH_LOGIN, LaunchOption.DAILIES, LaunchOption.DAILIES_ENERGY, LaunchOption.EVERYTHING)
    # Only an Asian UID has ten digits, and it starts with 1: a star behind the text can read as a tenth one.
    UID = re.compile(r"(?:^|\D)([2-9]\d{8}|1\d{8,9})\W*$")
    # The text is translucent white, so its grey moves with the scenery. None of these read a wrong UID in 109 captures;
    # other scales and thresholds did.
    TRANSFORMS = (
        {"scale": 3, "lang": "en-us"},
        {"scale": 2, "lang": "en-us"},
        {"scale": 3, "monochrome": 130, "lang": "en-us"},
        {"scale": 4, "grayscale": 1, "lang": "en-us"},
        {"scale": 3, "monochrome": 180, "lang": "en-us"},
    )

    # "UID:123456789" in the bottom left corner, with room for a tenth digit
    UID_AREA = PixelDef("", Position.L, AspectRatio.U, "AccountCheck.UID_AREA", {
        Resolution.FHD: [34, 1041, 170, 1065, Offset.NONE],
        Resolution.WUXGA: [34, 1161, 170, 1185, Offset.NONE],
        Resolution.QHD: [45, 1388, 227, 1420, Offset.NONE],
        Resolution.WQXGA: [45, 1548, 227, 1580, Offset.NONE]
    })

    # The phone menu blurs the scenery behind the UID.
    @classmethod
    def OpenQuietScreen(cls) -> bool:
        Game.OpenPhone()
        return True
