from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from automaton_commons.utils.login import LoginCore as core
from hsr_automaton.login import LoginManager as login
from hsr_automaton.login import LoginProgress as progress
from hsr_automaton.login.LoginProgress import LoginProgress, LoginStopped

game = login.LoginManager
SCREENS = {
    "form": (game.LOGIN_FORM, game.SOCIAL_ICON, game.APPLE_ICON),
    "saved": (game.SAVED_LOGIN_BOX, game.SAVED_FIELD_TOP, game.SAVED_FIELD_BOTTOM, game.SAVED_LOGO),
    "start": (game.START_SCREEN, game.START_EXIT, game.START_EXIT_RING),
    "click": (game.CLICK_SCREEN, game.CLICK_EXIT, game.CLICK_EXIT_RING),
    "puzzle": (game.PUZZLE_POPUP, game.PUZZLE_STRIP, game.PUZZLE_HEADER, game.PUZZLE_BOTTOM),
    "dialog": (game.DIALOG, game.DIALOG_FOOTER),
    "supply": (game.SUPPLY_EMBLEM, game.SUPPLY_LAMP, game.SUPPLY_RED_TOP, game.SUPPLY_RED_SIDE),
    "supply_reward": (game.SUPPLY_REWARD, game.SUPPLY_JADE, game.SUPPLY_STAR_LEFT, game.SUPPLY_STAR_RIGHT,
                      game.SUPPLY_AMOUNT_BAR),
}


def _Paint(size, *pixels, shade=0):
    """A mid-blue client area with each pixel's colour around its spot, `shade` darker or lighter."""
    picture = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    picture[:, :, :3] = (90, 60, 40)
    for pixel in pixels:
        x, y = pixel.GetCoords()
        colour = int(str(pixel._color), 16)
        shaded = [min(max(channel + shade, 0), 255) for channel in (colour & 255, (colour >> 8) & 255, colour >> 16)]
        picture[y - 1:y + 2, x - 1:x + 2, :3] = shaded
    return picture


@pytest.fixture
def clicks(monkeypatch):
    clicked = []
    monkeypatch.setattr(login, "Click", lambda target, *args, **kwargs: clicked.append(target))
    monkeypatch.setattr(login, "Sleep", Mock())
    monkeypatch.setattr(core, "RemoteRuns", Mock())
    return clicked


def _ShowScreen(gameScreen, name, size=(3440, 1440), shade=0):
    gameScreen(np.zeros((size[1], size[0], 4), dtype=np.uint8))
    gameScreen(_Paint(size, *SCREENS[name][1:], shade=shade))


def _ShowText(monkeypatch, *texts):
    """What the OCR reads, one text per read; the last one stays."""
    left = list(texts)
    monkeypatch.setattr(login.LibOCR, "FromArea", staticmethod(
        lambda *args, **kwargs: SimpleNamespace(text=left.pop(0) if (len(left) > 1) else left[0])))


@pytest.mark.parametrize("name, size", [
    ("form", (3440, 1440)),
    ("saved", (2560, 1080)),
    ("start", (2560, 1440)),
    ("click", (1920, 1080)),
    ("puzzle", (1920, 1200)),
    ("dialog", (2560, 1600)),
    ("supply", (3840, 2160)),
    ("supply_reward", (3440, 1440)),
])
def test_EachScreenIsToldApart(gameScreen, name, size):
    _ShowScreen(gameScreen, name, size)
    assert [other for other, (marker, *_) in SCREENS.items() if marker.Wait(25)] == [name]


@pytest.mark.parametrize("name", ["form", "start"])
def test_AFadingScreenIsStillRecognised(gameScreen, name):
    _ShowScreen(gameScreen, name, shade=-3)
    assert SCREENS[name][0].Wait(25)


def test_ABlueEventPopupIsNoPuzzle(gameScreen):
    gameScreen(np.zeros((1440, 3440, 4), dtype=np.uint8))
    gameScreen(_Paint((3440, 1440), game.PUZZLE_STRIP))
    assert not game.PUZZLE_POPUP.Wait(25)


@pytest.mark.parametrize(("name", "expected"), [
    ("form", []), ("saved", []), ("puzzle", []), ("supply", []), ("supply_reward", []),
    ("start", [game.VCR]), ("click", [game.VCR])])
def test_BeginLoginOnlyClicksATitleScreen(gameScreen, clicks, name, expected):
    _ShowScreen(gameScreen, name)
    assert game.BeginLogin()
    assert clicks == expected


