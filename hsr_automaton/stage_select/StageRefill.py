import re

from automaton_commons.i18n.Locale import Locale
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.stage_select.StageLoadout import StageLoadout
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.types.State import State
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from hsr_automaton.utils.power.RefillPlan import RefillBudget
from hsr_automaton.utils.reporting.Report import GlobalReport
from yorha import Sleep

# =======================================
# The game's Quick Trailblaze Power Refill, kept inside the budget of the refill window
# =======================================


class StageRefill(StageLoadout):
    COST_READS = 4

    # The reserve before the refill of the running fight and what that takes: (reserve, (reserve, Fuel))
    _fightRefill = None

    # Inside the frame above Challenge: "power reserve Fuel", each behind its icon
    COST_LINE = PixelDef("", Position.R, AspectRatio.U, "StageRefill.COST_LINE", {
        Resolution.FHD: [1630, 898, 2485, 936, Offset.NONE],
        Resolution.QHD: [2200, 1197, 3340, 1248, Offset.NONE],
    })

    # Ornament Extraction: "Immersifiers power reserve Fuel" in a narrower frame, whose edges must stay out
    COST_LINE_ORNAMENT = PixelDef("", Position.R, AspectRatio.U, "StageRefill.COST_LINE_ORNAMENT", {
        Resolution.FHD: [2080, 903, 2508, 937, Offset.NONE],
        Resolution.QHD: [2800, 1204, 3370, 1250, Offset.NONE],
    })

    # The end of "Quick Trailblaze Power Refill", where it stands without a slider
    REFILL_LABEL = PixelDef("", Position.R, AspectRatio.U, "StageRefill.REFILL_LABEL", {
        Resolution.FHD: [2301, 903, 2446, 933, Offset.NONE],
        Resolution.QHD: [3094, 1205, 3288, 1245, Offset.NONE],
    })

    # The most attempts up to wanted whose refill the budget covers, coveredAttempts when it helps with none
    @classmethod
    def RefillAttempts(cls, typeID, wantedAttempts, coveredAttempts) -> int:
        budget = State.GetInstance().GetRefillBudget()
        if budget.IsEmpty() or (wantedAttempts <= coveredAttempts):
            return coveredAttempts
        power, reserved = PowerCheck.ReadPowerBar()
        if (power is None) or (reserved is None):
            Logger.Log(f"No refill: power {power}, reserve {reserved}", LogLevel.ERROR)
            GlobalReport.AddItem("error", Locale.Get("stage_select.reserve_unread"))
            return coveredAttempts
        for attempts in range(wantedAttempts, coveredAttempts, -1):
            if budget.Covers(*RefillBudget.GameTakes(cls._MissingPower(typeID, attempts, power), reserved)):
                return attempts
        Logger.Log(f"No refill: {budget} does not cover another attempt", LogLevel.WARN)
        return coveredAttempts

    # Takes the refill of the attempts that are set out of the budget, once the game shows exactly that. Challenge spends it.
    @classmethod
    def TakeRefill(cls, typeID, attempts, hasSlider=True) -> None:
        budget = State.GetInstance().GetRefillBudget()
        shown = takes = power = None
        for _ in range(cls.COST_READS):
            # read again each time: the power grows while the run waits
            power, reserved = PowerCheck.ReadPowerBar()
            shown = cls.ReadCostLine(typeID, attempts, hasSlider)
            if (power is not None) and (reserved is not None):
                takes = RefillBudget.GameTakes(cls._MissingPower(typeID, attempts, power), reserved)
                expected = (cls._PaidByImmersifiers(typeID, attempts), power, *takes)
                if cls._IsSameCost(shown, expected) and budget.Covers(*takes):
                    budget.Take(*takes)
                    GlobalReport.AddRefill(*takes)
                    cls._fightRefill = (reserved, takes)
                    Logger.Log(f"Refill: {takes[0]} reserve and {takes[1]} Fuel, left {budget}", LogLevel.WARN)
                    return
            Sleep(250)
        raise RuntimeError(f"The refill would cost {shown} instead of {(power, takes)}, planned was {budget}.")

    # On the stage screen after a defeat. Only a reserve that is all there again proves that the refill was not kept.
    @classmethod
    def ReturnRefill(cls) -> None:
        if cls._fightRefill is None:
            return
        reservedBefore, (tookReserved, tookFuel) = cls._fightRefill
        cls._fightRefill = None
        reserved = PowerCheck.ReadPowerBar()[1]
        if (tookReserved == 0) or (reserved is None) or (reserved < reservedBefore):
            Logger.Log(f"The refill of the lost fight stays used: reserve {reservedBefore}, now {reserved}", LogLevel.WARN)
            return
        State.GetInstance().GetRefillBudget().Take(-tookReserved, -tookFuel)
        GlobalReport.AddRefill(-tookReserved, -tookFuel)
        Logger.Log(f"The lost fight gave its refill back: {tookReserved} reserve and {tookFuel} Fuel", LogLevel.INFO)

    # The control is raised while the line shows, so "Attempts: 5" stands there too, or the switch's label without a slider
    @classmethod
    def ReadCostLine(cls, typeID, attempts, hasSlider=True):
        wordArea = cls._Layout(typeID).COUNT_AREA if hasSlider else cls.REFILL_LABEL
        wordPattern = (re.escape(Locale.Get("ocr.attempts")) + rf"\W*{attempts}") if hasSlider \
            else (re.escape(Locale.Get("ocr.power_refill")) + r"\W*")
        costArea = cls.COST_LINE_ORNAMENT if (typeID == StageType.ORNAMENT_EXTRACTION) else cls.COST_LINE
        return PowerCheck.ReadIconLine(cls._AreaPixels(costArea), cls._AreaPixels(wordArea, Offset.COST_LINE.Get()),
                                       wordPattern)

    @staticmethod
    def _AreaPixels(areaDef, raisedBy=0):
        area = areaDef.Require()
        left, top = area.GetTopLeftCoords()
        right, bottom = area.GetBottomRightCoords()
        return ScreenSnapshot.AreaPixels(left, top - raisedBy, right - left, bottom - top)

    # What is 0 is left out
    @staticmethod
    def _IsSameCost(shown, expected) -> bool:
        line = [count for count in expected if (count > 0)]
        return shown == (len(line), "".join(map(str, line)))

    @classmethod
    def _PaidByImmersifiers(cls, typeID, attempts) -> int:
        return min(attempts, cls._immersifiers) if (typeID == StageType.ORNAMENT_EXTRACTION) else 0

    @classmethod
    def _MissingPower(cls, typeID, attempts, power) -> int:
        paidAttempts = attempts - cls._PaidByImmersifiers(typeID, attempts)
        return max(0, (paidAttempts * StageDatabase.GetInstance().GetEnergyStepByType(typeID)) - power)
