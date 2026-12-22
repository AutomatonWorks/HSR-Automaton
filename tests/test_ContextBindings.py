import pytest

from automaton_commons.screen.navigation.ScreenKeys import ScreenKeys
from automaton_commons.utils.macros.MacroStack import MacroStack
from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.suites.MacroSuites import MacroSuites


class FakeScreen:
    def __init__(self) -> None:
        self.running = False
        self.reads = []
        self.disabled = 0
        self.contextStates = []


@pytest.fixture
def screen(host, monkeypatch):
    """A game showing a menu: every screen read, hint change and context hotkey registration is recorded."""
    fake = FakeScreen()

    def CharaIcon(*_) -> bool:
        fake.reads.append("charaIcon")
        return False

    def Disable() -> None:
        fake.disabled += 1

    monkeypatch.setattr(MacroSuitesModule.Game.UI.CHARA_ICON, "Wait", CharaIcon)
    monkeypatch.setattr(ScreenKeys, "Refresh", lambda: fake.reads.append("keyScreens"))
    monkeypatch.setattr(ScreenKeys, "Disable", Disable)
    monkeypatch.setattr(MacroStack, "Running", lambda: fake.running)
    monkeypatch.setattr(MacroSuitesModule.BasicAuto, "ContextActionHotkey", lambda: "*RButton")
    monkeypatch.setattr(MacroSuitesModule.BasicAuto, "ContextActionOn", True)
    monkeypatch.setattr(MacroSuitesModule, "Hotkey", lambda key, action, state: fake.contextStates.append(state))
    monkeypatch.setattr(MacroSuites, "lastBindingState", "")
    monkeypatch.setattr(MacroSuites, "lastBindingError", "")
    return fake


def test_no_screen_read_while_a_macro_runs(screen):
    screen.running = True
    MacroSuites.ConfigureContextualBindings()
    MacroSuites.ConfigureContextualBindings()
    assert screen.reads == []
    assert screen.disabled == 2
    assert screen.contextStates == ["Off"]


def test_hints_and_context_hotkey_return_after_the_macro(screen):
    MacroSuites.ConfigureContextualBindings()
    screen.running = True
    MacroSuites.ConfigureContextualBindings()
    screen.running = False
    screen.reads.clear()
    MacroSuites.ConfigureContextualBindings()
    assert screen.reads == ["charaIcon", "keyScreens"]
    assert screen.contextStates == ["On", "Off", "On"]
