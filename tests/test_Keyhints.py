import numpy as np
import pytest

from automaton_commons.screen.capture import LibScreen
from automaton_commons.screen.markers.AllMarkers import AllMarkers
from automaton_commons.screen.navigation import ItemGrid as ItemGridModule
from automaton_commons.utils.hotkeys.QoLKey import QoLKey
from hsr_automaton.ui_navigation.keyhints.character import CharacterSwitch as CharacterSwitchModule
from hsr_automaton.ui_navigation.keyhints.character import SideMenu as SideMenuModule
from hsr_automaton.ui_navigation.keyhints.character.CharacterSwitch import CharacterBubbles
from hsr_automaton.ui_navigation.keyhints.character.DetailsMenus import DetailsMenus
from hsr_automaton.ui_navigation.keyhints.equipment.EnhanceScreen import EnhanceScreen
from hsr_automaton.ui_navigation.keyhints.equipment.LevelUpScreen import LevelUpScreen
from hsr_automaton.ui_navigation.keyhints.equipment.RelicScreen import RelicScreen
from hsr_automaton.ui_navigation.keyhints.equipment.SalvageScreen import SalvageScreen
from hsr_automaton.ui_navigation.keyhints.KeyCaps import KeyCaps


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
        self.downs = []
        self.log = []

    def Click(self, button, x, y, count, speed, downOrUp="") -> None:
        if downOrUp:
            self.log.append("down" if (downOrUp == "D") else "up")
            if downOrUp == "D":
                self.downs.append(x)
            return
        self.clicks.append((button, x, y, speed))
        self.log.append("click")

    def Move(self, x, y, speed) -> None:
        self.moves.append((x, y, speed))
        self.log.append("move")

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


def test_WasdHintShowsTheConfiguredMovementKeys(qolKeys):
    hint = KeyCaps.WasdHint(SalvageScreen.WASD_AT)
    assert Labels(hint) == [["I"], ["J", "K", "L"]]
    assert [cap["arrow"] for cap in hint["rows"][1]] == ["left", "down", "right"]
    assert hint["style"] is KeyCaps.WASD


def test_DetailsMenusStepWithUpAndDown(qolKeys):
    relic, character = DetailsMenus.All()
    assert (relic.marker, character.marker) == (DetailsMenus.RELIC_MARKER, DetailsMenus.CHARACTER_MARKER)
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
    bubbles.Move(1)
    wait = SideMenuModule.SideMenu.CURSOR_BACK_MS
    assert mouse.log == ["click", wait, "move", "click", wait, "move"]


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


GOLD_RING, PURPLE_RING = (0x62, 0xA5, 0xDE), (0xB3, 0x42, 0x72)


# The bar at 16:9: from 420 to 1474, bubbles 108 px apart, the ring's top 29 px wide, 9 px faded at either end.
class FakeBar:
    LEFT, RIGHT = 420, 1474
    FADE = 9

    def __init__(self, mouse) -> None:
        self.mouse = mouse
        self.ring = 505
        self.color = GOLD_RING
        self.others = []
        self.draggedBy = 0

    def Pixels(self, x, y, width, height):
        if self.mouse.log and (self.mouse.log[-1] == "up"):
            self.ring = None if (self.ring is None) else (self.ring + self.draggedBy)
            self.draggedBy = 0
        pixels = np.zeros((height, width, 4), dtype="uint8")
        middles = [(middle, 2) for middle in self.others] + ([] if (self.ring is None) else [(self.ring, 14)])
        for middle, half in middles:
            pixels[:, max(0, (middle - half) - x):max(0, (middle + half + 1) - x), :3] = self.color
        pixels[:, :self.FADE] = 0
        pixels[:, width - self.FADE:] = 0
        return pixels


@pytest.fixture
def bubbles(mouse, monkeypatch):
    ClientSize(monkeypatch, 1920, 1080)
    (switch,) = CharacterBubbles.All()
    switch.fakeBar = FakeBar(mouse)
    monkeypatch.setattr(CharacterSwitchModule.ScreenSnapshot, "AreaPixels", switch.fakeBar.Pixels)
    return switch


