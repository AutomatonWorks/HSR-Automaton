"""Logging out and switching the saved account, against a game that is a picture and reacts to the clicks."""

import numpy as np
import pytest

from automaton_commons.utils.login import LoginCore as core
from hsr_automaton.login import LoginManager as login
from hsr_automaton.login.AccountCheck import AccountCheck
from hsr_automaton.types.LaunchOption import LaunchOption
from hsr_automaton.ui_navigation.Game import Game

game = login.LoginManager
GOLD = (128, 212, 255)
SCREENS = {
    "form": game.LOGIN_FORM, "saved": game.SAVED_LOGIN_BOX, "start": game.START_SCREEN, "click": game.CLICK_SCREEN,
    "logged out": game.LOGGED_OUT_SCREEN, "switch": game.SWITCH_DIALOG, "clear": game.CLEAR_DIALOG,
    "return": game.RETURN_DIALOG,
}


def _Paint(name, size=(3440, 1440)):
    picture = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    picture[:, :, :3] = (90, 60, 40)
    for pixel in (SCREENS[name].members if (name in SCREENS) else ()):
        x, y = pixel.GetCoords()
        colour = int(str(pixel._color), 16)
        picture[y - 1:y + 2, x - 1:x + 2, :3] = (colour & 255, (colour >> 8) & 255, colour >> 16)
    return picture


def _Spot(target):
    return list(target.GetCoords() if hasattr(target, "GetCoords") else target)


class FakeGame:
    """Shows `screens` one after the other: the click a screen expects brings the next one."""

    def __init__(self, show, *screens):
        self.show = show
        self.left = list(screens)
        self.clicks = []
        show(np.zeros((1440, 3440, 4), dtype=np.uint8))
        self._Paint()

    def _Paint(self):
        self.show(_Paint(self.left[0]))

    def Click(self, target, *args, **kwargs):
        self.clicks.append(_Spot(target))
        if len(self.left) > 1:
            self.left.pop(0)
            self._Paint()


@pytest.fixture
def play(gameScreen, monkeypatch):
    def Start(*screens):
        fake = FakeGame(gameScreen, *screens)
        monkeypatch.setattr("automaton_commons.LibCommon.Click", fake.Click)
        return fake

    return Start


@pytest.mark.parametrize("name, size", [
    ("form", (3440, 1440)),
    ("saved", (2560, 1080)),
    ("start", (2560, 1440)),
    ("click", (1920, 1080)),
    ("logged out", (1920, 1200)),
    ("switch", (2560, 1600)),
    ("clear", (3840, 2160)),
    ("return", (3440, 1440)),
])
def test_EachScreenIsToldApart(gameScreen, name, size):
    gameScreen(np.zeros((size[1], size[0], 4), dtype=np.uint8))
    gameScreen(_Paint(name, size))
    assert [other for other, marker in SCREENS.items() if marker.Wait(25)] == [name]


@pytest.mark.parametrize(("screens", "clicks"), [
    (["form"], []),
    (["saved", "form"], [game.ANOTHER_ACCOUNT]),
    (["start", "switch", "saved", "form"], [game.START_LOG_OUT, game.SWITCH_OK, game.ANOTHER_ACCOUNT]),
    (["click", "switch", "clear", "form"], [game.CLICK_LOG_OUT, game.SWITCH_OK, game.CLEAR_OK]),
    (["start", "clear", "logged out", "form"], [game.START_LOG_OUT, game.CLEAR_OK, game.LOG_IN]),
])
def test_ALogoutAnswersWhicheverDialogShows(play, screens, clicks):
    fake = play(*screens)
    game.SwitchSavedAccount()
    assert fake.clicks == [_Spot(spot) for spot in clicks]


# "Do you want to exit?" closes the game. Its buttons are 25 px higher than those of the switch dialog.
def test_TheDialogThatClosesTheGameIsNeverClicked(gameScreen, monkeypatch):
    fake = FakeGame(gameScreen, "nothing")
    monkeypatch.setattr("automaton_commons.LibCommon.Click", fake.Click)
    monkeypatch.setattr(game, "LOGOUT_STEP_MS", 100)
    picture = _Paint("nothing")
    picture[568:872, 1338:2102, :3] = (241, 240, 240)
    picture[720:808, 1400:1700, :3] = 255
    picture[720:808, 1740:2038, :3] = GOLD
    gameScreen(picture)
    with pytest.raises(RuntimeError):
        game.SwitchSavedAccount()
    assert fake.clicks == []


def test_LeavingTheWorldGoesThroughThePhone(play, monkeypatch):
    fake = play("phone", "return", "start")
    monkeypatch.setattr(Game, "OpenPhone", classmethod(lambda cls: fake.clicks.append("phone key")))
    monkeypatch.setattr(core.LoginCore, "onLeftWorld", lambda: fake.clicks.append("left"))
    monkeypatch.setattr(login, "Sleep", lambda ms: fake.clicks.append(ms))
    game.LeaveToLoginScreen()
    assert fake.clicks == ["phone key", _Spot(game.POWER_BUTTON), _Spot(game.RETURN_CONFIRM), "left",
                           game.LEAVE_QUIET_MS]


# The account only becomes the active one once the login form is there.
def test_AFailedLogoutLeavesTheActiveAccountAlone(play, monkeypatch):
    play("start")
    monkeypatch.setattr(game, "LOGOUT_MS", 0)
    monkeypatch.setattr(game, "IsInGame", classmethod(lambda cls, delay: False))
    monkeypatch.setattr(core, "GetKeyState", lambda *args: False)
    made = []
    monkeypatch.setattr(core.AccountSettings, "SetActive", staticmethod(made.append))
    with pytest.raises(RuntimeError, match="login form"):
        game.SwitchToAccount(1)
    assert made == []


def test_AccountLaunchesAreOfferedForEveryModeThatLogsIn():
    assert set(AccountCheck.Adapter().modes) == set(LaunchOption.BUTTONS) - {LaunchOption.LAUNCH, LaunchOption.EVERYTHING_ALL}


@pytest.mark.parametrize(("text", "uid"), [
    ("UID:712345678", "712345678"), ("UID:1812345678", "1812345678"), ("UID:7123456784", None), ("UID:12345678", None)])
def test_ATenthDigitOnlyCountsForAnAsianUid(text, uid):
    match = AccountCheck.UID.search(text)
    assert (match and match.group(1)) == uid


@pytest.mark.parametrize("size", [(3440, 1440), (1920, 1200), (3840, 2160)])
def test_TheUidAreaIsInTheBottomLeftCorner(gameScreen, size):
    gameScreen(np.zeros((size[1], size[0], 4), dtype=np.uint8))
    area = AccountCheck.UID_AREA.Require()
    (left, top), (right, bottom) = area.GetTopLeftCoords(), area.GetBottomRightCoords()
    scale = 1.5 if (size[1] == 2160) else 1
    assert (0 < left < right <= 227 * scale)
    assert (size[1] - (52 * scale)) <= top < bottom < size[1]
