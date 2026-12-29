import pytest

from automaton_commons.screen.markers.OcrMarker import OcrMarker
from automaton_commons.screen.navigation import ItemGrid as ItemGridModule
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.ui_navigation.keyhints.character import CharacterSwitch as CharacterSwitchModule
from hsr_automaton.ui_navigation.keyhints.character import SideMenu as SideMenuModule
from hsr_automaton.ui_navigation.keyhints.character.CharacterSwitch import CharacterBubbles
from hsr_automaton.ui_navigation.keyhints.character.DetailsMenus import DetailsMenus
from hsr_automaton.ui_navigation.keyhints.equipment import SalvageGrid as SalvageGridModule
from hsr_automaton.ui_navigation.keyhints.equipment.EnhanceScreen import EnhanceScreen
from hsr_automaton.ui_navigation.keyhints.equipment.LevelUpScreen import LevelUpScreen
from hsr_automaton.ui_navigation.keyhints.equipment.RelicScreen import RelicScreen
from hsr_automaton.ui_navigation.keyhints.equipment.SalvageScreen import SalvageCardMarker, SalvageScreen
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps

SET_CLASSES = [CharacterBubbles, DetailsMenus, EnhanceScreen, LevelUpScreen, RelicScreen, SalvageScreen]


@pytest.fixture
def qolKeys(monkeypatch):
    keys = {"qol_up": "i", "qol_left": "j", "qol_down": "k", "qol_right": "l", "qol_previous": "u", "qol_next": "o",
            "qol_main_action": "p", "qol_second_action": "y", "qol_third_action": "h"}
    monkeypatch.setattr(QoLKey, "Get", classmethod(lambda cls, iniKey, default: keys.get(iniKey, default)))
    return keys


class FakeMouse:
    def __init__(self) -> None:
        self.position = (5, 7)
        self.clicks = []
        self.moves = []
        self.wheels = []
        self.log = []

    def Click(self, button, x, y, count, speed) -> None:
        self.clicks.append((button, x, y, speed))
        self.log.append("click")

    def Move(self, x, y, speed) -> None:
        self.moves.append((x, y, speed))
        self.log.append("move")

    def Wheel(self, flags, dx, dy, data, extra) -> None:
        self.wheels.append(data)
        self.log.append("wheel")

    def Sleep(self, ms) -> None:
        self.log.append(ms)


@pytest.fixture
def mouse(monkeypatch):
    fake = FakeMouse()
    for module in (SideMenuModule, CharacterSwitchModule):
        monkeypatch.setattr(module, "MouseClick", fake.Click)
        monkeypatch.setattr(module, "MouseMove", fake.Move)
        monkeypatch.setattr(module, "MouseGetPos", lambda: fake.position)
        monkeypatch.setattr(module, "Sleep", fake.Sleep)
    monkeypatch.setattr(CharacterSwitchModule.api, "mouseEvent", fake.Wheel)
    monkeypatch.setattr(ItemGridModule, "MouseClick", fake.Click)
    return fake


def Labels(hint: dict) -> list[list[str]]:
    return [[cap["label"] for cap in row] for row in hint["rows"]]


def HintAt(keySet, key: str):
    (hint,) = [hint for hint in keySet.Hints() if hint["rows"][0][0]["key"] == key]
    return hint["at"]


def Fix(monkeypatch, pixel, coords) -> None:
    monkeypatch.setattr(pixel, "GetCoords", lambda: coords)


def Shown(monkeypatch, marker, shown: bool) -> None:
    monkeypatch.setattr(marker, "IsOnScreen", lambda: shown)


@pytest.mark.parametrize("setClass", SET_CLASSES)
def test_EverySetIsBuiltAgainOnEachCall(qolKeys, setClass):
    first = setClass.All()
    second = setClass.All()
    assert first
    assert all(new is not old for new, old in zip(second, first, strict=True))
    for keySet in second:
        assert callable(keySet.IsOnScreen)
        assert all(callable(action) for action in keySet.Keys().values())


