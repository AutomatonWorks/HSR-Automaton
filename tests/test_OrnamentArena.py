"""Ornament Extraction between Start Challenge and the first turn: walk up, a technique per character, then attack."""

import pytest

from automaton_commons.utils.launch import LauncherCore as LauncherCoreModule
from hsr_automaton.battle import BattleScreen as BattleScreenModule
from hsr_automaton.battle import OrnamentArena as OrnamentArenaModule
from hsr_automaton.battle.LibBattle import LibBattle
from hsr_automaton.battle.OrnamentArena import OrnamentArena
from hsr_automaton.login import LoginManager as LoginManagerModule
from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.suites.LauncherSuites import LauncherSuites
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.hotkeys.Key import Key
from hsr_automaton.utils.reporting.Report import GlobalReport, Report

DIALOG, ARENA, FIGHT, ELSEWHERE = "dialog", "arena", "fight", "elsewhere"
WALK = ["{w down}", "{w up}"]


class _Game:
    """screens: what comes after Start Challenge. The fight starts with the given action, counted over keys and attacks."""

    def __init__(self, screens, startsWith):
        self.screens = list(screens)
        self.startsWith = startsWith
        self.log = []
        self.ms = 0
        self.fightAt = None

    def Screen(self):
        if (self.fightAt is not None) and (self.ms >= self.fightAt):
            return FIGHT
        return ELSEWHERE if (self.fightAt is not None) else self.screens[0]

    def Act(self, action):
        self.log.append(action)
        if self.log.count(action) == self.startsWith.get(action):
            self.fightAt = self.ms + 4000

    def SendInput(self, keys):
        self.Act(keys)

    def SendKey(self, key):
        self.Act(key)
        # the technique counts per character
        if key == Key.Technique:
            self.Act(f"technique {self.log.count(key)}")

    def Click(self, target):
        assert (target is OrnamentArena.NoSaveFile.CONFIRM) and (self.Screen() == DIALOG)
        self.log.append("confirm")
        self.screens.pop(0)

    def Sleep(self, ms):
        self.ms += ms

    def IsLit(self, pixelDef):
        shownOn = {OrnamentArena.NoSaveFile.CONFIRM: DIALOG, OrnamentArena.NoSaveFile.ICON: DIALOG,
                   OrnamentArena.EXIT_DOOR: ARENA, OrnamentArena.EXIT_ARROW: ARENA, Game.UI.CHARA_ICON: ARENA}
        return self.Screen() == shownOn[pixelDef]


@pytest.fixture
def start(host, monkeypatch):
    def Start(screens=(ARENA,), **startsWith):
        game = _Game(screens, {name.replace("_", " "): count for name, count in startsWith.items()})
        for module in (OrnamentArenaModule, BattleScreenModule):
            monkeypatch.setattr(module, "Sleep", game.Sleep)
            monkeypatch.setattr(module, "TickCount", lambda: game.ms)
        for name in ("SendInput", "SendKey", "Click"):
            monkeypatch.setattr(OrnamentArenaModule, name, getattr(game, name))
        monkeypatch.setattr(OrnamentArenaModule.StatusOverlay, "Step", lambda *args: None)
        monkeypatch.setattr(BattleScreenModule, "KeepPicture", lambda name: "picture.png")
        monkeypatch.setattr(OrnamentArena, "_IsLit", staticmethod(game.IsLit))
        monkeypatch.setattr(LibBattle, "IsBarShown", classmethod(lambda cls: game.Screen() == FIGHT))
        return game

    GlobalReport.Clear()
    yield Start
    GlobalReport.Clear()


def _Keys(game):
    return [action for action in game.log if not action.startswith("technique")]


def test_FourTechniquesThenAnAttack(start):
    game = start(**{"{LButton}": 1})
    OrnamentArena.StartFight()
    assert _Keys(game) == [*WALK, "1", "e", "2", "e", "3", "e", "4", "e", "{LButton}"]
    assert game.Screen() == FIGHT


def test_ATechniqueThatStartsTheFightEndsTheRest(start):
    game = start(technique_3=1)
    OrnamentArena.StartFight()
    assert _Keys(game) == [*WALK, "1", "e", "2", "e", "3", "e"]


def test_AnAttackThatHitsNothingIsRepeatedFromCloser(start):
    game = start(**{"{LButton}": 3})
    OrnamentArena.StartFight()
    assert _Keys(game)[10:] == ["{LButton}", *WALK, "{LButton}", *WALK, "{LButton}"]


def test_ABossThatIsNeverReachedStopsTheRun(start):
    game = start()
    with pytest.raises(RuntimeError, match="unknown screen"):
        OrnamentArena.StartFight()
    assert game.log.count("{LButton}") == OrnamentArena.MAX_ATTACKS
    assert game.log.count("{w down}") == game.log.count("{w up}")


@pytest.mark.parametrize("screens", [(DIALOG, ARENA), (ARENA,)])
def test_TheMissingSaveFileIsConfirmedAndReported(start, screens):
    game = start(screens, technique_1=1)
    OrnamentArena.StartFight()
    isMissing = screens[0] == DIALOG
    assert game.log.count("confirm") == int(isMissing)
    GlobalReport.AddCombatRun(1, 0)
    detail = next(entry["detail"] for entry in GlobalReport.message if entry["name"] == Report.COMBAT)
    assert ("without a save file" in detail) == isMissing


def test_AFightThatRunsAlreadyGetsNoKeys(start):
    game = start((FIGHT,))
    OrnamentArena.StartFight()
    assert game.log == []


