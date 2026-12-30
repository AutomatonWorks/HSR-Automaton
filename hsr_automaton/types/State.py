from automaton_commons.types.StateCore import StateCore
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.utils.power.RefillPlan import RefillBudget


# =========================================================================================
# State: what the next run is set up to do, shared by the stage picker and the macros.
#
# One instance for the whole app (State.GetInstance()). Every field has a getter and a
# setter, Trailblaze Power / attempts / runs also a clearer, and ToString() dumps it all.
# Stage, stage type, energy, runs, OCR energy and interactiveAuto come from StateCore;
# Trailblaze Power and OCR Trailblaze Power are aliases of its energy and OCR energy.
#
#   gameState = State.GetInstance()
#   gameState.SetStageTypeID(StageType.CALYX_GOLD)
#   gameState.SetStageID(3)
#   gameState.SetTrailblazePower(250)
#   gameState.SetAttempts(25)
#   gameState.SetMaxAttempts(24)
#   gameState.SetRuns([240, 10])            # Trailblaze Power each run spends
#
#   for runPower in gameState.GetRuns():
#       attempts = runPower // StageDatabase.GetInstance().GetEnergyStepByType(gameState.GetStageTypeID())
#   gameState.ClearRuns()
#   Logger.Log(gameState.ToString(), LogLevel.DEBUG)
# =========================================================================================
class State(StateCore):
    def __init__(self):
        super().__init__()
        self.attempts = 0
        self.maxAttempts = 0
        self.quickFarm = None
        self.ocrEnergy = None
        self.reservedPower = None
        self.ownedFuel = None
        self.immersifiers = None
        self.refillBudget = RefillBudget()

    # =========
    # Setters
    # =========

    def SetTrailblazePower(self, power) -> None:
        """power: Trailblaze Power to spend"""
        self.SetEnergy(power)

    def SetAttempts(self, count) -> None:
        """count: attempts that Trailblaze Power buys"""
        self.attempts = count
        Logger.Log(f">> STATE - Attempts set to: {self.attempts}", LogLevel.DEBUG)

    def SetMaxAttempts(self, count) -> None:
        """count: most attempts one run takes for the current stage type"""
        self.maxAttempts = count
        Logger.Log(f">> STATE - Max attempts set to: {self.maxAttempts}", LogLevel.DEBUG)

    def SetQuickFarm(self, choice) -> None:
        """choice: the picker's Quick Farm toggle, None when nobody was asked and the week's lock decides"""
        self.quickFarm = choice
        Logger.Log(f">> STATE - Quick Farm set to: {self.quickFarm}", LogLevel.DEBUG)

    def SetOcrTrailblazePower(self, power) -> None:
        """power: int read from the Guide, or None when the OCR failed"""
        self.SetOcrEnergy(power)

    def SetReservedPower(self, power) -> None:
        """power: Reserved Trailblaze Power read from the Guide, or None when unread"""
        self.reservedPower = power
        Logger.Log(f">> STATE - Reserved power set to: {self.reservedPower}", LogLevel.DEBUG)

    def SetOwnedFuel(self, count) -> None:
        """count: Fuel read from the Replenish dialog, or None when unread"""
        self.ownedFuel = count
        Logger.Log(f">> STATE - Fuel set to: {self.ownedFuel}", LogLevel.DEBUG)

    def SetImmersifiers(self, count) -> None:
        """count: Immersifiers read from the Guide, or None when unread"""
        self.immersifiers = count
        Logger.Log(f">> STATE - Immersifiers set to: {self.immersifiers}", LogLevel.DEBUG)

    def SetRefillBudget(self, budget: RefillBudget) -> None:
        self.refillBudget = budget
        Logger.Log(f">> STATE - Refill budget set to: {self.refillBudget}", LogLevel.DEBUG)

    # =========
    # Getters
    # =========

    def GetTrailblazePower(self):
        return self.GetEnergy()

    def GetAttempts(self):
        return self.attempts

    def GetMaxAttempts(self):
        return self.maxAttempts

    def GetQuickFarm(self):
        return self.quickFarm

    def GetOcrTrailblazePower(self):
        return self.GetOcrEnergy()

    def GetReservedPower(self):
        return self.reservedPower

    def GetOwnedFuel(self):
        return self.ownedFuel

    def GetImmersifiers(self):
        return self.immersifiers

    def GetRefillBudget(self) -> RefillBudget:
        return self.refillBudget

    # =========
    # Clearers
    # =========

    def ClearTrailblazePower(self) -> None:
        self.ClearEnergy()

    def ClearAttempts(self) -> None:
        self.attempts = 0
        Logger.Log(">> STATE - Attempts cleared", LogLevel.DEBUG)

    def ToString(self) -> str:
        from hsr_automaton.types.StageDatabase import StageDatabase
        from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase

        stageTypeDB = StageTypeDatabase.GetInstance()
        stageDB = StageDatabase.GetInstance()

        sType = stageTypeDB.GetById(self.stageTypeID)
        stageName = stageDB.GetNameByID(self.stageTypeID, self.stageID)
        return (
            "\n======================================================\n"
            + "The following was selected:\n"
            + "Type:\t\t" + str(sType.name) + " - ID(" + str(sType.id) + ")\n"
            + "Stage:\t\t" + str(stageName) + " - ID(" + str(self.stageID) + ")\n"
            + "Trailblaze Power:\t" + str(self.energy) + "\n"
            + "Attempts:\t" + str(self.attempts) + " (max " + str(self.maxAttempts) + " per run)\n"
            + "Runs:\t\t" + Logger.ArrayToString(self.runs) + "\n"
            + "OCR Power:\t" + str(self.ocrEnergy) + "\n"
            + "Full Auto:\t" + ("True" if self.interactiveAuto else "False") + "\n"
            + "======================================================"
        )