def test_WasdHintShowsTheConfiguredMovementKeys(qolKeys):
    hint = KeyCaps.WasdHint(SalvageScreen.WASD_AT)
    assert Labels(hint) == [["I"], ["J", "K", "L"]]
    assert [cap["arrow"] for cap in hint["rows"][1]] == ["left", "down", "right"]
    assert hint["style"] is KeyCaps.WASD


def test_DetailsMenusStepWithUpAndDown(qolKeys):
    relic, character = DetailsMenus.All()
    assert (relic.marker.textId, character.marker.textId) == ("screen.reroll", "screen.information")
    assert character.marker is DetailsMenus.CHARACTER_MARKER
    assert (len(relic.entries), len(character.entries)) == (3, 7)
    for menu, hintAt in ((relic, DetailsMenus.RELIC_HINT), (character, DetailsMenus.CHARACTER_HINT)):
        assert sorted(menu.Keys()) == ["i", "k"]
        (hint,) = menu.Hints()
        assert Labels(hint) == [["I"], ["K"]]
        assert (hint["at"], hint["style"], hint["endArrows"]) == (hintAt, KeyCaps.TAB, True)


def GoldOn(monkeypatch, menu, goldIndex) -> None:
    for index, entry in enumerate(menu.entries):
        Fix(monkeypatch, entry["click"], [100, index * 10])
        monkeypatch.setattr(entry["label"], "Wait", lambda timeout, variation, log, gold=(index == goldIndex): gold)


def test_SideMenuClicksTheNeighbourEntryAndPutsTheCursorBack(qolKeys, mouse, monkeypatch):
    _, character = DetailsMenus.All()
    GoldOn(monkeypatch, character, 3)
    character.Keys()["k"]()
    character.Keys()["i"]()
    assert mouse.clicks == [("left", 100, 40, 0), ("left", 100, 20, 0)]
    assert mouse.moves == [(5, 7, 0), (5, 7, 0)]


def test_TheCursorGoesBackOnlyAfterTheGameSawTheClick(qolKeys, mouse, bubbles, monkeypatch):
    _, character = DetailsMenus.All()
    GoldOn(monkeypatch, character, 3)
    character.Move(1)
    RingAt(monkeypatch, [495, 30])
    bubbles.Move(1)
    bubbles.Move(-1)
    wait = SideMenuModule.SideMenu.CURSOR_BACK_MS
    assert mouse.log == ["click", wait, "move", "click", wait, "move", "move", "wheel", wait, "move"]


def test_SideMenuStopsAtItsEnds(qolKeys, mouse, monkeypatch):
    relic, _ = DetailsMenus.All()
    GoldOn(monkeypatch, relic, 0)
    relic.Keys()["i"]()
    GoldOn(monkeypatch, relic, 2)
    relic.Keys()["k"]()
    assert mouse.clicks == []


def test_SideMenuDoesNothingWithoutAGoldLabel(qolKeys, mouse, monkeypatch):
    relic, _ = DetailsMenus.All()
    GoldOn(monkeypatch, relic, None)
    relic.Keys()["k"]()
    assert mouse.clicks == []


def test_CharacterSwitchUsesPreviousAndNextOnTheCharacterMenu(qolKeys):
    (switch,) = CharacterBubbles.All()
    assert sorted(switch.Keys()) == ["o", "u"]
    assert switch.marker is DetailsMenus.CHARACTER_MARKER
    assert [Labels(hint) for hint in switch.Hints()] == [[["U"]], [["O"]]]
    assert [hint["at"] for hint in switch.Hints()] == [CharacterBubbles.Q_HINT, CharacterBubbles.E_HINT]
    assert all(hint["style"] is KeyCaps.BUBBLE for hint in switch.Hints())


