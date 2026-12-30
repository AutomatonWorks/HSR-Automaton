"""The guide's tabs and options are clicked once, also when their highlight takes a while to change."""

from threading import Timer
from types import SimpleNamespace

import numpy as np
import pytest

from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.ui_navigation import Guide as GuideModule
from hsr_automaton.ui_navigation import ListScroll as ListScrollModule
from hsr_automaton.ui_navigation.building_target.BuildingTarget import BuildingTarget
from hsr_automaton.ui_navigation.Guide import Guide

SLOWEST_HIGHLIGHT_S = 0.55


class _Guide:
    def __init__(self, show):
        self.clicks = 0
        self.onClick = lambda: None
        self.picture = np.zeros((1440, 3440, 4), dtype=np.uint8)
        show(self.picture)

    def Paint(self, x, y, colour):
        value = int(colour, 16)
        self.picture[y, x, :3] = (value & 255, (value >> 8) & 255, value >> 16)

    def Highlight(self, tab):
        self.Paint(*Guide._SelectedTab(tab).GetCoords(), "0xE1E1E1")

    def SelectOnly(self, tab):
        for other in (GuideTab.DAILY_TRAINING, GuideTab.SURVIVAL_INDEX, GuideTab.COSMIC_STRIFE):
            self.Paint(*Guide._SelectedTab(other).GetCoords(), "0x000000")
        self.Highlight(tab)

    def Click(self, *_args, **_kwargs):
        self.clicks += 1
        Timer(SLOWEST_HIGHLIGHT_S, self.onClick).start()


@pytest.fixture
def guide(gameScreen, monkeypatch):
    fake = _Guide(gameScreen)
    monkeypatch.setattr("automaton_commons.LibCommon.Click", fake.Click)
    monkeypatch.setattr(Guide, "Open", classmethod(lambda cls: None))
    return fake


def test_AnOptionIsClickedOnce(guide):
    x, y = Guide.SI_OPTION.Get().GetTopLeftCoords()
    guide.onClick = lambda: guide.Paint(x + 30, y + 30, Guide.BUILD_TARGET_COLOR)
    Guide.ClickOnStageType(SurvivalIndexOption.BUILD_TARGET)
    assert guide.clicks == 1


def _PaintOption(guide, place):
    x, y = Guide.SI_OPTION.Get().GetTopLeftCoords()
    guide.Paint(x + 30, y + 30 + ((place - 1) * Offset.GUIDE_OPTION.Get()), "0xC1AD7D")


@pytest.mark.parametrize("option", [
    SurvivalIndexOption.ORNAMENT_EXTRACTION, SurvivalIndexOption.CALYX_GOLD, SurvivalIndexOption.STAGNANT_SHADOW])
def test_ASelectedOptionIsNotClicked(guide, option):
    _PaintOption(guide, option)
    Guide.ClickOnStageType(option)
    assert guide.clicks == 0


def test_AnotherSelectedOptionIsLeft(guide):
    _PaintOption(guide, SurvivalIndexOption.CALYX_GOLD)
    guide.onClick = lambda: _PaintOption(guide, SurvivalIndexOption.ORNAMENT_EXTRACTION)
    Guide.ClickOnStageType(SurvivalIndexOption.ORNAMENT_EXTRACTION)
    assert guide.clicks == 1


def test_AHighlightOnTwoOptionsIsNotBelieved(guide):
    _PaintOption(guide, SurvivalIndexOption.ORNAMENT_EXTRACTION)
    _PaintOption(guide, SurvivalIndexOption.CALYX_GOLD)
    Guide.ClickOnStageType(SurvivalIndexOption.ORNAMENT_EXTRACTION)
    assert guide.clicks == 1


# The player's own guide: Echo of War selected, its options scrolled
@pytest.mark.parametrize("optionNotches", [0, 8])
@pytest.mark.parametrize("option", [SurvivalIndexOption.CALYX_GOLD, SurvivalIndexOption.CAVERN_OF_CORROSION])
def test_ScrolledOptionsAreCountedFromTheirTop(guide, monkeypatch, option, optionNotches):
    left = [optionNotches]

    def Wheel(direction, notches):
        left[0] = max(left[0] + (notches if (direction == "WheelDown") else -notches), 0)

    def Click(*_args, **_kwargs):
        guide.clicks += 1
        assert left[0] == (4 if (option == SurvivalIndexOption.CAVERN_OF_CORROSION) else 0)
        _PaintOption(guide, min(option, SurvivalIndexOption.STAGNANT_SHADOW))

    monkeypatch.setattr(GuideModule, "MouseMove", lambda *args: None)
    monkeypatch.setattr(GuideModule, "MouseWheel", Wheel)
    monkeypatch.setattr(GuideModule, "Sleep", lambda ms: None)
    monkeypatch.setattr("automaton_commons.LibCommon.Click", Click)
    monkeypatch.setattr(Guide, "isScrolled", True)
    Guide.ClickOnStageType(option)
    assert guide.clicks == 1


