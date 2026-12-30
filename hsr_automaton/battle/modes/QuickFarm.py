import re

from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickWhile
from automaton_commons.remote import Uninterruptible
from automaton_commons.screen.capture.LibOCR import LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.LastCounts import LastCounts
from automaton_commons.utils.macros.DryRun import DryRun
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.stage_select.StageLoadout import StageLoadout
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from hsr_automaton.utils.reporting.Report import GlobalReport
from yorha import Checkpoint, Sleep

# =======================================
# Battle mode without a battle: the game's Quick Farm window takes coupons instead of a fight
# =======================================


class QuickFarm(StageLoadout):
    WINDOW_TIMEOUT_MS = 5000
    # 10 attempts took about 5 s
    FARM_TIMEOUT_MS = 60000
    READS = 4

    # The band with the costs, only there before the start
    COST_BAND = PixelDef("0xE8C57F", Position.C, AspectRatio.U, "QuickFarm.COST_BAND", {
        Resolution.FHD: [740, 696, Offset.NONE],
        Resolution.QHD: [1000, 928, Offset.NONE],
    })
    COST_AREA = PixelDef("", Position.C, AspectRatio.U, "QuickFarm.COST_AREA", {
        Resolution.FHD: [1145, 681, 1415, 711, Offset.NONE],
        Resolution.QHD: [1540, 908, 1900, 948, Offset.NONE],
    })
    CONFIRM = PixelDef("", Position.C, AspectRatio.U, "QuickFarm.CONFIRM", {
        Resolution.FHD: [1488, 762, Offset.NONE],
        Resolution.QHD: [1997, 1016, Offset.NONE],
    })
    CANCEL = PixelDef("", Position.C, AspectRatio.U, "QuickFarm.CANCEL", {
        Resolution.FHD: [1071, 762, Offset.NONE],
        Resolution.QHD: [1441, 1016, Offset.NONE],
    })
    # The progress bar once every attempt is done
    RESULT_SCREEN = PixelDef("0x8BCE80", Position.C, AspectRatio.U, "QuickFarm.RESULT_SCREEN", {
        Resolution.FHD: [1790, 338, Offset.NONE],
        Resolution.QHD: [2400, 450, Offset.NONE],
    })
    CLOSE = PixelDef("", Position.C, AspectRatio.U, "QuickFarm.CLOSE", {
        Resolution.FHD: [1072, 815, Offset.NONE],
        Resolution.QHD: [1442, 1087, Offset.NONE],
    })

    class Attempts:
        MINUS = PixelDef("", Position.C, AspectRatio.U, "QuickFarm.Attempts.MINUS", {
            Resolution.FHD: [829, 589, Offset.NONE],
            Resolution.QHD: [1118, 785, Offset.NONE],
        })
        PLUS = PixelDef("", Position.C, AspectRatio.U, "QuickFarm.Attempts.PLUS", {
            Resolution.FHD: [1658, 589, Offset.NONE],
            Resolution.QHD: [2224, 785, Offset.NONE],
        })
        SLIDER_FIRST = PixelDef("", Position.C, AspectRatio.U, "QuickFarm.Attempts.SLIDER_FIRST", {
            Resolution.FHD: [923, 589, Offset.NONE],
            Resolution.QHD: [1244, 785, Offset.NONE],
        })
        SLIDER_LAST = PixelDef("", Position.C, AspectRatio.U, "QuickFarm.Attempts.SLIDER_LAST", {
            Resolution.FHD: [1563, 589, Offset.NONE],
            Resolution.QHD: [2097, 785, Offset.NONE],
        })
        COUNT_AREA = PixelDef("", Position.C, AspectRatio.U, "QuickFarm.Attempts.COUNT_AREA", {
            Resolution.FHD: [1145, 551, 1415, 581, Offset.NONE],
            Resolution.QHD: [1540, 735, 1900, 775, Offset.NONE],
        })

    @classmethod
    def _Layout(cls, typeID):
        return cls.Attempts

    @staticmethod
    def _Raises() -> tuple:
        return (0,)

    # Farms with the coupons the plan allows. openButton is the stage's button in the guide, wantedAttempts None means
    # all the power covers. Returns the attempts farmed and whether nothing is left to fight.
    @classmethod
    def DoQuickFarm(cls, typeID, openButton, plan, wantedAttempts=None) -> tuple[int, bool]:
        Logger.Log(f"--> DoQuickFarm Start ({wantedAttempts}, manual: {plan.isManual})", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("stage_select.step_quick_farm"))
        stageDB = StageDatabase.GetInstance()
        couponStep = stageDB.GetCouponStepByType(typeID)
        farmed = 0
        attemptsLeft = None
        expectedCoupons = None
        if plan.isManual:
            GlobalReport.StartQuickFarm()

        cls._Open(openButton)
        while True:
            Checkpoint()
            coupons, power = cls._ReadAmounts(expectedCoupons)
            if power is not None:
                attemptsLeft = cls._AttemptsLeft(typeID, power, wantedAttempts, farmed)
            if not cls._IsReadable(coupons, power, expectedCoupons):
                Logger.Log(f"Coupons {coupons}, expected {expectedCoupons}, power {power}: stopped.", LogLevel.ERROR)
                GlobalReport.AddItem("error", Locale.Get("stage_select.coupons_unread"))
                break

            GlobalReport.SetCouponsLeft(coupons)
            LastCounts.Record("coupons", coupons)
            attempts = min(attemptsLeft, plan.Attempts(coupons, couponStep), stageDB.UnitsPerRun(typeID))
            if attempts == 0:
                break
            if farmed > 0:
                if Uninterruptible.IsHeld():
                    Logger.Log(f"--- Run time limit reached: stopping after {farmed} attempts", LogLevel.WARN)
                    attemptsLeft = 0
                    break
                cls.LeaveResultScreen()
                cls._Open(openButton)
            cls.SelectAttempts(typeID, attempts)
            cls._RequireCost(typeID, attempts)
            if DryRun.Skip(f"quick farm {attempts} attempts", cls.CONFIRM):
                break
            cls._Farm()
            farmed += attempts
            attemptsLeft -= attempts
            expectedCoupons = coupons - (attempts * couponStep)
            LastCounts.Record("coupons", expectedCoupons)
            GlobalReport.AddQuickFarm(attempts, attempts * couponStep)

        if farmed > 0:
            cls.LeaveResultScreen()
        else:
            cls._Cancel()
        Logger.Log(f"<-- DoQuickFarm End ({farmed} farmed)", LogLevel.DEBUG)
        return farmed, ((farmed > 0) and (attemptsLeft == 0))

    @staticmethod
    def _AttemptsLeft(typeID, power, wantedAttempts, farmed) -> int:
        covered = power // StageDatabase.GetInstance().GetEnergyStepByType(typeID)
        return covered if (wantedAttempts is None) else min(covered, wantedAttempts - farmed)

    # The coupons and the power, which the result shows too. Reads again while one is unread or not the expected one.
    @classmethod
    def _ReadAmounts(cls, expectedCoupons) -> tuple:
        coupons = power = None
        for _ in range(cls.READS):
            power = PowerCheck.ReadPower()
            coupons = PowerCheck.ReadCoupons(power)
            if cls._IsReadable(coupons, power, expectedCoupons):
                break
            Sleep(250)
        return coupons, power

    @staticmethod
    def _IsReadable(coupons, power, expectedCoupons) -> bool:
        isRead = (coupons is not None) and (power is not None)
        return isRead and ((expectedCoupons is None) or (coupons == expectedCoupons))

    @classmethod
    def _Open(cls, openButton) -> None:
        Click(openButton)
        if not cls.COST_BAND.Wait(cls.WINDOW_TIMEOUT_MS):
            raise RuntimeError("The Quick Farm window did not open.")
        # the window fades in
        Sleep(500)

    @classmethod
    def _Farm(cls) -> None:
        Click(cls.CONFIRM)
        if not cls.RESULT_SCREEN.Wait(cls.FARM_TIMEOUT_MS):
            raise RuntimeError("Quick Farm did not finish.")

    @classmethod
    def LeaveResultScreen(cls) -> None:
        ClickWhile(cls.CLOSE, cls.RESULT_SCREEN, 1000, retryMs=1000)
        # the guide fades back in
        Sleep(500)

    @classmethod
    def _Cancel(cls) -> None:
        ClickWhile(cls.CANCEL, cls.COST_BAND, 1000, retryMs=1000)

    # Short of power the game adds the Reserved Trailblaze Power as a third number, without asking
    @classmethod
    def _RequireCost(cls, typeID, attempts) -> None:
        stageDB = StageDatabase.GetInstance()
        expected = [str(attempts * stageDB.GetEnergyStepByType(typeID)),
                    str(attempts * stageDB.GetCouponStepByType(typeID))]
        area = cls.COST_AREA.Require()
        topLeft = area.GetTopLeftCoords()
        bottomRight = area.GetBottomRightCoords()
        pattern = r"(?<!\d)" + expected[0] + r"\D+" + expected[1] + r"(?!\d)"
        text = ""
        for _ in range(cls.READS):
            result = LibOCR.Scan(topLeft[0], topLeft[1], bottomRight[0] - topLeft[0], bottomRight[1] - topLeft[1],
                                 pattern, cls.COUNT_TRANSFORMS)
            text = result.text if result else ""
            if re.findall(r"\d+", text) == expected:
                return
            Sleep(250)
        raise RuntimeError(f"Quick Farm would cost '{text}' instead of {expected[0]} power and {expected[1]} coupons.")