def test_AnotherScreenGetsNoKeys(start):
    game = start((ELSEWHERE,))
    with pytest.raises(RuntimeError, match="unknown screen"):
        OrnamentArena.StartFight()
    assert game.log == []


class _Exit:
    """Esc and Confirm switch between the arena, its leave box, the load and the world. `drops`: inputs the game ignores."""

    def __init__(self, screen, drops=0):
        self.screen = screen
        self.drops = drops
        self.log = []
        self.ms = 0
        self.worldAt = None

    def _Act(self, action, screen, after):
        self.log.append(action)
        assert self.screen == screen
        if self.drops > 0:
            self.drops -= 1
            return
        self.screen = after

    def SendKey(self, key):
        self._Act(key, ARENA, DIALOG)

    def Click(self, target):
        assert target is OrnamentArena.NoSaveFile.CONFIRM
        self._Act("confirm", DIALOG, ELSEWHERE)
        if self.screen == ELSEWHERE:
            self.worldAt = self.ms + 5000

    def Sleep(self, ms):
        self.ms += ms
        if (self.worldAt is not None) and (self.ms >= self.worldAt):
            self.screen = "world"

    def IsLit(self, pixelDef):
        if pixelDef is Game.UI.CHARA_ICON:
            return self.screen in (ARENA, "world")
        isDoor = pixelDef in (OrnamentArena.EXIT_DOOR, OrnamentArena.EXIT_ARROW)
        return self.screen == (ARENA if isDoor else DIALOG)


@pytest.fixture
def leave(host, monkeypatch):
    def Setup(screen, drops=0):
        game = _Exit(screen, drops)
        for name in ("SendKey", "Click", "Sleep"):
            monkeypatch.setattr(OrnamentArenaModule, name, getattr(game, name))
        monkeypatch.setattr(OrnamentArenaModule, "TickCount", lambda: game.ms)
        monkeypatch.setattr(OrnamentArena, "_IsLit", staticmethod(game.IsLit))
        return game

    GlobalReport.Clear()
    yield Setup
    GlobalReport.Clear()


@pytest.mark.parametrize("screen,drops,log", [
    (ARENA, 0, ["esc", "confirm"]),
    (ARENA, 1, ["esc", "esc", "confirm"]),
    ("world", 0, []),
])
def test_TheArenaIsLeftForTheWorld(leave, screen, drops, log):
    game = leave(screen, drops)
    OrnamentArena.Leave()
    assert (game.log, game.screen) == (log, "world")


def test_AnArenaWhoseExitDoorShowsLateIsLeftToo(leave, monkeypatch):
    game = leave(ARENA)

    def IsLit(pixelDef):
        isDoor = pixelDef in (OrnamentArena.EXIT_DOOR, OrnamentArena.EXIT_ARROW)
        return game.IsLit(pixelDef) and ((not isDoor) or (game.ms >= 500))

    monkeypatch.setattr(OrnamentArena, "_IsLit", staticmethod(IsLit))
    OrnamentArena.Leave()
    assert (game.log, game.screen) == (["esc", "confirm"], "world")


def test_OnlyTheFirstWayBackAfterAFightWaitsForTheDoor(leave, monkeypatch):
    game = leave("world")
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: True)
    monkeypatch.setattr(OrnamentArena, "_mayBeInside", True)
    MacroSuitesModule.BackToGame()
    waited = game.ms
    assert waited >= OrnamentArena.SETTLE_MS
    MacroSuitesModule.BackToGame()
    assert game.ms == waited


def test_AnErrorWhileTheArenaLoadsStillLeavesIt(start, leave, monkeypatch):
    start((ELSEWHERE,))
    with pytest.raises(RuntimeError, match="unknown screen"):
        OrnamentArena.StartFight()
    game = leave(ARENA)

    def IsLit(pixelDef):
        isDoor = pixelDef in (OrnamentArena.EXIT_DOOR, OrnamentArena.EXIT_ARROW)
        return game.IsLit(pixelDef) and ((not isDoor) or (game.ms >= 500))

    monkeypatch.setattr(OrnamentArena, "_IsLit", staticmethod(IsLit))
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: True)
    MacroSuitesModule.BackToGame()
    assert game.screen == "world"


def test_AnErrorInTheArenaLeadsBackToTheWorldBeforeTheClaims(leave, monkeypatch):
    game = leave(ARENA)
    # the arena has the icon of the open world
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: True)
    MacroSuitesModule.BackToGame()
    assert game.screen == "world"


def test_AnArenaThatCannotBeLeftIsReported(leave, monkeypatch):
    leave(ARENA, 1000)
    errors = []
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: True)
    monkeypatch.setattr(GlobalReport, "AddError", errors.append)
    MacroSuitesModule.BackToGame()
    assert "arena" in str(errors[0])


def test_ARunThatStartsInTheArenaLeavesItFirst(leave, monkeypatch):
    game = leave(ARENA)
    monkeypatch.setattr(LauncherCoreModule, "BackToScreen", lambda *args: True)
    LauncherSuites.ReturnToWorld()
    assert game.screen == "world"


@pytest.mark.parametrize("screen,isInGame", [(ARENA, False), ("world", True)])
def test_TheArenaIsNotTheWorldForTheLogin(leave, monkeypatch, screen, isInGame):
    leave(screen)
    monkeypatch.setattr(LoginManagerModule, "IsInScreen", lambda *args: True)
    monkeypatch.setattr(LoginManagerModule, "Sleep", lambda ms: None)
    assert LoginManagerModule.LoginManager.IsInGame(500) is isInGame
