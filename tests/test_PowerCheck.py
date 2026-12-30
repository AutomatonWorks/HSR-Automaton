"""Trailblaze Power is read in the Guide and becomes the amount the stage picker opens with."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from automaton_commons.libs.Ocr import OCR, Line, Rect, Result, Word
from automaton_commons.screen.capture import LibOCR, LibScreen
from automaton_commons.utils.login.LastCounts import LastCounts
from automaton_commons.utils.screen import ImageLoader as ImageLoaderModule
from hsr_automaton.Constants import SurvivalIndexOption
from hsr_automaton.gui.StageSelectLogic import StageSelectHooks
from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.power import PowerCheck as PowerCheckModule
from hsr_automaton.utils.power.PowerCheck import PowerCheck


@pytest.fixture
def readout(host, monkeypatch):
    """readout(read) makes the OCR answer read(options); returns the options it was asked with."""
    area = SimpleNamespace(GetTopLeftCoords=lambda: [2740, 67], GetBottomRightCoords=lambda: [3227, 109])
    monkeypatch.setattr(PowerCheck, "POWER_AREA", SimpleNamespace(Get=lambda: area))
    monkeypatch.setattr(LibOCR, "GetGameClientOrigin", lambda: [0, 0])

    def Show(read):
        optionsSeen = []

        def FromRect(cls, x, y, w, h, options=None):
            optionsSeen.append(options)
            text = read(options)
            return Result([Line(text, [Word(text, Rect(x, y, w, h))])], text)

        monkeypatch.setattr(OCR, "FromRect", classmethod(FromRect))
        return optionsSeen

    return Show


@pytest.mark.parametrize(("text", "power"), [
    ("208/300", 208), ("208 / 300", 208), ("0/300", 0), ("045/300", 45), ("1250/300", 1250),
    ("300/300 + 4/12", 300), ("2080 300/300", 300),
])
def test_TheCurrentPowerIsReadAtItsOwnSizeFirst(readout, text, power):
    optionsSeen = readout(lambda options: text)
    assert PowerCheck.ReadPower() == power
    assert optionsSeen == [{"scale": 1}]


def test_APassWithoutTheSlashGivesWayToOneThatHasIt(readout):
    optionsSeen = readout(lambda options: "208300" if (options["scale"] == 1) else "208/300")
    assert PowerCheck.ReadPower() == 208
    assert optionsSeen == [{"scale": 1}, {"scale": 3}]


@pytest.mark.parametrize("text", ["", "208300", "208", "4/12", "208300 + 4/12", "2080300/300"])
def test_AReadoutWithoutItsFractionIsUnread(readout, text):
    readout(lambda options: text)
    assert PowerCheck.ReadPower() is None


@pytest.mark.parametrize(("text", "immersifiers"), [
    ("86/300 + 4/12", 4), ("26/300 + 0/12", 0), ("300/300 + 12/12", 12), ("208/300", None), ("", None),
])
def test_ZeroImmersifiersAreNotUnread(readout, text, immersifiers):
    readout(lambda options: text)
    assert PowerCheck.ReadImmersifiers() == immersifiers
    counts = LastCounts.Of(0)
    assert (counts["immersifiers"]["count"] if counts else None) == immersifiers


# The picker's start looks at the option that is open: showing none there is no error
@pytest.mark.parametrize(("mustShow", "looks", "errors"), [(False, 1, 0), (True, len(PowerCheck.POWER_TRANSFORMS), 1)])
def test_AQuickLookForImmersifiersIsNoError(readout, monkeypatch, mustShow, looks, errors):
    logged = []
    monkeypatch.setattr(PowerCheckModule.Logger, "Log", lambda text, level=None: logged.append(level))
    optionsSeen = readout(lambda options: "1735 38/300")
    assert PowerCheck.ReadImmersifiers(mustShow) is None
    assert LastCounts.Of(0) == {}
    assert len(optionsSeen) == looks
    assert logged.count(PowerCheckModule.LogLevel.ERROR) == errors


# only some options of the Survival Index show them
@pytest.mark.parametrize(("reads", "isClickLost", "expected", "clicks"), [
    ([0], False, 0, 0), ([None, 3], False, 3, 1), ([None, None], False, None, 1), ([None], True, None, 1),
])
def test_TheGuideOpensOrnamentExtractionForTheImmersifiers(host, monkeypatch, reads, isClickLost, expected, clicks):
    clicked = []

    def Click(option):
        clicked.append(option)
        if isClickLost:
            raise RuntimeError("no highlight")

    monkeypatch.setattr(PowerCheck, "ReadImmersifiers", lambda mustShow=True: reads.pop(0))
    monkeypatch.setattr(Guide, "ClickOnStageType", Click)
    assert Guide.ReadImmersifiers() == expected
    assert clicked == ([SurvivalIndexOption.ORNAMENT_EXTRACTION] * clicks)


@pytest.fixture
def bar(gameScreen, monkeypatch):
    """bar(words, reads): the band reads those (text, x) words, the joined line's passes read the texts in turn.
    Returns the pixels each pass was given."""
    monkeypatch.setattr(PowerCheckModule, "GetGameClientOrigin", lambda: [0, 0])
    monkeypatch.setattr(PowerCheckModule, "ScreenScale", lambda: 1)

    def Show(words, reads):
        # every pixel holds its own x
        pixels = np.zeros((1440, 3440, 4), np.uint8)
        pixels[:, :, 0] = np.arange(3440) % 256
        pixels[:, :, 1] = np.arange(3440) // 256
        gameScreen(pixels)
        line = [Word(text, Rect(left, 75, width, 25)) for text, left, width in words]
        text = " ".join(word.text for word in line)
        monkeypatch.setattr(LibOCR.LibOCR, "Scan", staticmethod(lambda *args: Result([Line(text, line)], text)))
        given = []

        def Recognize(image):
            given.append(image)
            return SimpleNamespace(text=reads[(len(given) - 1) % len(reads)])

        monkeypatch.setattr(OCR, "Recognize", staticmethod(Recognize))
        return given

    return Show


@pytest.mark.parametrize(("words", "reserve", "power"), [
    # Build Target, then an option without the Immersifiers, then a fraction split into words
    ([("10/300", 2868, 98), ("+", 2994, 19), ("0/12", 3124, 66)], (2645, 2749), (2855, 2971)),
    ([("19", 2942, 27), ("10/300", 3092, 98)], (2869, 2973), (3079, 3195)),
    ([("10", 2868, 30), ("/", 2905, 8), ("300", 2920, 46)], (2645, 2749), (2855, 2971)),
])
def test_TheReserveIsJoinedToThePowerWithoutTheIconBetweenThem(bar, words, reserve, power, monkeypatch):
    bar(words, ["19 10/300"])
    given = []
    monkeypatch.setattr(PowerCheck, "_ClearLines", lambda pixels: given.append(pixels) or [pixels])
    assert PowerCheck.ReadPowerBar() == (10, 19)
    row = given[0][0].astype(int)
    assert (row[:, 0] + (256 * row[:, 1])).tolist() == [*range(reserve[0], reserve[1] + 1), *range(power[0], power[1] + 1)]


@pytest.mark.parametrize(("reads", "reserve"), [
    (["19, 208 /300"], 19), (["o, 208/300"], 0), (["l 2081300"], 1),
    (["2080 208/300"], 2080), (["0 208/300"], 0), (["2400 208 / 300"], 2400),
    (["2080 208/300", "2080 208/300", "2030 208/300"], 2080),
    (["2080 208/300", "2030 208/300"], None),
    # nothing, over the cap, a cut off number, another power, both numbers merged
    ([""], None), (["2401 208/300"], None), (["080 208/300"], None), (["2080 203/300"], None), (["2080208/300"], None),
])
def test_AFailedReserveNeverCostsThePower(bar, reads, reserve):
    bar([("208/300", 2851, 115)], reads)
    assert PowerCheck.ReadPowerBar() == (208, reserve)


def test_TheRimOfTheIconIsGoneFromTheClearedLine():
    line = np.full((32, 200, 4), (50, 46, 44, 255), np.uint8)
    line[4:28, 80:95] = line[4:28, 120:135] = 210
    line[4:28, 102:105] = (220, 120, 50, 255)
    clear, twice = PowerCheck._ClearLines(line)
    assert np.flatnonzero((clear[:, :, 0] > 20).any(axis=0)).tolist() == [*range(96, 111), *range(136, 151)]
    assert twice.shape == (48, 2 * (55 + 32), 4)


def test_WithoutThePowerNoReserveIsGuessed(bar):
    given = bar([("2080", 2663, 67), ("208300", 2851, 110)], ["2080 208/300"])
    assert PowerCheck.ReadPowerBar() == (None, None)
    assert given == []


@pytest.fixture
def couponReads(host, monkeypatch):
    """couponReads(usual, full) gives the texts the passes over the usual and the wide area read, in turn."""
    def Show(usual, full=("",)):
        def Scan(x, y, w, h, pattern, transforms):
            texts = full if (x == 2560) else usual
            return SimpleNamespace(text=texts[PowerCheck.COUPON_TRANSFORMS.index(transforms[0]) % len(texts)])

        monkeypatch.setattr(LibOCR.LibOCR, "Scan", staticmethod(Scan))
        monkeypatch.setattr(LibScreen, "_GameWinTitle", lambda: "ahk_pid 1")
        monkeypatch.setattr(LibScreen, "WinGetClientPos", lambda title: (0, 0, 3440, 1440))

    return Show


@pytest.mark.parametrize(("usual", "full", "coupons"), [
    (["204/1000"], [""], 204),
    (["701 / 1000", "", "2701/1000", "701/1001"], [""], 701),
    # a slip in a few passes is outvoted, a tie is not decided
    (["744/1000", "744/1000", "746/1000"], [""], 744),
    (["744/1000", "746/1000"], [""], None),
    (["2201/1000"], ["2201/1000"], None),
    # a full account: its first digit is cut off in the usual area
    (["000/1000"], ["1000/1000", "21000/1000"], 1000),
    (["000/1000"], ["100/1000"], None),
    (["0/1000"], [""], 0),
])
def test_TheCouponReadsVote(couponReads, usual, full, coupons):
    couponReads(usual, full)
    assert PowerCheck.ReadCoupons() == coupons


@pytest.mark.parametrize(("power", "left"), [(None, 2589), (122, 2589), (95, 2606), (5, 2623)])
def test_TheCouponAreaMovesWithThePowersDigits(couponReads, monkeypatch, power, left):
    couponReads(["745/1000"])
    scan = LibOCR.LibOCR.Scan
    seen = set()
    monkeypatch.setattr(LibOCR.LibOCR, "Scan", staticmethod(lambda x, *args: seen.add(x) or scan(x, *args)))
    assert PowerCheck.ReadCoupons(power) == 745
    assert seen == {left}


def test_NoGameWindowIsUnread(host, monkeypatch):
    monkeypatch.setattr(PowerCheck, "POWER_AREA", SimpleNamespace(Get=lambda: False))
    assert PowerCheck.ReadPower() is None


@pytest.mark.parametrize(("size", "corners"), [
    ((3440, 1440), ([2740, 67], [3227, 109])),
    ((2560, 1080), ([2035, 50], [2400, 82])),
    ((2560, 1440), ([1860, 67], [2347, 109])),
    ((1920, 1080), ([1395, 50], [1760, 82])),
])
def test_TheBandKeepsItsDistanceToTheRightEdge(gameScreen, size, corners):
    gameScreen(np.zeros((size[1], size[0], 4), np.uint8))
    area = PowerCheck.POWER_AREA.Get()
    assert (list(area.GetTopLeftCoords()), list(area.GetBottomRightCoords())) == corners


@pytest.fixture
def pickerAmounts(stageDB, monkeypatch):
    """pickerAmounts(power) runs the macro with that reading and closes the picker; returns the amount per stage type."""
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(MacroSuitesModule.Guide, "OpenOnTab", lambda tab: None)
    monkeypatch.setattr(ImageLoaderModule, "IMAGE_DIR", str(Path(MacroSuitesModule.__file__).parents[1] / ".img"))
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: None)

    def OpenWith(power, immersifiers=0):
        amounts = {}

        def Picker():
            for typeID in (StageType.CALYX_GOLD, StageType.ECHO_OF_WAR, StageType.ORNAMENT_EXTRACTION):
                amounts[typeID] = (StageSelectHooks.DefaultAmount(typeID),
                                   stageDB.EnergyTypeJson(typeID)["defaultAmount"])
            return False

        monkeypatch.setattr(MacroSuitesModule.PowerCheck, "ReadPowerBar", lambda: (power, 19))
        monkeypatch.setattr(MacroSuitesModule.Guide, "ReadImmersifiers", lambda: immersifiers)
        monkeypatch.setattr(MacroSuitesModule, "RunStageSelect", Picker)
        MacroSuitesModule.MacroSuites.DoDailiesEnergy()
        return amounts

    return OpenWith


def test_ThePickerOpensWithThePowerAndEchoOfWarKeepsItsWeeklyAttempts(pickerAmounts):
    assert pickerAmounts(208) == {StageType.CALYX_GOLD: (208, 208), StageType.ECHO_OF_WAR: (90, 90),
                                  StageType.ORNAMENT_EXTRACTION: (208, 208)}
    assert State.GetInstance().GetOcrTrailblazePower() == 208
    assert State.GetInstance().GetReservedPower() == 19


@pytest.mark.parametrize(("power", "immersifiers", "amount"), [(59, 3, 179), (0, 2, 80), (59, None, 59), (None, 3, 0)])
def test_OnlyOrnamentExtractionIsSuggestedItsImmersifiers(pickerAmounts, power, immersifiers, amount):
    amounts = pickerAmounts(power, immersifiers)
    assert amounts[StageType.ORNAMENT_EXTRACTION] == (amount, amount)
    assert amounts[StageType.CALYX_GOLD] == (power or 0, power or 0)


def test_ACancelledPickIsNotRaisedByTheImmersifiersAgain(pickerAmounts):
    pickerAmounts(59, 3)
    State.GetInstance().SetTrailblazePower(160)
    assert StageSelectHooks.DefaultAmount(StageType.ORNAMENT_EXTRACTION) == 160


def test_ThePickerNamesTheImmersifiersNextToTheAmount(pickerAmounts, stageDB):
    pickerAmounts(59, 3)
    item = stageDB.EnergyTypeJson(StageType.ORNAMENT_EXTRACTION)["unitItem"]
    assert (item["label"], item["count"]) == ("Immersifiers", 3)
    assert "unitItem" not in stageDB.EnergyTypeJson(StageType.CALYX_GOLD)
    State.GetInstance().SetImmersifiers(None)
    assert "unitItem" not in stageDB.EnergyTypeJson(StageType.ORNAMENT_EXTRACTION)


def test_AnUnreadPowerLeavesTheAmountEmptyInsteadOfTheLastOne(pickerAmounts):
    pickerAmounts(208)
    assert pickerAmounts(None) == {StageType.CALYX_GOLD: (0, 0), StageType.ECHO_OF_WAR: (90, 90),
                                   StageType.ORNAMENT_EXTRACTION: (0, 0)}
    assert State.GetInstance().GetOcrTrailblazePower() is None