@pytest.mark.parametrize(("name", "expected"), [
    ("form", []), ("saved", [game.START_SAVED_GAME]), ("start", [game.VCR]), ("dialog", [game.VCR]),
    ("supply", [game.VCR]), ("supply_reward", [game.VCR])])
def test_AdvanceLoginClicksWhatTheScreenNeeds(gameScreen, clicks, name, expected):
    _ShowScreen(gameScreen, name)
    game.AdvanceLogin()
    assert clicks == expected


def test_AnUpdateForTheLauncherEndsTheLogin(gameScreen, clicks, monkeypatch):
    _ShowScreen(gameScreen, "dialog")
    _ShowText(monkeypatch, "Version update found. To continue your journey, please go to your launcher")
    with pytest.raises(LoginStopped, match="launcher"):
        game.BeginLogin()
    assert clicks == []


def test_AFailedDownloadIsTriedAgain(gameScreen, clicks, monkeypatch):
    _ShowScreen(gameScreen, "dialog")
    _ShowText(monkeypatch, "Resource download failed. Try again?")
    game.AcceptUpdateNotice()
    assert clicks == [game.DIALOG_CONFIRM]


def test_AnUnknownDialogIsLeftAlone(gameScreen, clicks, monkeypatch):
    _ShowScreen(gameScreen, "dialog")
    _ShowText(monkeypatch, "Return to login page?")
    game.AcceptUpdateNotice()
    assert clicks == []


@pytest.mark.parametrize(("notice", "error"), [
    ("Account or password error", LoginStopped), ("Too many requests. Please", core.LoginLimited)])
def test_ARefusedLoginIsPressedOnlyOnce(gameScreen, clicks, monkeypatch, notice, error):
    _ShowScreen(gameScreen, "form")
    _ShowText(monkeypatch, "Enter password", "Enter password", notice)
    with pytest.raises(error):
        game.ClickStartGame()
    assert clicks == [game.START_GAME]


def test_AHudThatVanishesIsNotInGameYet(monkeypatch):
    seen = []
    monkeypatch.setattr(login, "WaitGone", lambda pixels, timeout: seen.append(timeout) or True)
    assert game.AnswerWorldPopup(game.WORLD_POPUP_MS)
    assert not game.AnswerWorldPopup(0)
    assert seen == [game.WORLD_POPUP_MS]


@pytest.mark.parametrize("inWorld", [True, False])
def test_AMissingLoginScreenIsFineOnlyInTheWorld(host, monkeypatch, inWorld):
    monkeypatch.setattr(login, "IsInScreen", Mock(return_value=inWorld))
    monkeypatch.setattr(game, "ExitIfGameClosed", Mock())
    monkeypatch.setattr(LoginProgress, "_KeepPicture", Mock(return_value="picture.png"))
    if inWorld:
        assert game.LoginScreenMissing()
        return
    with pytest.raises(LoginStopped, match="picture.png"):
        game.LoginScreenMissing()


@pytest.fixture
def clock(host, monkeypatch):
    now = SimpleNamespace(ms=0)
    monkeypatch.setattr(progress, "TickCount", lambda: now.ms)
    monkeypatch.setattr(LoginProgress, "_KeepPicture", Mock(return_value="picture.png"))
    return now


def _RunRounds(watch, clock, screens, roundMs):
    for screen in screens:
        clock.ms += roundMs
        watch.Check(screen)


def test_ALoginWithNoNewScreenEnds(clock):
    watch = LoginProgress()
    # two screens that keep replacing each other are no progress either
    with pytest.raises(LoginStopped, match="picture.png"):
        _RunRounds(watch, clock, ["title", "download"] * 200, 4000)
    assert clock.ms == pytest.approx(LoginProgress.STUCK_MS, abs=10000)


def test_ANewScreenStartsTheTimeAgain(clock):
    watch = LoginProgress()
    _RunRounds(watch, clock, ["title"] * 140, 4000)
    _RunRounds(watch, clock, ["click"] * 140, 4000)


def test_WaitingForAPersonDoesNotCount(clock):
    watch = LoginProgress()
    _RunRounds(watch, clock, ["title", "title"], 1800000)


def test_TheKeptPictureIsTheWholeGame(gameScreen):
    from PySide6.QtGui import QImage

    gameScreen(_Paint((1920, 1080)))
    path = LoginProgress._KeepPicture()
    picture = QImage(path)
    assert (picture.width(), picture.height()) == (1920, 1080)
