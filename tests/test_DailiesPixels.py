"""Every pixel the dailies use lies on the screen at each supported size, the guide's centered window included."""

import pytest

from automaton_commons.screen.capture import LibScreen
from automaton_commons.types.PixelDef import PixelDef
from hsr_automaton.dailies.Achievements import Achievements
from hsr_automaton.dailies.Assignments import Assignments
from hsr_automaton.dailies.BattlePass import BattlePass
from hsr_automaton.dailies.Dailies import Dailies
from hsr_automaton.dailies.Mail import Mail
from hsr_automaton.dailies.Notices import Notice
from hsr_automaton.dailies.SupportCharacter import SupportCharacter
from hsr_automaton.ui_navigation.building_target.BuildingTarget import BuildingTarget
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Guide import Guide
from yorha.vision.PixelColor import PixelColor

SIZES = [(3440, 1440), (2560, 1080), (2560, 1440), (1920, 1080), (1920, 1200), (2560, 1600), (3840, 2160)]
HOLDERS = (Achievements, Assignments, BattlePass, Dailies, Mail, Notice, SupportCharacter, Guide, BuildingTarget, Game,
           Game.UI, Game.Phone)
PIXELS = [pixel for holder in HOLDERS for pixel in vars(holder).values() if isinstance(pixel, PixelDef)]


@pytest.fixture
def window(host, monkeypatch):
    def Show(size):
        monkeypatch.setattr(LibScreen, "_GameWinTitle", lambda: "ahk_pid 1")
        monkeypatch.setattr(LibScreen, "WinGetClientPos", lambda title: (0, 0, *size))
    return Show


def _Corners(pixel):
    found = pixel.Require()
    if isinstance(found, PixelColor):
        return [found.GetCoords()]
    return [found.GetTopLeftCoords(), found.GetBottomRightCoords()]


@pytest.mark.parametrize("size", SIZES)
def test_EveryPixelIsOnTheScreen(window, size):
    window(size)
    outside = [(pixel.name, corner) for pixel in PIXELS for corner in _Corners(pixel)
               if not ((0 <= corner[0] < size[0]) and (0 <= corner[1] < size[1]))]
    assert outside == []


@pytest.mark.parametrize("size", SIZES)
def test_CenteredScreensKeepTheirDistanceToTheCenter(window, size):
    # they are centered and grow with the height, 16:10 counting as the 16:9 one of the same width
    scale = {1200: 1080, 1600: 1440}.get(size[1], size[1]) / 1440
    for pixel in (Guide.IPC_ICON, Guide.PAGE, Guide.GUIDE_TAB, Guide.SI_OPTION, Dailies.COMPLETED,
                  BattlePass.REWARDS_EX, BattlePass.MISSIONS_EX, Game.REWARDS_SCREEN):
        window((3440, 1440))
        wanted = (_Corners(pixel)[0][0] - 1720) * scale
        window(size)
        assert abs((_Corners(pixel)[0][0] - (size[0] / 2)) - wanted) <= 2, pixel.name
