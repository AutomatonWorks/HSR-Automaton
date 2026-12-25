"""Trailblaze Power is read in the Guide and becomes the amount the stage picker opens with."""

from types import SimpleNamespace

import numpy as np
import pytest

from automaton_commons.libs.Ocr import OCR, Line, Rect, Result, Word
from automaton_commons.screen.capture import LibOCR, LibScreen
from hsr_automaton.gui.StageSelectLogic import StageSelectHooks
from hsr_automaton.suites import MacroSuites as MacroSuitesModule
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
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
    monkeypatch.setattr(MacroSuitesModule.Guide, "Open", lambda: None)
    monkeypatch.setattr(MacroSuitesModule.Guide, "ClickOnTab", lambda tab: None)
    monkeypatch.setattr(MacroSuitesModule, "BackToScreen", lambda *args: None)

    def OpenWith(power):
        amounts = {}

        def Picker():
            for typeID in (StageType.CALYX_GOLD, StageType.ECHO_OF_WAR):
                amounts[typeID] = (StageSelectHooks.DefaultAmount(typeID),
                                   stageDB.EnergyTypeJson(typeID)["defaultAmount"])
            return False

        monkeypatch.setattr(MacroSuitesModule.PowerCheck, "ReadPower", lambda: power)
        monkeypatch.setattr(MacroSuitesModule, "RunStageSelect", Picker)
        MacroSuitesModule.MacroSuites.DoDailiesEnergy()
        return amounts

    return OpenWith


def test_ThePickerOpensWithThePowerAndEchoOfWarKeepsItsWeeklyAttempts(pickerAmounts):
    assert pickerAmounts(208) == {StageType.CALYX_GOLD: (208, 208), StageType.ECHO_OF_WAR: (90, 90)}
    assert State.GetInstance().GetOcrTrailblazePower() == 208


def test_AnUnreadPowerLeavesTheAmountEmptyInsteadOfTheLastOne(pickerAmounts):
    pickerAmounts(208)
    assert pickerAmounts(None) == {StageType.CALYX_GOLD: (0, 0), StageType.ECHO_OF_WAR: (90, 90)}
    assert State.GetInstance().GetOcrTrailblazePower() is None