@pytest.fixture
def bubbles(monkeypatch):
    # FHD slots: the 2nd at 606, the 16th at 2118, so 108 px apart; the first bubble's ring starts at 495.
    Fix(monkeypatch, CharacterBubbles.SLOT_2, [606, 67])
    Fix(monkeypatch, CharacterBubbles.SLOT_16, [2118, 67])
    Fix(monkeypatch, CharacterBubbles.RING_FIRST, [495, 67])
    (switch,) = CharacterBubbles.All()
    return switch


def RingAt(monkeypatch, hit) -> None:
    monkeypatch.setattr(CharacterBubbles.RING, "Wait", lambda timeout, variation, log: hit)


def test_CharacterSwitchClicksTheBubbleNextToTheRing(qolKeys, mouse, bubbles, monkeypatch):
    RingAt(monkeypatch, [495 + (3 * 108) + 20, 30])
    bubbles.Keys()["o"]()
    bubbles.Keys()["u"]()
    assert mouse.clicks == [("left", 606 + (3 * 108), 67, 0), ("left", 606 + 108, 67, 0)]
    assert mouse.moves == [(5, 7, 0), (5, 7, 0)]
    assert mouse.wheels == []


def test_CharacterSwitchScrollsTheBarPastItsEnds(qolKeys, mouse, bubbles, monkeypatch):
    RingAt(monkeypatch, [495, 30])
    bubbles.Keys()["u"]()
    RingAt(monkeypatch, [495 + (15 * 108), 30])
    bubbles.Keys()["o"]()
    assert mouse.clicks == []
    assert mouse.wheels == [120, (-120) & 0xFFFFFFFF]
    assert mouse.moves == [(606, 67, 0), (5, 7, 0), (606, 67, 0), (5, 7, 0)]


def test_CharacterSwitchScrollsWhenTheRingIsHidden(qolKeys, mouse, bubbles, monkeypatch):
    RingAt(monkeypatch, False)
    bubbles.Keys()["o"]()
    assert mouse.clicks == []
    assert mouse.wheels == [(-120) & 0xFFFFFFFF]


def test_EnhanceKeyClicksTheButton(qolKeys):
    (keys,) = EnhanceScreen.All()
    assert keys.buttons == {"p": EnhanceScreen.BUTTON}
    assert HintAt(keys, "p") is EnhanceScreen.HINT
    assert keys.Hints()[0]["style"] is KeyCaps.CORNER
    assert keys.marker.textId == "screen.enhance_button"


def test_LevelUpKeysDiscardAndLock(qolKeys):
    (keys,) = LevelUpScreen.All()
    assert keys.buttons == {"y": LevelUpScreen.DISCARD_ICON, "h": LevelUpScreen.LOCK_ICON}
    assert (HintAt(keys, "y"), HintAt(keys, "h")) == (LevelUpScreen.DISCARD_HINT, LevelUpScreen.LOCK_HINT)
    assert keys.marker.textId == "screen.level_up"


def test_RelicScreenIconsAndActionButton(qolKeys):
    icons, action = RelicScreen.All()
    assert icons.buttons == {"y": RelicScreen.DISCARD_ICON, "h": RelicScreen.LOCK_ICON}
    assert (HintAt(icons, "y"), HintAt(icons, "h")) == (RelicScreen.DISCARD_HINT, RelicScreen.LOCK_HINT)
    assert all(hint["style"] is KeyCaps.DARK for hint in icons.Hints())
    assert action.buttons == {"p": RelicScreen.ACTION_BUTTON}
    assert HintAt(action, "p") is RelicScreen.ACTION_HINT
    assert icons.marker.textId == action.marker.textId == "screen.relic_switch"


