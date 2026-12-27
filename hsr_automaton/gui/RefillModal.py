from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import ActivateGame
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.screen.ImageLoader import ImageLoader
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.utils.power.RefillPlan import FUEL_POWER, POWER_CAP, RefillBudget
from hsr_automaton.utils.power.Replenish import Replenish
from yorha import TargetError


def AskRefill(roundPower) -> bool:
    """False when the user backed out (the picker shows again). `roundPower` rounds a target
    changed in the window to whole attempts."""
    gameState = State.GetInstance()
    target = int(gameState.GetTrailblazePower())
    detected = gameState.GetOcrTrailblazePower()
    if (detected is not None) and (target <= detected):
        return True

    if gameState.GetOwnedFuel() is None:
        gameState.SetOwnedFuel(_ReadFuel(gameState.GetReservedPower()))
    reply = GuiBridge.RequestWhileShown("show_refill", {
        "title": Locale.Get("gui.refill.title"),
        "subtitle": StageLine(),
        "energyLabel": Locale.Get("gui.refill.power"),
        "energyIcon": ImageLoader.Get("refill/TrailblazePower.png"),
        "onHand": detected,
        "onHandMax": max(POWER_CAP, detected or 0),
        "target": target,
        "targetMax": StageDatabase.GetInstance().GetEnergyRange(gameState.GetStageTypeID())[1],
        # one attempt, so a target the reserve cannot cover can be lowered in small steps
        "runCost": StageDatabase.GetInstance().GetEnergyStepByType(gameState.GetStageTypeID()),
        "wholeRuns": 1,
        # in spending order
        "items": [
            {"key": "reserved", "label": Locale.Get("gui.refill.reserved"), "unit": 1,
             "owned": gameState.GetReservedPower(), "icon": ImageLoader.Get("refill/ReservedTrailblazePower.png")},
            {"key": "fuel", "label": Locale.Get("gui.refill.fuel"), "unit": FUEL_POWER,
             "owned": gameState.GetOwnedFuel(), "icon": ImageLoader.Get("refill/Fuel.png")},
        ],
        "strings": GuiBridge.Strings(),
    })
    if (reply == "") or (int(reply.get("ok", 0)) == 0):
        return False

    amounts = reply.get("amounts", {})
    budget = RefillBudget(amounts.get("reserved", 0), amounts.get("fuel", 0))
    chosen = int(reply.get("target", target))
    owned = gameState.GetReservedPower()
    if (budget.fuel > 0) and (owned is not None) and (budget.reserved < min(owned, chosen - int(reply.get("onHand", 0)))):
        # the game takes no Fuel before the reserve is used up
        GuiBridge.Alert(Locale.Get("gui.refill.reserve_first"), Locale.Get("gui.refill.title"))
        return AskRefill(roundPower)

    gameState.SetRefillBudget(budget)
    if chosen != target:
        rounded = roundPower(chosen)
        Logger.Log(f"Refill target changed from {target} to {chosen}: the run spends {rounded}", LogLevel.INFO)
        gameState.SetTrailblazePower(rounded)
    return True


# The guide is still open behind the picker
def _ReadFuel(reserved):
    try:
        ActivateGame()
    except TargetError:
        return None
    return Replenish.ReadFuel(reserved)


def StageLine() -> str:
    gameState = State.GetInstance()
    typeID = gameState.GetStageTypeID()
    stageName = StageDatabase.GetInstance().GetNameByID(typeID, gameState.GetStageID())
    return f"{stageName}, {StageTypeDatabase.GetInstance().GetNameByID(typeID)}"
