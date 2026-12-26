"""The building target a run removes is found again by its portrait, and is never swapped for someone else."""

from types import SimpleNamespace

import numpy as np
import pytest

from hsr_automaton.ui_navigation.building_target import BuildingTarget as BuildingTargetModule
from hsr_automaton.ui_navigation.building_target import SavedTarget as SavedTargetModule
from hsr_automaton.ui_navigation.building_target.BuildingTarget import BuildingTarget
from hsr_automaton.ui_navigation.building_target.PortraitSearch import FindDisc, FindPortrait
from hsr_automaton.ui_navigation.building_target.SavedTarget import SavedTarget

COLUMN = 197
PIN = (0x59, 0xC7, 0xFF)


def _Card(seed):
    return np.random.default_rng(seed).integers(0, 256, (78, 110, 3), dtype=np.uint8)


def _List(*cards):
    """A picture of the list with (seed, x, y) cards on it."""
    picture = np.full((884, 795, 3), 220, dtype=np.uint8)
    for seed, x, y in cards:
        picture[y:(y + 78), x:(x + 110)] = _Card(seed)
    return picture


@pytest.fixture
def saves(host, monkeypatch):
    """The clock and the account of the saved file."""
    state = SimpleNamespace(now="20260110120000", account=1, size=[3440, 1440])
    monkeypatch.setattr(SavedTargetModule, "FormatTime", lambda *args: state.now)
    monkeypatch.setattr(SavedTargetModule, "GetGameClientSize", lambda: state.size)
    monkeypatch.setattr(SavedTargetModule.AccountSettings, "GetActive", lambda: state.account)
    monkeypatch.setattr(SavedTargetModule.ServerTime, "NextReset", lambda stamp: "20260111040000")
    monkeypatch.setattr(SavedTarget, "_openAccount", None)
    state.files = lambda: sorted(path.name for path in host.iterdir() if path.name.startswith("BuildingTarget"))
    state.folder = host
    return state


def _AsNewStart():
    SavedTarget._openAccount = None


# ---- the search ----

@pytest.mark.parametrize("x", [23, 23 + COLUMN, 24 + (2 * COLUMN), 21 + (3 * COLUMN)])
def test_APortraitIsFoundInEveryColumn(x):
    picture = _List((1, 23, 100), (2, 23 + COLUMN, 300), (7, x, 611))
    assert FindPortrait(picture, _Card(7), 23, COLUMN) == [x, 611]


def test_APortraitFromAnotherColumnIsFoundInTheFirst():
    assert FindPortrait(_List((7, 23, 50)), _Card(7), 23 + (2 * COLUMN), COLUMN) == [23, 50]


def test_SomeoneElseIsNotAMatch():
    assert FindPortrait(_List((1, 23, 100), (2, 220, 100)), _Card(7), 23, COLUMN) is None


def test_ThePinIsTheDiscAndNotAPixelOfAPortrait():
    picture = _List()
    picture[10, 40] = PIN
    rows, columns = np.ogrid[:884, :795]
    picture[((rows - 200) ** 2 + (columns - 156) ** 2) <= (17 ** 2)] = PIN
    assert FindDisc(picture, "0xFFC759", 40) == [156, 200]
    assert FindDisc(_List(), "0xFFC759", 40) is None


# ---- the file ----

def test_TheSavedTargetComesBackAsItWas(saves):
    SavedTarget(_Card(7), 23, ["Dan Heng", "Dan Hang"]).Save()
    loaded = SavedTarget.Load()
    assert (loaded.portrait == _Card(7)).all()
    assert (loaded.x, loaded.names) == (23, ["Dan Heng", "Dan Hang"])
    assert saves.files() == ["BuildingTarget-1.npz"]


def test_EachAccountHasItsOwn(saves):
    SavedTarget(_Card(7), 23, ["Ellen"]).Save()
    saves.account = 2
    assert SavedTarget.Load() is None
    saves.account = 1
    assert SavedTarget.Load().names == ["Ellen"]


def test_ACutOffRunIsMadeUpForOnTheSameDayOnly(saves):
    SavedTarget(_Card(7), 23, ["Ellen"]).Save()
    _AsNewStart()
    saves.now = "20260111035900"
    assert SavedTarget.Load().names == ["Ellen"]
    saves.now = "20260111040000"
    assert SavedTarget.Load() is None
    assert saves.files() == []


def test_ARunAcrossTheResetKeepsItsTarget(saves):
    SavedTarget(_Card(7), 23, ["Ellen"]).Save()
    saves.now = "20260111041000"
    assert SavedTarget.Load().names == ["Ellen"]


def test_AFileThatCannotBeUsedIsDropped(saves):
    SavedTarget(_Card(7), 23, ["Ellen"]).Save()
    saves.size = [2560, 1440]
    assert SavedTarget.Load() is None
    (saves.folder / "BuildingTarget-1.npz").write_bytes(b"broken")
    assert SavedTarget.Load() is None
    assert saves.files() == []


# ---- the flow ----