@pytest.mark.parametrize("color", [GOLD_RING, PURPLE_RING])
def test_CharacterSwitchClicksTheBubbleNextToTheRing(qolKeys, mouse, bubbles, color):
    bubbles.fakeBar.ring = 830
    bubbles.fakeBar.color = color
    bubbles.fakeBar.others = [606, 881, 1254]
    bubbles.Keys()["o"]()
    bubbles.Keys()["u"]()
    assert mouse.clicks == [("left", 938, 67, 0), ("left", 722, 67, 0)]
    assert mouse.moves == [(5, 7, 0), (5, 7, 0)]


# The next bubble is half cut off or hidden there: a click beyond the bar would hit Character Guide.
@pytest.mark.parametrize(("ring", "key", "draggedBy", "expected"), [
    (1370, "o", -432, 1370 - 432 + 108),
    (1466, "o", -432, 1466 - 432 + 108),
    # 12 px of the ring show at either end
    (1468, "o", -432, 1468 - 432 + 108),
    (426, "u", 432, 426 + 432 - 108),
    (505, "u", 432, 505 + 432 - 108),
])
def test_CharacterSwitchDragsTheBarAtItsEnds(qolKeys, mouse, bubbles, ring, key, draggedBy, expected):
    bubbles.fakeBar.ring = ring
    bubbles.fakeBar.draggedBy = draggedBy
    bubbles.Keys()[key]()
    ((_, x, y, _),) = mouse.clicks
    assert (x, y) == (pytest.approx(expected, abs=2), 67)
    assert mouse.moves[-1] == (5, 7, 0)
    dragged = mouse.moves[-2][0] - mouse.downs[0]
    assert dragged == pytest.approx(draggedBy)


def test_CharacterSwitchStopsAtTheLastCharacter(qolKeys, mouse, bubbles):
    bubbles.fakeBar.ring = 1420
    bubbles.Keys()["o"]()
    assert mouse.clicks == []
    assert mouse.moves[-1] == (5, 7, 0)


# Measured on a 1920x1200 capture: everything up here moves down 12 px.
def test_CharacterScreenAt16To10(monkeypatch):
    ClientSize(monkeypatch, 1920, 1200)
    assert DetailsMenus.CHARACTER_INFORMATION_CLICK.GetCoords() == pytest.approx([255, 634], abs=2)
    assert CharacterBubbles.SLOT_2.GetCoords() == pytest.approx([606, 79], abs=2)
    assert CharacterBubbles.E_HINT.GetCoords() == pytest.approx([1505, 79], abs=2)


# The neighbour of a ring cut off at one end is inside the bar on the other side.
@pytest.mark.parametrize(("ring", "key", "expected"), [(1468, "u", 1360), (426, "o", 534)])
def test_CharacterSwitchClicksNextToACutOffRing(qolKeys, mouse, bubbles, ring, key, expected):
    bubbles.fakeBar.ring = ring
    bubbles.Keys()[key]()
    ((_, x, y, _),) = mouse.clicks
    assert (x, y) == (pytest.approx(expected, abs=2), 67)
    assert mouse.downs == []


# Pixels of the ring's color near an end, too few for a ring: 5 px or less each.
@pytest.mark.parametrize("others", [[], [1454], [1463], [1467], [427], [431], [440, 1440, 1450, 1460]])
@pytest.mark.parametrize("key", ["o", "u"])
def test_CharacterSwitchDoesNothingWhenTheRingIsHidden(qolKeys, mouse, bubbles, others, key):
    bubbles.fakeBar.ring = None
    bubbles.fakeBar.others = others
    bubbles.Keys()[key]()
    assert (mouse.clicks, mouse.moves) == ([], [])