def test_SalvageScreenWalksTheListAndActsOnTheCard(qolKeys):
    grid, keys = SalvageScreen.All()
    assert sorted(grid.Keys()) == ["i", "j", "k", "l"]
    assert Labels(grid.Hints()[0]) == [["I"], ["J", "K", "L"]]
    assert grid.marker is SalvageScreen.TITLE_MARKER
    assert keys.buttons == {"y": SalvageScreen.DISCARD_ICON, "h": SalvageScreen.LOCK_ICON}
    assert (HintAt(keys, "y"), HintAt(keys, "h")) == (SalvageScreen.DISCARD_HINT, SalvageScreen.LOCK_HINT)
    assert isinstance(keys.marker, SalvageCardMarker)


@pytest.mark.parametrize(("title", "emptyCard", "expected"), [(True, False, True), (True, True, False),
                                                              (False, False, False)])
def test_SalvageCardKeysNeedTheTitleAndASelectedRelic(monkeypatch, title, emptyCard, expected):
    Shown(monkeypatch, SalvageScreen.TITLE_MARKER, title)
    Shown(monkeypatch, SalvageScreen.EMPTY_CARD_MARKER, emptyCard)
    assert SalvageCardMarker(SalvageScreen.TITLE_MARKER, SalvageScreen.EMPTY_CARD_MARKER).IsOnScreen() == expected


@pytest.fixture
def salvageGrid(qolKeys, monkeypatch):
    Fix(monkeypatch, SalvageScreen.FIRST_TILE, [578, 313])
    Fix(monkeypatch, SalvageScreen.LAST_TILE, [2325, 759])
    monkeypatch.setattr(SalvageGridModule, "GetGameClientSize", lambda: [2560, 1080])
    grid, _ = SalvageScreen.All()
    return grid


@pytest.mark.parametrize(("options", "lastY", "rows"), [(False, 759, 4), (True, 313 + (2 * 148.66666666666666), 3)])
def test_SalvageGridLosesItsLastRowUnderTheOptionsBar(salvageGrid, monkeypatch, options, lastY, rows):
    Shown(monkeypatch, SalvageScreen.OPTIONS_MARKER, options)
    layout = salvageGrid.Layout()
    assert (layout["columns"], layout["rows"]) == (15, rows)
    assert layout["last"] == [2325, pytest.approx(lastY)]


def test_SalvageGridHasOneMoreColumnAtQhd(salvageGrid, monkeypatch):
    Shown(monkeypatch, SalvageScreen.OPTIONS_MARKER, False)
    monkeypatch.setattr(SalvageGridModule, "GetGameClientSize", lambda: [3440, 1440])
    assert salvageGrid.Layout()["columns"] == 16


def test_SalvageGridStartsOnTheFirstTileWhileNothingIsSelected(salvageGrid, mouse, monkeypatch):
    Shown(monkeypatch, SalvageScreen.EMPTY_CARD_MARKER, True)
    salvageGrid.Keys()["l"]()
    salvageGrid.Keys()["k"]()
    assert mouse.clicks == [("left", 578, 313, 0), ("left", 578, 313, 0)]


def test_SalvageGridStepsFromTheSelectedTile(salvageGrid, mouse, monkeypatch):
    Shown(monkeypatch, SalvageScreen.EMPTY_CARD_MARKER, False)
    Shown(monkeypatch, SalvageScreen.OPTIONS_MARKER, False)
    monkeypatch.setattr(ItemGridModule, "MouseGetPos", lambda: (578, 313))
    salvageGrid.Keys()["l"]()
    salvageGrid.Keys()["l"]()
    assert mouse.clicks == [("left", 578, 313, 0), ("left", 703, 313, 0)]


def test_OcrMarkersOfTheSalvageScreen():
    markers = (SalvageScreen.TITLE_MARKER, SalvageScreen.EMPTY_CARD_MARKER, SalvageScreen.OPTIONS_MARKER)
    assert all(isinstance(marker, OcrMarker) for marker in markers)
    assert [marker.textId for marker in markers] == ["screen.salvage_relic", "screen.select_items_to_salvage",
                                                     "screen.relic_exp_material"]
