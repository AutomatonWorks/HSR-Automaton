"""The refill window after the stage picker: when it opens, what it is asked with and what its answer does."""

import os

import pytest

from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.gui.menus import StageSelectCore
from automaton_commons.utils.screen import ImageLoader as ImageLoaderModule
from automaton_gui.screens.battery.Refill import RefillGUI
from hsr_automaton import Main
from hsr_automaton.gui import RefillModal, StageSelectLogic
from hsr_automaton.gui.StageSelectLogic import StageSelectHooks
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State


@pytest.fixture
def pick(stageDB, monkeypatch):
    """pick(amount, power, reserved, reply) processes a pick with 226 Fuel; returns its result and the windows it opened."""
    monkeypatch.setattr(State, "_instance", None)
    monkeypatch.setattr(StageSelectCore, "State", State)
    monkeypatch.setattr(StageSelectLogic, "SaveState", lambda: None)
    monkeypatch.setattr(StageSelectLogic, "ShowConfirmMsgBox", lambda: True)
    monkeypatch.setattr(ImageLoaderModule, "IMAGE_DIR", os.path.join(os.path.dirname(Main.__file__), ".img"))

    monkeypatch.setattr(RefillModal, "ActivateGame", lambda: None)

    def Pick(amount, power, reserved, reply="", typeID=StageType.CALYX_GOLD, preview=True, immersifiers=0):
        asked = []
        fuelReads = []

        def Request(kind, data):
            asked.append((kind, data))
            return (reply.pop(0) if isinstance(reply, list) else reply) if (kind == "show_refill") else ""

        monkeypatch.setattr(GuiBridge, "RequestWhileShown", Request)
        monkeypatch.setattr(RefillModal.Replenish, "ReadFuel", lambda reserved: fuelReads.append(len(asked)) or 226)
        State.GetInstance().SetOcrTrailblazePower(power)
        State.GetInstance().SetReservedPower(reserved)
        State.GetInstance().SetOwnedFuel(None)
        State.GetInstance().SetImmersifiers(immersifiers)
        confirmed = StageSelectHooks.ProcessSelection(typeID, 1, amount, preview)
        # once, before the first window, and never without one
        assert fuelReads == ([0] if asked else [])
        return confirmed, asked

    return Pick


def _Answer(reserved, target, fuel=0):
    return {"ok": 1, "onHand": 300, "target": target, "amounts": {"reserved": reserved, "fuel": fuel}}


@pytest.mark.parametrize("amount", [240, 300, 305])
def test_EnoughPowerOpensNoWindow(pick, amount):
    assert pick(amount, 300, 2080) == (True, [])
    assert State.GetInstance().GetRefillBudget().IsEmpty()


def test_AShortPickAsksWithThePowerAndTheReserve(pick):
    confirmed, asked = pick(480, 300, 2080, _Answer(180, 480))
    assert confirmed
    kind, data = asked[0]
    assert kind == "show_refill"
    assert (data["onHand"], data["target"], data["runCost"]) == (300, 480, 10)
    assert [(item["key"], item["unit"], item["owned"]) for item in data["items"]] == [("reserved", 1, 2080), ("fuel", 60, 226)]
    assert os.path.basename(data["energyIcon"]) == "TrailblazePower.png"
    assert [os.path.basename(item["icon"]) for item in data["items"]] == ["ReservedTrailblazePower.png", "Fuel.png"]

    gameState = State.GetInstance()
    assert gameState.GetRefillBudget().reserved == 180
    assert (gameState.GetAttempts(), gameState.GetRuns()) == (48, [240, 240])


ORNAMENT = StageType.ORNAMENT_EXTRACTION


def test_WhatTheImmersifiersCoverOpensNoWindow(pick):
    assert pick(160, 59, 2080, typeID=ORNAMENT, immersifiers=3) == (True, [])
    assert pick(160, 59, 2080, _Answer(101, 160), immersifiers=3)[1] != []


def test_TheWindowSpendsTheImmersifiersBeforeTheReserve(qapp, pick):
    confirmed, asked = pick(240, 59, 2080, {"ok": 1, "onHand": 59, "target": 240,
                                            "amounts": {"immersifiers": 3, "reserved": 61, "fuel": 0}}, ORNAMENT, immersifiers=3)
    assert confirmed
    window = RefillGUI(asked[0][1], lambda result: None)
    assert [spin.value() for spin in window._spins] == [3, 61, 0]
    assert window._okButton.isEnabled()
    assert (State.GetInstance().GetRefillBudget().reserved, State.GetInstance().GetRefillBudget().fuel) == (61, 0)