def test_LevelUpKeysDiscardAndLock(qolKeys):
    (keys,) = LevelUpScreen.All()
    assert keys.buttons == {"y": LevelUpScreen.DISCARD_ICON, "h": LevelUpScreen.LOCK_ICON}
    assert (HintAt(keys, "y"), HintAt(keys, "h")) == (LevelUpScreen.DISCARD_HINT, LevelUpScreen.LOCK_HINT)
    assert keys.marker is LevelUpScreen.MARKER


# Middle of the lock, measured on captures: it moves by half of what the middle of the screen moves.
@pytest.mark.parametrize(("size", "lock", "trash"), [
    ((3440, 1440), (602, 554), (602, 637)),
    ((2560, 1440), (382, 554), (382, 637)),
    ((1920, 1080), (287, 415), (287, 477)),
    ((1920, 1200), (287, 475), (287, 537)),
])
def test_LevelUpIconsAtEverySize(monkeypatch, size, lock, trash):
    ClientSize(monkeypatch, *size)
    assert LevelUpScreen.LOCK_ICON.GetCoords() == pytest.approx(lock, abs=2)
    assert LevelUpScreen.DISCARD_ICON.GetCoords() == pytest.approx(trash, abs=2)


# Measured on a 1920x1200 capture: the top moves down 12 px, the bottom 108.
def test_RelicScreensAt16To10(monkeypatch):
    ClientSize(monkeypatch, 1920, 1200)
    assert RelicScreen.LOCK_ICON.GetCoords() == pytest.approx([1862, 214], abs=2)
    assert RelicScreen.ACTION_BUTTON.GetCoords() == pytest.approx([1788, 1099], abs=2)
    assert EnhanceScreen.BUTTON.GetCoords() == pytest.approx([1686, 1100], abs=2)
    assert DetailsMenus.RELIC_REROLL_CLICK.GetCoords() == pytest.approx([142, 353], abs=2)


def test_EnhanceKeyClicksTheButton(qolKeys):
    (keys,) = EnhanceScreen.All()
    assert keys.buttons == {"p": EnhanceScreen.BUTTON}
    assert keys.marker is EnhanceScreen.MARKER


def test_RelicScreenIconsAndActionButton(qolKeys):
    icons, action = RelicScreen.All()
    assert icons.buttons == {"y": RelicScreen.DISCARD_ICON, "h": RelicScreen.LOCK_ICON}
    assert (HintAt(icons, "y"), HintAt(icons, "h")) == (RelicScreen.DISCARD_HINT, RelicScreen.LOCK_HINT)
    assert all(hint["style"] is KeyCaps.DARK for hint in icons.Hints())
    assert action.buttons == {"p": RelicScreen.ACTION_BUTTON}
    assert HintAt(action, "p") is RelicScreen.ACTION_HINT
    assert icons.marker is action.marker is RelicScreen.MARKER


def test_SalvageScreenWalksTheListAndActsOnTheCard(qolKeys):
    grid, keys = SalvageScreen.All()
    assert sorted(grid.Keys()) == ["i", "j", "k", "l"]
    assert Labels(grid.Hints()[0]) == [["I"], ["J", "K", "L"]]
    assert grid.marker is SalvageScreen.SCREEN_MARKER
    assert keys.buttons == {"y": SalvageScreen.DISCARD_ICON, "h": SalvageScreen.LOCK_ICON}
    assert (HintAt(keys, "y"), HintAt(keys, "h")) == (SalvageScreen.DISCARD_HINT, SalvageScreen.LOCK_HINT)
    assert isinstance(keys.marker, AllMarkers)
    assert keys.marker.markers == (SalvageScreen.SCREEN_MARKER, SalvageScreen.CARD_MARKER)


def ClientSize(monkeypatch, width: int, height: int) -> None:
    monkeypatch.setattr(LibScreen, "_GameWinTitle", lambda: "ahk_pid 1")
    monkeypatch.setattr(LibScreen, "WinGetClientPos", lambda title: (0, 0, width, height))


