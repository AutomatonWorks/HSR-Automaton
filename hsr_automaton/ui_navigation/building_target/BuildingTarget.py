import re

from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click
from automaton_commons.screen.capture.LibOCR import DEFAULT_SCALES, LibOCR
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.screen.input.GameInput import MouseMove
from automaton_commons.screen.navigation.ScreenNav import SETTLE_MS, UI_TIMEOUT_MS, IsInScreen, WaitGone
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.Constants import GuideTab
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.building_target.PortraitSearch import Difference, FindDisc, FindPortrait
from hsr_automaton.ui_navigation.building_target.SavedTarget import SavedTarget
from hsr_automaton.ui_navigation.Guide import Guide
from yorha import Sleep


class BuildingTarget:
    NOT_SELECTED = PixelDef("0xA6A6A6", Position.C, AspectRatio.U, "BuildingTarget.NOT_SELECTED", {
        Resolution.FHD: [607, 917, Offset.NONE],
        Resolution.QHD: [822, 1222, Offset.NONE],
    })
    CHARACTER_CATALOG = PixelDef("0xABABAB", Position.C, AspectRatio.U, "BuildingTarget.CHARACTER_CATALOG", {
        Resolution.FHD: [914, 212, Offset.NONE],
        Resolution.QHD: [1232, 283, Offset.NONE],
    })
    CATALOG_LIST = PixelDef("", Position.C, AspectRatio.U, "BuildingTarget.CATALOG_LIST", {
        Resolution.FHD: [575, 256, 1171, 919, Offset.NONE],
        Resolution.QHD: [780, 341, 1575, 1225, Offset.NONE],
    })
    # Between two columns, where the cursor lights up no card
    CATALOG_GAP = PixelDef("", Position.C, AspectRatio.U, "BuildingTarget.CATALOG_GAP", {
        Resolution.FHD: [872, 750, Offset.NONE],
        Resolution.QHD: [1176, 1000, Offset.NONE],
    })
    # Tall enough for the dialog that warns about replacing a target: its text stands higher
    DIALOG_TEXT = PixelDef("", Position.C, AspectRatio.U, "BuildingTarget.DIALOG_TEXT", {
        Resolution.FHD: [1066, 293, 1843, 356, Offset.NONE],
        Resolution.QHD: [1435, 390, 2470, 475, Offset.NONE],
    })
    CANCEL = PixelDef("0xEB4D3D", Position.C, AspectRatio.U, "BuildingTarget.CANCEL", {
        Resolution.FHD: [1190, 814, 1219, 836, Offset.NONE],
        Resolution.QHD: [1600, 1085, 1638, 1115, Offset.NONE],
    })
    PIN_COLOR = "0xFFC759"
    SCROLL_NOTCHES = 10  # half of the visible list, so every card is once whole on screen
    MAX_SCROLLS = 40
    STILL_DIFFERENCE = 0.5  # two captures of a list that does not move
    STILL_POLLS = 40
    DIALOG_CLICKS = 4  # the catalog shows before it takes clicks
    DIALOG_TIMEOUT_MS = 1500

    # The button below the options is grey without a target and shows the character with one, on every option
    @classmethod
    def IsSelected(cls) -> bool:
        return not cls.NOT_SELECTED.Wait(1000)

    @classmethod
    def Deselect(cls) -> None:
        Logger.Log("---> DeselectBuildingTarget Start", LogLevel.DEBUG)
        Guide.Open()
        Guide.ClickOnTab(GuideTab.SURVIVAL_INDEX)

        if cls.IsSelected():
            cls._OpenCatalog()
            picture, pin = cls._OpenDialog(cls._FindPin)
            x = pin[0] - Offset.PORTRAIT_LEFT.Get()
            y = pin[1] - Offset.PORTRAIT_TOP.Get()
            portrait = picture[y:(y + Offset.PORTRAIT_H.Get()), x:(x + Offset.PORTRAIT_W.Get())]
            cls.CANCEL.Wait(UI_TIMEOUT_MS)
            # saved before the click that removes it, so a run that is cut off can still set it again
            SavedTarget(portrait, x, cls._ReadNames("ocr.build_target_current")).Save()
            cls.CANCEL.Click(1000)

            if cls.IsSelected():
                raise RuntimeError("Building Target couldnt be deselected properly.")
            Logger.Log("Building Target was deselected.", LogLevel.DEBUG)
        else:
            Logger.Log("Building Target was already deselected.", LogLevel.DEBUG)
        Logger.Log("<--- DeselectBuildingTarget End", LogLevel.DEBUG)

    # Sets the target again that Deselect removed. Leaves the guide open.
    @classmethod
    def Restore(cls) -> None:
        saved = SavedTarget.Load()
        if saved is None:
            Logger.Log("No Building Target to restore.", LogLevel.DEBUG)
            return

        Logger.Log(f"---> RestoreBuildingTarget Start ({saved.names})", LogLevel.DEBUG)
        Guide.Open()
        Guide.ClickOnTab(GuideTab.SURVIVAL_INDEX)
        if cls.IsSelected():
            Logger.Log("Another Building Target is set already, keeping it.", LogLevel.DEBUG)
            SavedTarget.Delete()
            return

        cls._OpenCatalog()
        cls._OpenDialog(lambda: cls._FindInCatalog(saved))
        names = cls._ReadNames("ocr.build_target_set")
        if not cls._IsSameName(names, saved.names):
            raise RuntimeError(f"Building Target: expected {saved.names} but the game asks to set {names}.")
        Click(cls.CANCEL.Require().GetCoords())

        if not IsInScreen(Guide.IPC_ICON, UI_TIMEOUT_MS):
            raise RuntimeError("The guide did not come back after setting the Building Target.")
        Sleep(SETTLE_MS)
        if not cls.IsSelected():
            raise RuntimeError("The Building Target couldn't be set again.")
        SavedTarget.Delete()
        Logger.Log(f"Building Target was set to {names[0]} again.", LogLevel.DEBUG)
        Logger.Log("<--- RestoreBuildingTarget End", LogLevel.DEBUG)

    @classmethod
    def _OpenCatalog(cls) -> None:
        Click(cls.NOT_SELECTED)
        if not cls.CHARACTER_CATALOG.Wait(UI_TIMEOUT_MS):
            raise RuntimeError("The Character Catalog did not open.")
        MouseMove(*cls.CATALOG_GAP.GetCoords(), 0)
        Sleep(SETTLE_MS)

    # Clicks what `find` locates until its dialog covers the catalog. Returns what the last `find` gave.
    @classmethod
    def _OpenDialog(cls, find):
        for _ in range(cls.DIALOG_CLICKS):
            found = find()
            cls._ClickInCatalog(found[1])
            if WaitGone(cls.CHARACTER_CATALOG, cls.DIALOG_TIMEOUT_MS):
                return found
            Logger.Log("The character's dialog did not open, clicking again.", LogLevel.DEBUG)
        raise RuntimeError("The Building Target's dialog did not open.")

    # The list and the [x, y] of the current target's pin in it
    @classmethod
    def _FindPin(cls):
        picture = cls._StillList()
        pin = FindDisc(picture, cls.PIN_COLOR, Offset.TARGET_PIN.Get())
        if pin is None:
            raise RuntimeError("The Building Target was not found in the Character Catalog.")
        return picture, pin

    # The list, scrolled to where the character shows, and their [x, y] in it
    @classmethod
    def _FindInCatalog(cls, saved):
        picture = cls._StillList()
        for _ in range(cls.MAX_SCROLLS):
            found = FindPortrait(picture, saved.portrait, saved.x, Offset.CATALOG_COLUMN.Get())
            if found:
                height, width = saved.portrait.shape[:2]
                return picture, [found[0] + (width // 2), found[1] + (height // 2)]
            before = picture
            Guide.ScrollDown(cls.SCROLL_NOTCHES)
            Sleep(300)
            picture = cls._StillList()
            if Difference(before, picture) < cls.STILL_DIFFERENCE:
                break
        raise RuntimeError(f"The Building Target {saved.names} was not found in the Character Catalog.")

    @classmethod
    def _CaptureList(cls):
        area = cls.CATALOG_LIST.Require()
        x, y = area.GetTopLeftCoords()
        right, bottom = area.GetBottomRightCoords()
        return ScreenSnapshot.AreaPixels(x, y, right - x, bottom - y)[:, :, :3]

    @classmethod
    def _StillList(cls):
        picture = cls._CaptureList()
        for _ in range(cls.STILL_POLLS):
            Sleep(50)
            before = picture
            picture = cls._CaptureList()
            if Difference(before, picture) < cls.STILL_DIFFERENCE:
                break
        return picture

    @classmethod
    def _ClickInCatalog(cls, position) -> None:
        x, y = cls.CATALOG_LIST.Require().GetTopLeftCoords()
        Click([x + position[0], y + position[1]])

    # One misread ("Eden" for "Ellen") must not stop it: the portrait has already told the characters apart
    @staticmethod
    def _IsSameName(names: list[str], savedNames: list[str]) -> bool:
        if not savedNames:
            return len(names) > 0
        return any(LibOCR.NameMatches(name, savedName) for name in names for savedName in savedNames)

    # Every reading of the character in the dialog's sentence, empty when it does not show in time
    @classmethod
    def _ReadNames(cls, textKey: str) -> list[str]:
        before, after = Locale.Get(textKey).split("{name}")
        pattern = (re.escape(before) + "(.+)" + re.escape(after)).replace(r"\ ", r"\s*")
        names = []
        for _ in range(8):
            wasRead = len(names) > 0
            for scale in DEFAULT_SCALES:
                result = LibOCR.FromArea(cls.DIALOG_TEXT, scale)
                match = re.search(pattern, result.text, re.IGNORECASE) if result else None
                if match and (match[1].strip() != ""):
                    names.append(match[1].strip())
            # once more after the first reading: the dialog may still have been fading in
            if wasRead:
                break
            Sleep(200)
        names = list(dict.fromkeys(names))
        Logger.Log(f"Names read in the dialog: {names}", LogLevel.VERBOSE if names else LogLevel.WARN)
        return names