# 59 power, 3 Immersifiers and a reserve of 10: the rest is Fuel, and the reserve is all used
@pytest.mark.parametrize("immersifiers", [3, None])
def test_FuelBehindTheImmersifiersIsNoReserveLeftOver(pick, immersifiers):
    reply = {"ok": 1, "onHand": 59, "target": 240, "amounts": {"immersifiers": 3, "reserved": 10, "fuel": 1}}
    asked = pick(240, 59, 10, reply, ORNAMENT, immersifiers=immersifiers)[1]
    assert [kind for kind, _ in asked] == ["show_refill"]
    assert asked[0][1]["items"][0]["owned"] == immersifiers


@pytest.mark.parametrize(("typeID", "immersifiers"), [(ORNAMENT, 0), (StageType.CALYX_GOLD, 3)])
def test_NoImmersifiersNoCell(pick, typeID, immersifiers):
    data = pick(480, 300, 2080, _Answer(180, 480), typeID, immersifiers=immersifiers)[1][0][1]
    assert [item["key"] for item in data["items"]] == ["reserved", "fuel"]


def test_AnUnreadPowerOpensTheWindow(pick):
    confirmed, asked = pick(40, None, None, _Answer(0, 40))
    assert confirmed
    assert (asked[0][1]["onHand"], asked[0][1]["items"][0]["owned"]) == (None, None)


def test_ATargetChangedInTheWindowIsRoundedAndSplitAgain(pick):
    assert pick(480, 300, 60, _Answer(60, 365), StageType.CAVERN_OF_CORROSION)[0]
    gameState = State.GetInstance()
    assert (gameState.GetTrailblazePower(), gameState.GetAttempts(), gameState.GetRuns()) == (360, 9, [240, 120])


@pytest.mark.parametrize("power, cap", [(40, 300), (None, 300), (360, 360)])
def test_TheWindowGetsHsrsLimits(pick, power, cap):
    data = pick(480, power, 2080, _Answer(180, 480))[1][0][1]
    assert (data["onHandMax"], data["wholeRuns"]) == (cap, 1)


@pytest.mark.parametrize("typeID, cap", [(StageType.ECHO_OF_WAR, 90), (StageType.CAVERN_OF_CORROSION, 9960)])
def test_TheTargetStopsAtTheTypesMaximum(pick, typeID, cap):
    assert pick(90, 20, 2080, _Answer(70, 90), typeID)[1][0][1]["targetMax"] == cap


def test_FuelFillsWhatTheReserveLeavesOpen(qapp, pick):
    asked = pick(480, 65, 19, _Answer(19, 480, 7))[1]
    window = RefillGUI(asked[0][1], lambda result: None)
    assert [spin.value() for spin in window._spins] == [19, 7]
    assert (State.GetInstance().GetRefillBudget().reserved, State.GetInstance().GetRefillBudget().fuel) == (19, 7)


def test_FuelBeforeTheReserveIsAskedAgain(pick):
    confirmed, asked = pick(480, 300, 60, [_Answer(0, 480, 3), _Answer(60, 480, 2)])
    assert confirmed
    assert [kind for kind, _ in asked] == ["show_refill", "show_alert", "show_refill"]
    assert (State.GetInstance().GetRefillBudget().reserved, State.GetInstance().GetRefillBudget().fuel) == (60, 2)


@pytest.mark.parametrize("reply", ["", {"ok": 0}])
def test_CancelGoesBackToThePickerWithoutABudget(pick, reply):
    assert pick(480, 300, 2080, _Answer(180, 480))[0]
    assert not pick(480, 300, 2080, reply)[0]
    assert State.GetInstance().GetRefillBudget().IsEmpty()


def test_ARemotePickNeverOpensTheWindow(pick):
    assert pick(480, 300, 2080, preview=False) == (True, [])


def test_TheWindowFillsTheGapFromTheReserveInHsrsWords(qapp, pick):
    data = pick(480, 300, 2080, _Answer(180, 480))[1][0][1]
    window = RefillGUI(data, lambda result: None)
    assert [spin.value() for spin in window._spins] == [180, 0]
    assert "Trailblaze Power will be left over" in window._verdict.text()
    assert window._runs.text() == "48 attempts of 10"
    assert window._okButton.isEnabled()