# The first look costs nothing extra when the stages are at their top, which they mostly are
@pytest.mark.parametrize(("isScrolled", "startNotches", "scrollsToTop"), [
    (True, 0, 0), (True, 44, 1), (False, 0, 0)])
def test_TheStagesAreOnlyScrolledToTheTopWhenTheWantedOneIsMissing(stageDB, guide, monkeypatch, isScrolled, startNotches,
                                                                  scrollsToTop):
    left = [startNotches]
    tops = []
    line = SimpleNamespace(x=0, y=600, w=1, h=1)
    wantedNotches = 5

    def Wheel(direction, notches):
        left[0] = max(left[0] + (notches if (direction == "WheelDown") else -notches), 0)
        guide.picture[400:1100, 1600:2000] = 5 * left[0]

    def ToTop(*args):
        tops.append(args)
        ListScrollModule.ScrollToTop(*args)

    for module in (GuideModule, ListScrollModule):
        monkeypatch.setattr(module, "MouseMove", lambda *args: None)
        monkeypatch.setattr(module, "MouseWheel", Wheel)
        monkeypatch.setattr(module, "Sleep", lambda ms: None)
    monkeypatch.setattr(GuideModule, "ScrollToTop", ToTop)
    monkeypatch.setattr(Guide, "ScrollStageList", classmethod(lambda cls, *args: Wheel("WheelDown", wantedNotches)))
    monkeypatch.setattr(Guide, "_RetryLocateRow",
                        classmethod(lambda cls, *args: line if (left[0] == wantedNotches) else False))
    monkeypatch.setattr(Guide, "LocateEnterButton", classmethod(lambda cls, y: line))
    monkeypatch.setattr(Guide, "isScrolled", isScrolled)
    Guide.LocateStageButtons(StageType.CALYX_GOLD, 1)
    assert (left[0], len(tops), Guide.isScrolled) == (wantedNotches, scrollsToTop, False)


def test_ASelectedTabIsNotClicked(guide):
    guide.Highlight(GuideTab.SURVIVAL_INDEX)
    Guide.OpenOnTab(GuideTab.SURVIVAL_INDEX)
    assert guide.clicks == 0


@pytest.mark.parametrize(("openedOn", "clicks"), [
    (GuideTab.SURVIVAL_INDEX, 0), (GuideTab.DAILY_TRAINING, 1), (GuideTab.COSMIC_STRIFE, 1)])
def test_AnOpeningGuideIsJudgedOnceItsTabsDiffer(guide, openedOn, clicks):
    guide.Highlight(GuideTab.DAILY_TRAINING)
    guide.Highlight(GuideTab.SURVIVAL_INDEX)
    guide.onClick = lambda: guide.SelectOnly(GuideTab.SURVIVAL_INDEX)
    Timer(0.3, guide.SelectOnly, (openedOn,)).start()
    Guide.OpenOnTab(GuideTab.SURVIVAL_INDEX)
    assert guide.clicks == clicks


def test_AnotherTabIsClickedInAnOpenGuide(guide):
    guide.Highlight(GuideTab.DAILY_TRAINING)
    guide.onClick = lambda: guide.SelectOnly(GuideTab.SURVIVAL_INDEX)
    Guide.OpenOnTab(GuideTab.SURVIVAL_INDEX)
    assert guide.clicks == 1


@pytest.mark.parametrize("tab", [GuideTab.DAILY_TRAINING, GuideTab.SURVIVAL_INDEX])
def test_AClickLostWhileTheGuideOpensIsRepeated(guide, tab):
    guide.Highlight(GuideTab.DAILY_TRAINING)
    guide.Highlight(GuideTab.SURVIVAL_INDEX)

    def AfterClick():
        guide.SelectOnly(GuideTab.COSMIC_STRIFE if (guide.clicks == 1) else tab)

    guide.onClick = AfterClick
    Guide.ClickOnTab(tab)
    assert guide.clicks == 2


def test_WithoutABuildingTargetOnlyTheTabIsClicked(guide):
    guide.Paint(*BuildingTarget.NOT_SELECTED.Get().GetCoords(), "0xA6A6A6")
    guide.onClick = lambda: guide.Highlight(GuideTab.SURVIVAL_INDEX)
    BuildingTarget.Deselect()
    assert guide.clicks == 1


# the button's pixel in captures with a character set
@pytest.mark.parametrize("portrait", ["0x302A31", "0x27322F", "0xD1DCF8", "0x95A0EE"])
def test_ACharacterOnTheButtonIsABuildingTarget(guide, portrait):
    guide.Paint(*BuildingTarget.NOT_SELECTED.Get().GetCoords(), portrait)
    assert BuildingTarget.IsSelected()
