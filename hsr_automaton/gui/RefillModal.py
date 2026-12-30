from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import ActivateGame
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.screen.ImageLoader import ImageLoader
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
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
    typeID = gameState.GetStageTypeID()
    attemptCost = StageDatabase.GetInstance().GetEnergyStepByType(typeID)
    immersifierPower = StageDatabase.GetInstance().ImmersifiersFor(typeID) * attemptCost
    if (detected is not None) and (target <= (detected + immersifierPower)):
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
        "targetMax": StageDatabase.GetInstance().GetEnergyRange(typeID)[1],
        # one attempt, so a target the reserve cannot cover can be lowered in small steps
        "runCost": attemptCost,
        "wholeRuns": 1,
        # in spending order
        "items": [
            *_ImmersifierItem(typeID, attemptCost),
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
    if gameState.GetImmersifiers() is None:
        immersifierPower = int(amounts.get("immersifiers", 0)) * attemptCost
    missing = chosen - int(reply.get("onHand", 0)) - immersifierPower
    if (budget.fuel > 0) and (owned is not None) and (budget.reserved < min(owned, missing)):
        # the game takes no Fuel before the reserve is used up
        GuiBridge.Alert(Locale.Get("gui.refill.reserve_first"), Locale.Get("gui.refill.title"))
        return AskRefill(roundPower)

    gameState.SetRefillBudget(budget)
    if chosen != target:
        rounded = roundPower(chosen)
        Logger.Log(f"Refill target changed from {target} to {chosen}: the run spends {rounded}", LogLevel.INFO)
        gameState.SetTrailblazePower(rounded)
    return True


# Each pays for a whole attempt, and the game spends them before any power
def _ImmersifierItem(typeID, attemptCost) -> list:
    owned = State.GetInstance().GetImmersifiers()
    if (typeID != StageType.ORNAMENT_EXTRACTION) or (owned == 0):
        return []
    return [{"key": "immersifiers", "label": Locale.Get("gui.refill.immersifiers"), "unit": attemptCost,
             "owned": owned, "icon": ImageLoader.Get("refill/Immersifier.png")}]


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