@pytest.fixture
def catalog(saves, monkeypatch):
    """The guide and its catalog: `pages` are the scrolled lists, `dialog` what the dialog asks."""
    game = SimpleNamespace(target=None, pages=[_List()], page=0, dialog="", clicks=[], opened=0,
                           ignoredClicks=0)

    def Open(cls):
        game.opened += 1

    def ScrollDown(cls, notches):
        game.page = min(game.page + 1, len(game.pages) - 1)

    def Click(position):
        game.clicks.append(position)
        if position == BuildingTarget.CANCEL.Require().GetCoords():
            game.target = game.dialog

    monkeypatch.setattr("automaton_commons.screen.capture.LibScreen._GameWinTitle", lambda: "ahk_pid 1")
    monkeypatch.setattr("automaton_commons.screen.capture.LibScreen.WinGetClientPos", lambda title: (0, 0, 3440, 1440))
    monkeypatch.setattr(BuildingTargetModule.Guide, "Open", classmethod(Open))
    monkeypatch.setattr(BuildingTargetModule.Guide, "ClickOnTab", classmethod(lambda cls, tab: None))
    monkeypatch.setattr(BuildingTargetModule.Guide, "ScrollDown", classmethod(ScrollDown))
    monkeypatch.setattr(BuildingTargetModule, "Click", Click)
    monkeypatch.setattr(BuildingTargetModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(BuildingTargetModule, "IsInScreen", lambda *args: True)
    monkeypatch.setattr(BuildingTargetModule.LibOCR, "FromArea",
                        lambda area, scale: SimpleNamespace(text=game.dialog))
    monkeypatch.setattr(BuildingTarget, "IsSelected", classmethod(lambda cls: game.target is not None))
    monkeypatch.setattr(BuildingTarget, "_OpenCatalog", classmethod(lambda cls: None))
    monkeypatch.setattr(BuildingTargetModule, "WaitGone", lambda *args: len(game.clicks) > game.ignoredClicks)
    monkeypatch.setattr(BuildingTarget, "_CaptureList", classmethod(lambda cls: game.pages[game.page]))
    return game


def test_TheTargetIsFoundFurtherDownAndSet(catalog, saves):
    SavedTarget(_Card(7), 23, ["Ellen"]).Save()
    catalog.pages = [_List((1, 23, 100)), _List((2, 23, 100)), _List((3, 23, 300), (7, 220, 300))]
    catalog.dialog = "Set Ellen as the build target?"
    BuildingTarget.Restore()
    assert catalog.clicks[0] == [780 + 220 + 55, 341 + 300 + 39]
    assert catalog.target is not None
    assert saves.files() == []


def test_AClickTheCatalogIgnoredIsRepeated(catalog, saves):
    SavedTarget(_Card(7), 23, ["Ellen"]).Save()
    catalog.pages = [_List((7, 23, 300))]
    catalog.dialog = "Set Ellen as the build target?"
    catalog.ignoredClicks = 2
    BuildingTarget.Restore()
    assert catalog.clicks[:3] == [[780 + 23 + 55, 341 + 300 + 39]] * 3
    assert len(catalog.clicks) == 4
    assert catalog.target is not None


def test_ADialogThatNeverOpensIsReported(catalog, saves):
    SavedTarget(_Card(7), 23, ["Ellen"]).Save()
    catalog.pages = [_List((7, 23, 300))]
    catalog.ignoredClicks = 99
    with pytest.raises(RuntimeError, match="did not open"):
        BuildingTarget.Restore()
    assert catalog.target is None
    assert saves.files() == ["BuildingTarget-1.npz"]


def test_AnotherNameInTheDialogIsNeverConfirmed(catalog, saves):
    SavedTarget(_Card(7), 23, ["Ellen"]).Save()
    catalog.pages = [_List((7, 23, 300))]
    catalog.dialog = "Set Robin as the build target?"
    with pytest.raises(RuntimeError, match="Robin"):
        BuildingTarget.Restore()
    assert catalog.target is None
    assert saves.files() == ["BuildingTarget-1.npz"]


def test_AMissingCharacterEndsWithTheListAndKeepsTheFile(catalog, saves):
    SavedTarget(_Card(7), 23, ["Ellen"]).Save()
    catalog.pages = [_List((1, 23, 100)), _List((2, 23, 100))]
    with pytest.raises(RuntimeError, match="Ellen"):
        BuildingTarget.Restore()
    assert catalog.clicks == []
    assert saves.files() == ["BuildingTarget-1.npz"]


def test_ATargetTheUserSetMeanwhileStays(catalog, saves):
    SavedTarget(_Card(7), 23, ["Ellen"]).Save()
    catalog.target = "Robin"
    BuildingTarget.Restore()
    assert (catalog.target, catalog.clicks, saves.files()) == ("Robin", [], [])


def test_WithoutASavedTargetTheGuideStaysClosed(catalog):
    BuildingTarget.Restore()
    assert catalog.opened == 0


@pytest.mark.parametrize(("key", "sentence", "names"), [
    ("ocr.build_target_current", "Current build target set as Ellen", ["Ellen"]),
    ("ocr.build_target_set", "Set Dan Heng Permansor Terrae as the build target?", ["Dan Heng Permansor Terrae"]),
    ("ocr.build_target_set", "Current build target set as Ellen", []),
    ("ocr.build_target_set", "Set  as the build target?", []),
])
def test_TheNameIsReadFromEitherDialog(catalog, key, sentence, names):
    catalog.dialog = sentence
    assert BuildingTarget._ReadNames(key) == names


@pytest.mark.parametrize("misread", [["Eden"], ["Eden", "Ellen"]])
def test_OneRightReadingOnEitherSideIsEnough(catalog, saves, monkeypatch, misread):
    texts = {1.0: "Set Ellen as the build target?"}
    monkeypatch.setattr(BuildingTargetModule.LibOCR, "FromArea", lambda area, scale: SimpleNamespace(
        text=texts.get(scale, "Set Eden as the build target?")))
    SavedTarget(_Card(7), 23, misread).Save()
    catalog.pages = [_List((7, 23, 300))]
    BuildingTarget.Restore()
    assert catalog.target is not None


def test_AnUnreadNameLeavesItToThePortrait(catalog, saves):
    SavedTarget(_Card(7), 23, []).Save()
    catalog.pages = [_List((7, 23, 300))]
    catalog.dialog = "Set Ellen as the build target?"
    BuildingTarget.Restore()
    assert catalog.target is not None
