import re

from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickWhile
from automaton_commons.screen.capture.LibOCR import SCAN_TRANSFORMS, LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, GetGameClientOrigin, Position, Resolution
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from yorha import Sleep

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

    class Attempts:
        # Lit while the count can still grow. One point fits both layouts.
        PLUS = PixelDef("0xF6F6F6", Position.R, AspectRatio.U, "Attempts.PLUS", {
            Resolution.FHD: [2461, 891, Offset.NONE],
            Resolution.QHD: [3308, 1188, Offset.NONE],
        })

        # Calyx, Stagnant Shadow, Cavern of Corrosion
        class Wide:
            MINUS = PixelDef("", Position.R, AspectRatio.U, "Attempts.Wide.MINUS", {
                Resolution.FHD: [1632, 888, Offset.NONE],
                Resolution.QHD: [2203, 1184, Offset.NONE],
            })
            SLIDER_FIRST = PixelDef("", Position.R, AspectRatio.U, "Attempts.Wide.SLIDER_FIRST", {
                Resolution.FHD: [1727, 888, Offset.NONE],
                Resolution.QHD: [2330, 1184, Offset.NONE],
            })
            SLIDER_LAST = PixelDef("", Position.R, AspectRatio.U, "Attempts.Wide.SLIDER_LAST", {
                Resolution.FHD: [2384, 888, Offset.NONE],
                Resolution.QHD: [3206, 1184, Offset.NONE],
            })
            COUNT_AREA = PixelDef("", Position.R, AspectRatio.U, "Attempts.Wide.COUNT_AREA", {
                Resolution.FHD: [1967, 846, 2162, 878, Offset.NONE],
                Resolution.QHD: [2650, 1128, 2910, 1170, Offset.NONE],
            })

        class Ornament:
            MINUS = PixelDef("", Position.R, AspectRatio.U, "Attempts.Ornament.MINUS", {
                Resolution.FHD: [2110, 895, Offset.NONE],
                Resolution.QHD: [2840, 1193, Offset.NONE],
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
            Resolution.FHD: [2462, 823, Offset.NONE],
            Resolution.QHD: [3310, 1098, Offset.NONE],
        })

    class SaveFile:
        MISSING_AREA = PixelDef("", Position.L, AspectRatio.U, "SaveFile.MISSING_AREA", {
            Resolution.FHD: [120, 555, 502, 592, Offset.NONE],
            Resolution.QHD: [160, 740, 670, 790, Offset.NONE],
        })

    @classmethod
    def _Layout(cls, typeID):
        return cls.Attempts.Ornament if (typeID == StageType.ORNAMENT_EXTRACTION) else cls.Attempts.Wide

    # + is off when only one attempt is possible, so the count decides
    @classmethod
    def RequireStageScreen(cls, typeID) -> None:
        cls.Attempts.PLUS.Wait(cls.SCREEN_TIMEOUT_MS)
        cls.ReadAttempts(typeID)

    @classmethod
    def HasSaveFile(cls) -> bool:
        area = cls.SaveFile.MISSING_AREA.Require()
        origin = GetGameClientOrigin()
        topLeft = area.GetTopLeftCoords()
        bottomRight = area.GetBottomRightCoords()
        return not LibOCR.RetryLocateLine(origin[0] + topLeft[0], origin[1] + topLeft[1], bottomRight[0] - topLeft[0],
                                          bottomRight[1] - topLeft[1], Locale.Get("ocr.no_save_file"), 2)

    # Off, so a run spends only the power that is there and never a refill.
    @classmethod
    def DisableQuickRefill(cls) -> None:
        if not cls.Toggle.QUICK_REFILL.Wait(500):
            Logger.Log("Quick Trailblaze Power Refill is already off.", LogLevel.DEBUG)
            return
        ClickWhile(cls.Toggle.QUICK_REFILL, cls.Toggle.QUICK_REFILL, 1000)
        Logger.Log("Quick Trailblaze Power Refill was turned off.", LogLevel.INFO)

    @classmethod
    def AffordableAttempts(cls, typeID) -> int:
        power = PowerCheck.ReadPower()
        if power is None:
            raise RuntimeError("The Trailblaze Power could not be read on the stage screen.")
        attempts = power // StageDatabase.GetInstance().GetEnergyStepByType(typeID)
        # an Immersifier pays for a whole attempt and is spent before any power
        if typeID == StageType.ORNAMENT_EXTRACTION:
            attempts += PowerCheck.ReadImmersifiers()
        return attempts

    @classmethod
    def SelectAttempts(cls, typeID, neededAttempts) -> None:
        Logger.Log(f"--> SelectAttempts Start ({neededAttempts})", LogLevel.DEBUG)
        layout = cls._Layout(typeID)
        selectedAttempts = cls.ReadAttempts(typeID)

        # 1. one click on the slider instead of up to 23 on +
        if abs(neededAttempts - selectedAttempts) >= cls.SLIDER_MIN_STEPS:
            Click(cls.SliderPoint(typeID, neededAttempts))
            Sleep(250)
            selectedAttempts = cls.ReadAttempts(typeID)

        # 2. the rest with - and +
        changeAttemptsBy = neededAttempts - selectedAttempts
        if changeAttemptsBy != 0:
            for _ in range(abs(changeAttemptsBy)):
                Click(cls.Attempts.PLUS if (changeAttemptsBy > 0) else layout.MINUS, 100)
            Sleep(250)
            selectedAttempts = cls.ReadAttempts(typeID)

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

    @classmethod
    def ReadAttempts(cls, typeID) -> int:
        area = cls._Layout(typeID).COUNT_AREA.Require()
        topLeft = area.GetTopLeftCoords()
        bottomRight = area.GetBottomRightCoords()
        pattern = re.escape(Locale.Get("ocr.attempts")) + r"\W*(\d{1,2})(?!\d)"
        for _ in range(cls.COUNT_READS):
            result = LibOCR.Scan(topLeft[0], topLeft[1], bottomRight[0] - topLeft[0], bottomRight[1] - topLeft[1],
                                 pattern, cls.COUNT_TRANSFORMS)
            count = re.search(pattern, result.text) if result else None
            if count:
                Logger.Log(f"Attempts read: {count.group(1)}", LogLevel.VERBOSE)
                return int(count.group(1))
            Sleep(250)
        raise RuntimeError("The attempts of the stage could not be read.")
