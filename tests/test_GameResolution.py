"""The launch resolution is written where HSR reads its own size, right before the game starts."""

import json

import pytest

from automaton_commons.utils.launch.LauncherCore import LauncherCore
from hsr_automaton.suites import LauncherSuites as LauncherSuitesModule
from hsr_automaton.suites.LauncherSuites import LauncherSuites
from hsr_automaton.utils.launch import GameResolution as Module
from hsr_automaton.utils.launch.GameResolution import GameResolution


@pytest.fixture
def game(monkeypatch, tmp_path):
    """The game's registry key and the launch settings."""
    state = {"size": (1920, 1080), "borderless": True, "opened": []}
    state["values"] = {GameResolution.VALUE: b'{"width":3440,"height":1440,"isFullScreen":true}\0'}

    class FakeKey:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    def QueryValueEx(_key, name):
        if name not in state["values"]:
            raise FileNotFoundError(name)
        return state["values"][name], 3

    monkeypatch.setattr(Module.winreg, "OpenKey", lambda _root, path, *_: state["opened"].append(path) or FakeKey())
    monkeypatch.setattr(Module.winreg, "QueryValueEx", QueryValueEx)
    monkeypatch.setattr(Module.winreg, "SetValueEx",
                        lambda _key, name, _reserved, _kind, value: state["values"].update({name: value}))
    monkeypatch.setattr(Module.LaunchDisplay, "Resolution", lambda: state["size"])
    monkeypatch.setattr(Module.LaunchDisplay, "_MonitorSize", lambda: (3440, 1440))
    monkeypatch.setattr(Module.LaunchDisplay, "Borderless", lambda: state["borderless"])
    monkeypatch.setattr(Module.Logger, "Log", lambda message, level=None: None)
    (tmp_path / "StarRail_Data").mkdir()
    (tmp_path / "StarRail_Data" / "app.info").write_text("Cognosphere\nStar Rail", encoding="utf-8")
    state["exe"] = str(tmp_path / "StarRail.exe")
    return state


def _Stored(game):
    value = game["values"][GameResolution.VALUE]
    assert value.endswith(b"\0")
    return tuple(json.loads(value[:-1]).values())


@pytest.mark.parametrize("size, borderless, expected", [
    ((1920, 1080), True, (1920, 1080, False)),
    ((1920, 1080), False, (1920, 1080, True)),
    ((3440, 1440), True, (3440, 1440, True)),
    (None, True, (3440, 1440, True)),
], ids=["smaller-borderless", "smaller-keeps-the-games-mode", "monitor-size", "last-used"])
def test_TheGameOpensAtTheLaunchResolution(game, size, borderless, expected):
    game["size"], game["borderless"] = size, borderless
    GameResolution.Apply(game["exe"])
    assert _Stored(game) == expected


def test_BackToTheMonitorSizeIsFullscreenAgain(game):
    game["values"][GameResolution.VALUE] = b'{"width":1920,"height":1080,"isFullScreen":false}\0'
    game["size"] = (3440, 1440)
    GameResolution.Apply(game["exe"])
    assert _Stored(game) == (3440, 1440, True)
    assert game["opened"] == [r"Software\Cognosphere\Star Rail"]


def test_AGameThatNeverRanIsLeftAlone(game):
    game["values"].clear()
    GameResolution.Apply(game["exe"])
    assert game["values"] == {}


@pytest.mark.parametrize("isRunning, expected", [(False, ["size", "launch"]), (True, ["launch"])])
def test_OnlyAGameThatIsNotRunningGetsTheSize(monkeypatch, isRunning, expected):
    steps = []
    monkeypatch.setattr(LauncherSuitesModule, "ProcessExist", lambda pid: isRunning)
    monkeypatch.setattr(LauncherSuitesModule.FileHelper, "GetGamePID", lambda: 1)
    monkeypatch.setattr(LauncherSuites, "GameExe", lambda: "StarRail.exe")
    monkeypatch.setattr(LauncherSuitesModule.GameResolution, "Apply", lambda exe: steps.append("size"))
    monkeypatch.setattr(LauncherCore, "LaunchGame", classmethod(lambda cls: steps.append("launch")))
    LauncherSuites.LaunchGame()
    assert steps == expected
