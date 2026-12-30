import re

from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickWhile
from automaton_commons.screen.capture.LibOCR import SCAN_TRANSFORMS, LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from yorha import Sleep, TickCount

# =======================================
# The attempts control of an opened stage: what must be set before pressing Challenge
# =======================================


class StageLoadout:
    # The count is tried at its own size first, the usual sweep is the fallback.
    COUNT_TRANSFORMS = ({"scale": 1},) + SCAN_TRANSFORMS
    COUNT_READS = 4
    SCREEN_TIMEOUT_MS = 10000
    # fewer steps than this are clicked on - and + right away
    SLIDER_MIN_STEPS = 3
    # the control moves when the cost line appears or goes, so clicks can miss it once
    STEP_ROUNDS = 3

    class Attempts:
        # Lit while the count can still grow. One point fits both layouts.
        PLUS = PixelDef("0xF6F6F6", Position.R, AspectRatio.U, "Attempts.PLUS", {
            Resolution.FHD: [2461, 891, Offset.NONE],
            Resolution.QHD: [3308, 1188, Offset.NONE],
        })
        # The same above the cost line, which shows what a quick refill takes
        PLUS_RAISED = PixelDef("0xF6F6F6", Position.R, AspectRatio.U, "Attempts.PLUS_RAISED", {
            Resolution.FHD: [2461, 847, Offset.NONE],
            Resolution.QHD: [3308, 1130, Offset.NONE],
        })

        # Calyx, Stagnant Shadow, Cavern of Corrosion
        class Wide:
            # Lit while the count can still drop, beside the sign itself
            MINUS = PixelDef("0xF6F6F6", Position.R, AspectRatio.U, "Attempts.Wide.MINUS", {
                Resolution.FHD: [1615, 888, Offset.STAGE_PANEL_LEFT],
                Resolution.QHD: [2180, 1184, Offset.STAGE_PANEL_LEFT],
            })
            MINUS_RAISED = PixelDef("0xF6F6F6", Position.R, AspectRatio.U, "Attempts.Wide.MINUS_RAISED", {
                Resolution.FHD: [1615, 844, Offset.STAGE_PANEL_LEFT],
                Resolution.QHD: [2180, 1126, Offset.STAGE_PANEL_LEFT],
            })
            SLIDER_FIRST = PixelDef("", Position.R, AspectRatio.U, "Attempts.Wide.SLIDER_FIRST", {
                Resolution.FHD: [1727, 888, Offset.STAGE_PANEL_LEFT],
                Resolution.QHD: [2330, 1184, Offset.STAGE_PANEL_LEFT],
            })
            SLIDER_LAST = PixelDef("", Position.R, AspectRatio.U, "Attempts.Wide.SLIDER_LAST", {
                Resolution.FHD: [2384, 888, Offset.NONE],
                Resolution.QHD: [3206, 1184, Offset.NONE],
            })
            COUNT_AREA = PixelDef("", Position.R, AspectRatio.U, "Attempts.Wide.COUNT_AREA", {
                Resolution.FHD: [1967, 846, 2162, 878, Offset.STAGE_PANEL_MIDDLE],
                Resolution.QHD: [2650, 1128, 2910, 1170, Offset.STAGE_PANEL_MIDDLE],
            })

        class Ornament:
            # Lit while the count can still drop, beside the sign itself
            MINUS = PixelDef("0xF6F6F6", Position.R, AspectRatio.U, "Attempts.Ornament.MINUS", {
                Resolution.FHD: [2091, 895, Offset.NONE],
                Resolution.QHD: [2815, 1193, Offset.NONE],
            })
            MINUS_RAISED = PixelDef("0xF6F6F6", Position.R, AspectRatio.U, "Attempts.Ornament.MINUS_RAISED", {
                Resolution.FHD: [2091, 851, Offset.NONE],
                Resolution.QHD: [2815, 1135, Offset.NONE],
            })
            SLIDER_FIRST = PixelDef("", Position.R, AspectRatio.U, "Attempts.Ornament.SLIDER_FIRST", {
                Resolution.FHD: [2206, 895, Offset.NONE],
                Resolution.QHD: [2968, 1193, Offset.NONE],
            })
            SLIDER_LAST = PixelDef("", Position.R, AspectRatio.U, "Attempts.Ornament.SLIDER_LAST", {
                Resolution.FHD: [2386, 895, Offset.NONE],
                Resolution.QHD: [3208, 1193, Offset.NONE],
            })
            COUNT_AREA = PixelDef("", Position.R, AspectRatio.U, "Attempts.Ornament.COUNT_AREA", {
                Resolution.FHD: [2215, 853, 2388, 885, Offset.NONE],
                Resolution.QHD: [2980, 1138, 3210, 1180, Offset.NONE],
            })

    class Toggle:
        # The yellow of the "Quick Trailblaze Power Refill" switch while it is on. One point fits both layouts.
        QUICK_REFILL = PixelDef("0xFFC870", Position.R, AspectRatio.U, "Toggle.QUICK_REFILL", {
            Resolution.FHD: [2466, 818, Offset.NONE],
            Resolution.QHD: [3315, 1091, Offset.NONE],
        })
        QUICK_REFILL_RAISED = PixelDef("0xFFC870", Position.R, AspectRatio.U, "Toggle.QUICK_REFILL_RAISED", {
            Resolution.FHD: [2466, 775, Offset.NONE],
            Resolution.QHD: [3315, 1033, Offset.NONE],
        })
        QUICK_REFILL_NO_SLIDER = PixelDef("0xFFC870", Position.R, AspectRatio.U, "Toggle.QUICK_REFILL_NO_SLIDER", {
            Resolution.FHD: [2466, 918, Offset.NONE],
            Resolution.QHD: [3315, 1225, Offset.NONE],
        })
        QUICK_REFILL_NO_SLIDER_RAISED = PixelDef("0xFFC870", Position.R, AspectRatio.U, "Toggle.QUICK_REFILL_NO_SLIDER_RAISED", {
            Resolution.FHD: [2466, 874, Offset.NONE],
            Resolution.QHD: [3315, 1167, Offset.NONE],
        })

    @classmethod
    def _Layout(cls, typeID):
        return cls.Attempts.Ornament if (typeID == StageType.ORNAMENT_EXTRACTION) else cls.Attempts.Wide

    # + is off at the most attempts and - at one, both when only one is possible, so the count decides
    @classmethod
    def RequireStageScreen(cls, typeID) -> None:
        layout = cls._Layout(typeID)
        buttons = (cls.Attempts.PLUS_RAISED, layout.MINUS, layout.MINUS_RAISED)
        start = TickCount()
        # Echo of War was waited for by its weekly attempts
        while (typeID != StageType.ECHO_OF_WAR) and ((TickCount() - start) < cls.SCREEN_TIMEOUT_MS):
            if any(button.Wait(25) for button in buttons) or cls.Attempts.PLUS.Wait(200):
                break
        cls.ReadAttempts(typeID)

    # Off, so a run spends only the power that is there and never a refill.
    @classmethod
    def DisableQuickRefill(cls, hasSlider=True) -> None:
        switch = cls._LitRefillSwitch(hasSlider)
        if switch is None:
            Logger.Log("Quick Trailblaze Power Refill is already off.", LogLevel.DEBUG)
            return
        ClickWhile(switch, switch, 1000)
        Logger.Log("Quick Trailblaze Power Refill was turned off.", LogLevel.INFO)

    # Then the game refills what the attempts lack, so only for attempts inside the refill budget
    @classmethod
    def EnableQuickRefill(cls, typeID, hasSlider=True) -> None:
        if cls._LitRefillSwitch(hasSlider) is not None:
            Logger.Log("Quick Trailblaze Power Refill is already on.", LogLevel.DEBUG)
            return
        if hasSlider:
            Click(cls._At(cls.Toggle.QUICK_REFILL, cls.LocateAttempts(typeID)[1]))
        else:
            Click(cls.Toggle.QUICK_REFILL_NO_SLIDER)
        if cls._LitRefillSwitch(hasSlider) is None:
            raise RuntimeError("Quick Trailblaze Power Refill could not be turned on.")
        Logger.Log("Quick Trailblaze Power Refill was turned on.", LogLevel.INFO)

    @classmethod
    def _LitRefillSwitch(cls, hasSlider=True):
        if hasSlider:
            places = ((cls.Toggle.QUICK_REFILL, 500), (cls.Toggle.QUICK_REFILL_RAISED, 25))
        else:
            places = ((cls.Toggle.QUICK_REFILL_NO_SLIDER, 500), (cls.Toggle.QUICK_REFILL_NO_SLIDER_RAISED, 25))
        for switch, waitMs in places:
            if switch.Wait(waitMs):
                return switch
        return None

    # What the next fight of Ornament Extraction finds, from the last look at the stage or result screen
    _immersifiers = 0

    @classmethod
    def AffordableAttempts(cls, typeID, refillPower=0) -> int:
        power = PowerCheck.ReadPower()
        if power is None:
            raise RuntimeError("The Trailblaze Power could not be read on the stage screen.")
        attempts = (power + refillPower) // StageDatabase.GetInstance().GetEnergyStepByType(typeID)
        # an Immersifier pays for a whole attempt and is spent before any power
        if typeID == StageType.ORNAMENT_EXTRACTION:
            immersifiers = PowerCheck.ReadImmersifiers()
            if immersifiers is None:
                raise RuntimeError("The Immersifiers could not be read on the stage screen.")
            cls._immersifiers = immersifiers
            attempts += immersifiers
        return attempts

    @classmethod
    def SelectAttempts(cls, typeID, neededAttempts) -> None:
        Logger.Log(f"--> SelectAttempts Start ({neededAttempts})", LogLevel.DEBUG)
        layout = cls._Layout(typeID)
        selectedAttempts, raisedBy = cls.LocateAttempts(typeID)

        # 1. one click on the slider instead of up to 23 on +
        if abs(neededAttempts - selectedAttempts) >= cls.SLIDER_MIN_STEPS:
            x, y = cls.SliderPoint(typeID, neededAttempts)
            Click([x, y - raisedBy])
            Sleep(250)
            selectedAttempts, raisedBy = cls.LocateAttempts(typeID)

        # 2. the rest with - and +
        for _ in range(cls.STEP_ROUNDS):
            changeAttemptsBy = neededAttempts - selectedAttempts
            if changeAttemptsBy == 0:
                break
            button = cls._At(cls.Attempts.PLUS if (changeAttemptsBy > 0) else layout.MINUS, raisedBy)
            for _ in range(abs(changeAttemptsBy)):
                Click(button, 100)
            Sleep(250)
            selectedAttempts, raisedBy = cls.LocateAttempts(typeID)

        if selectedAttempts != neededAttempts:
            raise RuntimeError(f"Attempts are at {selectedAttempts} but should be {neededAttempts}")
        Logger.Log(f"Attempts set to {selectedAttempts}", LogLevel.INFO)
        Logger.Log("<-- SelectAttempts End", LogLevel.DEBUG)

    # Where the slider's knob stands at this count
    @classmethod
    def SliderPoint(cls, typeID, attempts) -> list[int]:
        layout = cls._Layout(typeID)
        first = layout.SLIDER_FIRST.Require().GetCoords()
        last = layout.SLIDER_LAST.Require().GetCoords()
        maxAttempts = StageDatabase.GetInstance().GetMaxAttemptsByType(typeID)
        x = first[0] + (((last[0] - first[0]) * (attempts - 1)) / (maxAttempts - 1))
        return [round(x), first[1]]

    @staticmethod
    def _At(button, raisedBy):
        if raisedBy == 0:
            return button
        x, y = button.Require().GetCoords()
        return [x, y - raisedBy]

    @classmethod
    def ReadAttempts(cls, typeID) -> int:
        return cls.LocateAttempts(typeID)[0]

    # How far up the control can stand
    @staticmethod
    def _Raises() -> tuple:
        return 0, Offset.COST_LINE.Get()

    # The count and how far the control is raised
    @classmethod
    def LocateAttempts(cls, typeID) -> tuple[int, int]:
        area = cls._Layout(typeID).COUNT_AREA.Require()
        topLeft = area.GetTopLeftCoords()
        bottomRight = area.GetBottomRightCoords()
        pattern = re.escape(Locale.Get("ocr.attempts")) + r"\W*(\d{1,2})(?!\d)"
        for _ in range(cls.COUNT_READS):
            for raisedBy in cls._Raises():
                result = LibOCR.Scan(topLeft[0], topLeft[1] - raisedBy, bottomRight[0] - topLeft[0],
                                     bottomRight[1] - topLeft[1], pattern, cls.COUNT_TRANSFORMS)
                count = re.search(pattern, result.text) if result else None
                if count:
                    Logger.Log(f"Attempts read: {count.group(1)}, raised by {raisedBy}", LogLevel.VERBOSE)
                    return int(count.group(1)), raisedBy
            Sleep(250)
        raise RuntimeError("The attempts of the stage could not be read.")
