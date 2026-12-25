from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickUntil, GridCell, MouseWheel
from automaton_commons.libs.Ocr import OCR
from automaton_commons.remote.RemoteRuns import RemoteRuns
from automaton_commons.screen.capture.LibOCR import DEFAULT_SCALES, LibOCR
from automaton_commons.screen.capture.LibScreen import (
    AspectRatio,
    GetGameCenter,
    GetGameClientOrigin,
    Position,
    Resolution,
)
from automaton_commons.screen.input.GameInput import MouseMove
from automaton_commons.screen.navigation.ScreenNav import (
    SETTLE_MS,
    BackToScreen,
    IsInScreen,
    OpenByKey,
    ScreenNavError,
)
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
from hsr_automaton.i18n.Lang_en import Lang_en
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.hotkeys.Key import Key
from hsr_automaton.utils.reporting.Report import GlobalReport
from yorha import Sleep


class Guide:
    # Guide Tab + Option Navigation
    IPC_ICON = PixelDef("0xB39F6E", Position.C, AspectRatio.U, "Guide.IPC_ICON", {
        Resolution.FHD: [1963, 206, Offset.NONE],
        Resolution.QHD: [2631, 275, Offset.NONE],
    })
    GUIDE_TAB = PixelDef("0xE1E1E1", Position.C, AspectRatio.U, "Guide.GUIDE_TAB", {
        Resolution.FHD: [727, 214, Offset.NONE],
        Resolution.QHD: [982, 285, Offset.NONE],
    })
    SI_OPTION = PixelDef("0xC1AD7D", Position.C, AspectRatio.U, "Guide.SI_OPTION", {
        Resolution.FHD: [609, 296, 991, 398, Offset.NONE],
        Resolution.QHD: [825, 395, 1335, 530, Offset.NONE],
    })
    # Unique Color for the SI Option Build Target
    BUILD_TARGET_COLOR = "0xFFE5A6" 


    # Guide Building Target
    class BuildingTarget:
        NOT_SELECTED = PixelDef("0xA6A6A6", Position.C, AspectRatio.U, "BuildingTarget.NOT_SELECTED", {
            Resolution.FHD: [607, 917, Offset.NONE],
            Resolution.QHD: [822, 1222, Offset.NONE],
        })
        CHARACTER_CATALOG = PixelDef("0xABABAB", Position.C, AspectRatio.U, "BuildingTarget.CHARACTER_CATALOG", {
            Resolution.FHD: [914, 212, Offset.NONE],
            Resolution.QHD: [1232, 283, Offset.NONE],
        })
        TARGETED = PixelDef("0xFFC759", Position.C, AspectRatio.U, "BuildingTarget.TARGETED", {
            Resolution.FHD: [672, 267, 1159, 924, Offset.NONE],
            Resolution.QHD: [909, 356, 1558, 1232, Offset.NONE],
        })
        CANCEL = PixelDef("0xEB4D3D", Position.C, AspectRatio.U, "BuildingTarget.CANCEL", {
            Resolution.FHD: [1190, 814, 1219, 836, Offset.NONE],
            Resolution.QHD: [1600, 1085, 1638, 1115, Offset.NONE],
        })

    # Guide Stage Navigation
    NOTCH_PX = 42  # px the list moves per wheel notch (up/down)
    NOTCH_DELAY_MS = 20  # all notches in one burst set off a Windows sound
    HEADER_PX = 71  # height of a group header
    ENTER_BTN_X = 2509  # x coord for the middle of the "enter" button
    # x coord for the middle of the coupon button, left of "enter"
    QUICK_FARM_BTN_X = 2331
    CLICK_TIMEOUT_MS = 5000  # how long a tab or stage type click may retry
    HIGHLIGHT_MS = 1000  # wait before the next click: the highlight took up to 550 ms to change

    STAGE_LIST_AREA = PixelDef("", Position.C, AspectRatio.U, "Guide.STAGE_LIST_AREA", {
        Resolution.FHD: [1183, 289, 1495, 884, Offset.NONE],
        Resolution.QHD: [1590, 385, 2006, 1178, Offset.NONE],
    })
    STAGE_LIST_AREA_ECHO = PixelDef("", Position.C, AspectRatio.U, "Guide.STAGE_LIST_AREA_ECHO", {
        Resolution.FHD: [1213, 447, 1738, 884, Offset.NONE],
        Resolution.QHD: [1631, 596, 2330, 1178, Offset.NONE],
    })

    # ======================
    # Basic Opening/Closing
    # ======================

    @classmethod
    def Open(cls):
        OpenByKey(Key.Guide, cls.IPC_ICON, Game.UI.CHARA_ICON, 5000, 50, 20000, 0, 10)

    @classmethod
    def BackToGuide(cls, loops=10, delay=1000):
        BackToScreen(cls.IPC_ICON, loops, delay, 500, Game.UI.CHARA_ICON, Key.Guide, 10)

    # ======================
    # Tab Navigation
    # ======================

    @classmethod
    def ClickOnTab(cls, tab):
        Logger.Log(f"+=+=+ ClickOnTab {tab} +=+=+", LogLevel.DEBUG)
        selectedTab = cls._SelectedTab(tab)
        ClickUntil(selectedTab, selectedTab, cls.HIGHLIGHT_MS, 0, cls.CLICK_TIMEOUT_MS)
        Sleep(SETTLE_MS)

    @classmethod
    def _SelectedTab(cls, tab):
        return GridCell(cls.GUIDE_TAB.Get(), tab, 1, Offset.GUIDE_TAB.Get(), 0)

    # A selected tab is only left alone in a guide that was open before: while it opens, every tab looks selected
    @classmethod
    def OpenOnTab(cls, tab):
        if IsInScreen(cls.IPC_ICON, 50, 10) and IsInScreen(cls._SelectedTab(tab), 50):
            return
        cls.Open()
        cls.ClickOnTab(tab)

    # =====================================
    # Option Navigation in SURVIVAL INDEX
    # =====================================

    @classmethod
    def ClickOnStageType(cls, option):
        lastVisibleOption = SurvivalIndexOption.STAGNANT_SHADOW
        selectedOption = GridCell(cls.SI_OPTION.Get(), 1, min(option, lastVisibleOption), 0, Offset.GUIDE_OPTION.Get())
        if option == SurvivalIndexOption.BUILD_TARGET:
            selectedOption.color = cls.BUILD_TARGET_COLOR

        if option > lastVisibleOption:
            topLeft = selectedOption.GetTopLeftCoords()
            MouseMove(topLeft[0], topLeft[1])
            if option == SurvivalIndexOption.CAVERN_OF_CORROSION:
                cls.ScrollDown(4)
            elif option == SurvivalIndexOption.ECHO_OF_WAR:
                cls.ScrollDown(8)
            Sleep(300)

        ClickUntil(selectedOption.GetTopLeftCoords(), selectedOption, cls.HIGHLIGHT_MS, 0, cls.CLICK_TIMEOUT_MS)
        Sleep(SETTLE_MS)

    # =====================================
    # Building Target preparation
    # =====================================

    # The button below the options is grey without a target and shows the character with one, on every option
    @classmethod
    def IsBuildingTargetSelected(cls) -> bool:
        return not cls.BuildingTarget.NOT_SELECTED.Wait(1000)

    @classmethod
    def DeselectBuildingTarget(cls):
        Logger.Log("---> DeselectBuildingTarget Start", LogLevel.DEBUG)
        cls.Open()
        cls.ClickOnTab(GuideTab.SURVIVAL_INDEX)

        if cls.IsBuildingTargetSelected():
            # 1. Open Character Catalog
            Click(cls.BuildingTarget.NOT_SELECTED)
            cls.BuildingTarget.CHARACTER_CATALOG.Wait(1000)

            # 2. Select the targeted character and cancel goal
            cls.BuildingTarget.TARGETED.Click(1000)
            cls.BuildingTarget.CANCEL.Click(1000)

            # 3. Finally recheck to make sure
            if cls.IsBuildingTargetSelected():
                raise RuntimeError("Building Target couldnt be deselected properly.")
            Logger.Log("Building Target was deselected.", LogLevel.INFO)
        else:
            Logger.Log("Building Target was already deselected.", LogLevel.INFO)
        Logger.Log("<--- DeselectBuildingTarget End", LogLevel.DEBUG)

    # =======================================
    # Stage Navigation within Survival Index
    # =======================================

    # TODO: Doesnt work for Echo of War
    @classmethod
    def ClickOnStage(cls, selectedTypeID, selectedStageID):
        Logger.Log("---> ClickOnStage Start", LogLevel.DEBUG)
        clickOnStage = [cls.ENTER_BTN_X, cls.LocateStageButtons(selectedTypeID, selectedStageID)]

        Logger.Log(f"Clicking at y={clickOnStage[1]}", LogLevel.DEBUG)
        Click(clickOnStage)

        Logger.Log("<--- ClickOnStage End", LogLevel.DEBUG)

    # Scrolls to the stage and returns the client y of its buttons. Assumes the list is at the top.
    @classmethod
    def LocateStageButtons(cls, selectedTypeID, selectedStageID) -> int:
        index = cls.GetButtonIndex(selectedTypeID, selectedStageID)
        # px from one row to the next
        rowPx = Offset.GUIDE_STAGE_BTN_Y_ECHO.Get() if (selectedTypeID == StageType.ECHO_OF_WAR) \
            else Offset.GUIDE_STAGE_BTN_Y.Get()

        # 1. get into a position where scrolling is possible asap to save time
        center = GetGameCenter()
        MouseMove(center[0], center[1], 0)
        Sleep(500)

        # 2. Scrolling
        cls.ScrollStageList(selectedTypeID, index, rowPx)

        # 3. locate the target row by reading its name.
        expectedName = cls.ExpectedRowName(selectedTypeID, selectedStageID)
        expectedLocation = StageDatabase.GetInstance().GetOcrLocationByID(selectedTypeID, selectedStageID)
        line = cls.LocateStageListLine(selectedTypeID, expectedName, expectedLocation)

        if not line:
            shownName = expectedName if (expectedLocation == "") else f"{expectedName} ({expectedLocation})"
            cls.AbortStageSelect("ClickOnStage", "stage_select.abort_row", shownName)

        # 4. locate the corrosponding enter button by reading "enter"
        enterLine = cls.LocateEnterButton(line.y)

        if not enterLine:
            cls.AbortStageSelect("ClickOnStage", "stage_select.abort_enter", expectedName)

        # OCR coordinates are screen-based, Click is client-based
        return (enterLine.y + (enterLine.h // 2)) - GetGameClientOrigin()[1]

    # A normalized button index that correctly maps to the GUI button.
    @classmethod
    def GetButtonIndex(cls, selectedTypeID, selectedStageID=0) -> int:
        Logger.Log("+=+=+ GetButtonIndex +=+=+", LogLevel.DEBUG)
        if selectedTypeID in (StageType.ORNAMENT_EXTRACTION, StageType.CALYX_GOLD, StageType.CAVERN_OF_CORROSION,
                              StageType.ECHO_OF_WAR):
            return StageDatabase.GetInstance().GetOrderedIndexByID(selectedTypeID, selectedStageID)
        return selectedStageID

    # ============================================
    # Auxiliary navigation functions
    # ============================================

    # Backs out to the game, alerts the user, and throws. A locate miss means we don't
    # actually know where the target is, so this replaces guessing with a computed offset.
    # The log and the exception stay in English; only the alert is localized.
    @classmethod
    def AbortStageSelect(cls, context, messageKey, name):
        message = Lang_en.STRINGS[messageKey].replace("{name}", name)
        Logger.Log(message, LogLevel.ERROR)
        try:
            BackToScreen(Game.UI.CHARA_ICON, 10, 500, 400)
        except ScreenNavError as navErr:
            GlobalReport.AddError(navErr)
        # nobody is there to close it on a remote run; the exception reaches its report
        if not RemoteRuns.IsRemoteRun():
            alertText = Locale.Get(messageKey).replace("{name}", name)
            GuiBridge.Alert(alertText + "\n" + Locale.Get("stage_select.abort_blind"),
                            Locale.Get("stage_select.abort_title"))
        raise RuntimeError(context + ": " + message)

    @classmethod
    def ExpectedRowName(cls, selectedTypeID, selectedStageID):
        return StageDatabase.GetInstance().GetOcrNameByID(selectedTypeID, selectedStageID)

    # Different StageTypes have different area sizes in which stages are listed
    # Changes the area size box depending on type
    @classmethod
    def NeededAreaBox(cls, typeID):
        areaBox = cls.STAGE_LIST_AREA
        if typeID == StageType.ECHO_OF_WAR:
            areaBox = cls.STAGE_LIST_AREA_ECHO
        return areaBox.Get()

    # OCRs the whole list area in one pass and returns the matched line's absolute
    # {x,y,w,h}, or False if expectedName isn't found anywhere in it. When several rows
    # share the name (Calyx), expectedLocation picks the row whose location line matches.
    @classmethod
    def LocateStageListLine(cls, typeID, expectedName, expectedLocation=""):
        origin = GetGameClientOrigin()
        box = cls.NeededAreaBox(typeID)
        topLeft = box.GetTopLeftCoords()
        bottomRight = box.GetBottomRightCoords()
        x = origin[0] + topLeft[0]
        y = origin[1] + topLeft[1]
        w = bottomRight[0] - topLeft[0]
        h = bottomRight[1] - topLeft[1]

        Logger.Log(f"Locating '{expectedName}' in the stage list", LogLevel.DEBUG)
        line = cls._RetryLocateRow(x, y, w, h, expectedName, expectedLocation, 3)
        if line:
            return line

        # still not visible: the original scroll may have under-registered rather than the
        # text just needing more time, so nudge and recheck up to twice more before giving up
        for _ in range(2):
            Logger.Log("Still no match; nudging scroll once more.", LogLevel.DEBUG)
            cls.ScrollDown(1)
            Sleep(300)
            line = cls._RetryLocateRow(x, y, w, h, expectedName, expectedLocation, 2)
            if line:
                return line
        return False

    @classmethod
    def _RetryLocateRow(cls, x, y, w, h, expectedName, expectedLocation, attempts):
        if expectedLocation == "":
            return LibOCR.RetryLocateLine(x, y, w, h, expectedName, attempts)
        for index in range(1, attempts + 1):
            line = cls._LocateRowByLocation(x, y, w, h, expectedName, expectedLocation)
            if line:
                Logger.Log(f"Matched at [{line.x}, {line.y}]", LogLevel.DEBUG)
                return line
            if index < attempts:
                Logger.Log("No match yet, retrying after a short settle.", LogLevel.DEBUG)
                Sleep(500)
        return False

    # The name line of the row that has expectedLocation on its own line or on a line below it,
    # within one row height. Rows that share a name are told apart by the live position.
    @classmethod
    def _LocateRowByLocation(cls, x, y, w, h, expectedName, expectedLocation):
        rowPx = Offset.GUIDE_STAGE_BTN_Y.Get()

        for scale in DEFAULT_SCALES:
            result = OCR.FromRect(x, y, w, h, {"scale": scale, "lang": "en-us"})
            if not result:
                continue
            locations = LibOCR.LocateLines(result, expectedLocation)
            for nameRect in LibOCR.LocateLines(result, expectedName):
                for locationRect in locations:
                    if (locationRect.y >= (nameRect.y - 5)) and (locationRect.y < (nameRect.y + rowPx)):
                        return nameRect
        return False

    # Searches the Go-button column, one row's height below nameLineY, for the button's own
    # "Enter" label, and returns its absolute {x,y,w,h}, or False if not found.
    @classmethod
    def LocateEnterButton(cls, nameLineY):
        origin = GetGameClientOrigin()
        x = origin[0] + cls.ENTER_BTN_X - 125
        y = nameLineY
        w = 250
        h = Offset.GUIDE_STAGE_BTN_Y.Get()

        goLine = LibOCR.LocateLine(x, y, w, h, Locale.Get("ocr.guide_enter"))
        if goLine:
            Logger.Log(f"Enter button at y={goLine.y}", LogLevel.DEBUG)
        return goLine

    # Group headers at or above the row at this ordered index. 0 for types without groups.
    # Used to allow better math within ScrollStageList
    @classmethod
    def HeadersAbove(cls, typeID, index) -> int:
        stageDB = StageDatabase.GetInstance()
        seen = set()
        for stageID in range(1, stageDB.CountByTypeID(typeID) + 1):
            if stageDB.GetOrderedIndexByID(typeID, stageID) > index:
                continue
            group = stageDB.GetGroupByID(typeID, stageID)
            if group == "":
                return 0
            seen.add(group)
        return len(seen)

    # Scrolls so the row at the ordered index sits in the middle of the list area.
    # Rows near the start/end of the list can't be centered and just land as close as the list allows.
    # Assumes the list is at the top. Returns the notches scrolled.
    @classmethod
    def ScrollStageList(cls, typeID, index, rowPx) -> int:
        Logger.Log("+=+=+ ScrollStageList +=+=+", LogLevel.DEBUG)
        notches = cls.ScrollNotches(typeID, index, rowPx)
        cls.ScrollDown(notches)
        Sleep(500)
        return notches  # optional information for testing purposes

    @classmethod
    def ScrollDown(cls, notches) -> None:
        for _ in range(notches):
            MouseWheel("WheelDown", 1)
            Sleep(cls.NOTCH_DELAY_MS)

    @classmethod
    def ScrollNotches(cls, typeID, index, rowPx) -> int:
        count = StageDatabase.GetInstance().CountByTypeID(typeID)

        box = cls.NeededAreaBox(typeID)
        areaH = box.GetBottomRightCoords()[1] - box.GetTopLeftCoords()[1]

        # top of the row, measured from the top of the list (all headers above it included)
        rowTop = ((index - 1) * rowPx) + (cls.HeadersAbove(typeID, index) * cls.HEADER_PX)

        # scroll that puts the middle of the row at the middle of the area
        scrollPx = (rowTop + (rowPx / 2)) - (areaH / 2)

        # total list height, so the last rows don't scroll past the end
        listH = (count * rowPx) + (cls.HeadersAbove(typeID, count) * cls.HEADER_PX)
        scrollPx = min(max(scrollPx, 0), max(listH - areaH, 0))

        notches = round(scrollPx / cls.NOTCH_PX)

        Logger.Log(f"index={index} rowPx={rowPx} areaH={areaH} rowTop={rowTop} listH={listH} scrollPx={scrollPx} "
                   f"notches={notches}", LogLevel.DEBUG)
        return notches
