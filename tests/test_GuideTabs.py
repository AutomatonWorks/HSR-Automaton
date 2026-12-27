"""The guide's tabs and options are clicked once, also when their highlight takes a while to change."""

from threading import Timer

import numpy as np
import pytest

from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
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


def test_ATabIsClickedOnce(guide):
    guide.onClick = lambda: guide.Highlight(GuideTab.SURVIVAL_INDEX)
    Guide.ClickOnTab(GuideTab.SURVIVAL_INDEX)
    assert guide.clicks == 1


def test_AnOptionIsClickedOnce(guide):
    x, y = Guide.SI_OPTION.Get().GetTopLeftCoords()
    guide.onClick = lambda: guide.Paint(x + 30, y + 30, Guide.BUILD_TARGET_COLOR)
    Guide.ClickOnStageType(SurvivalIndexOption.BUILD_TARGET)
    assert guide.clicks == 1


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