@pytest.fixture
def salvageGrid(qolKeys, monkeypatch):
    ClientSize(monkeypatch, 2560, 1080)
    grid, _ = SalvageScreen.All()
    return grid


@pytest.mark.parametrize(("options", "lastY", "rows"), [(False, 759, 4), (True, 313 + (2 * 148.66666666666666), 3)])
def test_SalvageGridLosesItsLastRowUnderTheOptionsBar(salvageGrid, monkeypatch, options, lastY, rows):
    Shown(monkeypatch, SalvageScreen.OPTIONS_MARKER, options)
    layout = salvageGrid.Layout()
    assert (layout["columns"], layout["rows"]) == (15, rows)
    assert layout["last"] == [2325, pytest.approx(lastY)]


# Middle of the first tile and of the last one in the 4th row; 1080, 1200 and 1440 high measured on captures.
@pytest.mark.parametrize(("size", "columns", "rowsWithOptions", "first", "last"), [
    ((2560, 1080), 15, 3, (578, 313), (2325, 759)),
    ((3440, 1440), 16, 3, (771, 417), (3267, 1012)),
    ((1920, 1080), 10, 3, (578, 313), (1701, 759)),
    ((2560, 1440), 10, 3, (771, 417), (2269, 1012)),
    ((1920, 1200), 10, 4, (578, 325), (1701, 771)),
    ((2560, 1600), 10, 4, (771, 433), (2269, 1028)),
    ((3840, 2160), 10, 3, (1156, 626), (3404, 1518)),
])
def test_SalvageGridFitsEverySize(salvageGrid, monkeypatch, size, columns, rowsWithOptions, first, last):
    ClientSize(monkeypatch, *size)
    Shown(monkeypatch, SalvageScreen.OPTIONS_MARKER, False)
    layout = salvageGrid.Layout()
    assert (layout["columns"], layout["rows"]) == (columns, 4)
    assert layout["first"] == pytest.approx(first, abs=2)
    assert layout["last"] == pytest.approx(last, abs=2)
    Shown(monkeypatch, SalvageScreen.OPTIONS_MARKER, True)
    assert salvageGrid.Layout()["rows"] == rowsWithOptions


# Text and icons measured on a 1920x1200 capture: the top moves down 12 px, the bottom 108.
def test_SalvageScreenAt16To10(monkeypatch):
    ClientSize(monkeypatch, 1920, 1200)
    assert SalvageScreen.TITLE_ICON.GetCoords() == pytest.approx([62, 93], abs=2)
    assert SalvageScreen.SMART_DISCARD.GetCoords() == pytest.approx([640, 1076], abs=2)
    assert SalvageScreen.LOCK_ICON.GetCoords() == pytest.approx([438, 280], abs=2)
    assert SalvageScreen.DISCARD_ICON.GetCoords() == pytest.approx([438, 338], abs=2)
    assert SalvageScreen.WASD_AT.GetCoords()[1] == 1092


def test_SalvageGridStartsOnTheFirstTileWhileNothingIsSelected(salvageGrid, mouse, monkeypatch):
    Shown(monkeypatch, SalvageScreen.CARD_MARKER, False)
    salvageGrid.Keys()["l"]()
    salvageGrid.Keys()["k"]()
    assert mouse.clicks == [("left", 578, 313, 0), ("left", 578, 313, 0)]


def test_SalvageGridStepsFromTheSelectedTile(salvageGrid, mouse, monkeypatch):
    Shown(monkeypatch, SalvageScreen.CARD_MARKER, True)
    Shown(monkeypatch, SalvageScreen.OPTIONS_MARKER, False)
    monkeypatch.setattr(ItemGridModule, "MouseGetPos", lambda: (578, 313))
    salvageGrid.Keys()["l"]()
    salvageGrid.Keys()["l"]()
    assert mouse.clicks == [("left", 578, 313, 0), ("left", 703, 313, 0)]
