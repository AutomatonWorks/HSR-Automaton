from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import ClickUntil, ClickWhile, GridCell, MouseWheel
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
    WaitGone,
)
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
from hsr_automaton.i18n.Lang_en import Lang_en
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.ListScroll import ScrollToTop
from hsr_automaton.utils.hotkeys.Key import Key
from hsr_automaton.utils.power.PowerCheck import PowerCheck
from hsr_automaton.utils.reporting.Report import GlobalReport
from yorha import Sleep, TickCount
from yorha.vision.PixelGroup import AllOf


class Guide:
    # Guide Tab + Option Navigation
    IPC_ICON = PixelDef("0xB39F6E", Position.C, AspectRatio.U, "Guide.IPC_ICON", {
        Resolution.FHD: [1963, 206, Offset.NONE],
        Resolution.QHD: [2631, 275, Offset.NONE],
    })
    # The page's margin, the same on every tab
    PAGE = PixelDef("0xE1E1E1", Position.C, AspectRatio.U, "Guide.PAGE", {
        Resolution.FHD: [2009, 600, Offset.NONE],
        Resolution.QHD: [2692, 800, Offset.NONE],
    })
    # Golden effects in the open world match the icon alone
    OPENED = AllOf(IPC_ICON, PAGE)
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

    # Guide Stage Navigation
    OPTION_NOTCHES = 10  # the whole option list, whose last option takes 8
    NOTCH_DELAY_MS = 20  # all notches in one burst set off a Windows sound
    CLICK_TIMEOUT_MS = 5000  # how long a tab or stage type click may retry
    HIGHLIGHT_MS = 1000  # wait before the next click: the highlight took up to 550 ms to change
    BUTTON_TAB_MS = 2000  # a card's Go took 885 ms, and a second click would land in the new tab
    TAB_ATTEMPTS = 3
    ENTER_RETRY_MS = 2000  # long enough that a slow stage screen does not get the second click
    ENTER_TIMEOUT_MS = 10000

    NAME_THRESHOLD = 0.30  # highest LibOCR.Score of a misread stage name

    # Only the x counts, the y comes from the stage's row
    ENTER_BTN = PixelDef("", Position.C, AspectRatio.U, "Guide.ENTER_BTN", {
        Resolution.FHD: [1872, 384, Offset.NONE],
        Resolution.QHD: [2509, 512, Offset.NONE],
    })
    # The coupon button left of "Enter"
    QUICK_FARM_BTN = PixelDef("", Position.C, AspectRatio.U, "Guide.QUICK_FARM_BTN", {
        Resolution.FHD: [1738, 384, Offset.NONE],
        Resolution.QHD: [2331, 512, Offset.NONE],
    })
    STAGE_LIST_AREA = PixelDef("", Position.C, AspectRatio.U, "Guide.STAGE_LIST_AREA", {
        Resolution.FHD: [1183, 289, 1495, 884, Offset.NONE],
        Resolution.QHD: [1590, 385, 2006, 1178, Offset.NONE],
    })
    STAGE_LIST_AREA_ECHO = PixelDef("", Position.C, AspectRatio.U, "Guide.STAGE_LIST_AREA_ECHO", {
        Resolution.FHD: [1213, 447, 1738, 884, Offset.NONE],
        Resolution.QHD: [1631, 596, 2330, 1178, Offset.NONE],
    })

    # On the boss picture: the middle of the screen is on the rewards, which scroll sideways
    SCROLL_SPOT_ECHO = PixelDef("", Position.C, AspectRatio.U, "Guide.SCROLL_SPOT_ECHO", {
        Resolution.FHD: [1114, 540, Offset.NONE],
        Resolution.QHD: [1499, 720, Offset.NONE],
    })

    # "Unlocking and challenging Echoes of War early may negatively impact your story experience."
    # Marked by its footer and Cancel: the mouse on Confirm can change that button's colour
    WARNING_FOOTER = PixelDef("0x262626", Position.C, AspectRatio.U, "Guide.WARNING_FOOTER", {
        Resolution.FHD: [830, 634, Offset.NONE],
        Resolution.QHD: [1120, 845, Offset.NONE],
    })
    WARNING_CANCEL = PixelDef("0xE2E2E2", Position.C, AspectRatio.U, "Guide.WARNING_CANCEL", {
        Resolution.FHD: [965, 672, Offset.NONE],
        Resolution.QHD: [1300, 896, Offset.NONE],
    })
    WARNING_CONFIRM = PixelDef("", Position.C, AspectRatio.U, "Guide.WARNING_CONFIRM", {
        Resolution.FHD: [1488, 672, Offset.NONE],
        Resolution.QHD: [1997, 896, Offset.NONE],
    })
    STORY_WARNING = AllOf(WARNING_FOOTER, WARNING_CANCEL)
    WARNING_VARIATION = 6
    WARNING_MS = 2000  # the stage screen loads meanwhile

    # ======================
    # Basic Opening/Closing
    # ======================

    # The player's own guide, whose lists can be scrolled. A guide that is opened has them at the top.
    isScrolled = False

    # Whether the guide is open already, at the start of a macro that works in it
    @classmethod
    def KeepOpen(cls) -> bool:
        cls.isScrolled = bool(IsInScreen(cls.OPENED, 50, 10))
        return cls.isScrolled

    @classmethod
    def Open(cls):
        if cls.isScrolled:
            cls.isScrolled = bool(IsInScreen(cls.OPENED, 50, 10))
        OpenByKey(Key.Guide, cls.OPENED, Game.UI.CHARA_ICON, 5000, 50, 20000, 0, 10)

    @classmethod
    def BackToGuide(cls, loops=10, delay=1000):
        BackToScreen(cls.OPENED, loops, delay, 500, Game.UI.CHARA_ICON, Key.Guide, 10)

    # ======================
    # Tab Navigation
    # ======================

    @classmethod
    def ClickOnTab(cls, tab):
        Logger.Log(f"+=+=+ ClickOnTab {tab} +=+=+", LogLevel.DEBUG)
        selectedTab = cls._SelectedTab(tab)
        otherTab = cls._OtherTab(tab)
        for _ in range(cls.TAB_ATTEMPTS):
            ClickUntil(selectedTab, selectedTab, cls.HIGHLIGHT_MS, 0, cls.CLICK_TIMEOUT_MS)
            # while the guide opens every tab looks selected, so the highlight counts once another tab has lost its own
            WaitGone(otherTab, cls.HIGHLIGHT_MS)
            Sleep(SETTLE_MS)
            if IsInScreen(selectedTab, 25):
                return
            Logger.Log(f"Tab {tab} lost its highlight, clicking again", LogLevel.DEBUG)
        raise RuntimeError(f"Could not select guide tab {tab}")

    # Clicks a button in the guide that leads to another tab
    @classmethod
    def ClickToTab(cls, button, tab):
        ClickUntil(button, cls._SelectedTab(tab), cls.BUTTON_TAB_MS, 0, cls.CLICK_TIMEOUT_MS)
        WaitGone(cls._OtherTab(tab), cls.HIGHLIGHT_MS)
        Sleep(SETTLE_MS)

    @classmethod
    def _SelectedTab(cls, tab):
        return GridCell(cls.GUIDE_TAB.Get(), tab, 1, Offset.GUIDE_TAB.Get(), 0)

    # A tab whose highlight shows whether the guide is still opening
    @classmethod
    def _OtherTab(cls, tab):
        return cls._SelectedTab(GuideTab.DAILY_TRAINING if (tab != GuideTab.DAILY_TRAINING)
                                else GuideTab.SURVIVAL_INDEX)

    @classmethod
    def OpenOnTab(cls, tab):
        cls.Open()
        if cls._IsOnTab(tab):
            Logger.Log(f"Guide is already on tab {tab}", LogLevel.DEBUG)
            return
        cls.ClickOnTab(tab)

    # While the guide opens every tab looks selected, so the highlights count once they differ and stay the same
    @classmethod
    def _IsOnTab(cls, tab) -> bool:
        deadline = TickCount() + cls.HIGHLIGHT_MS
        previous = None
        while TickCount() < deadline:
            highlights = (bool(IsInScreen(cls._SelectedTab(tab), 25)), bool(IsInScreen(cls._OtherTab(tab), 25)))
            if (highlights == previous) and (highlights != (True, True)):
                return highlights[0]
            previous = highlights
            Sleep(SETTLE_MS)
        return False

    # =====================================
    # Option Navigation in SURVIVAL INDEX
    # =====================================

    @classmethod
    def ClickOnStageType(cls, option):
        lastVisibleOption = SurvivalIndexOption.STAGNANT_SHADOW
        selectedOption = GridCell(cls.SI_OPTION.Get(), 1, min(option, lastVisibleOption), 0, Offset.GUIDE_OPTION.Get())
        if option == SurvivalIndexOption.BUILD_TARGET:
            selectedOption.color = cls.BUILD_TARGET_COLOR

        if cls.isScrolled:
            topLeft = cls.SI_OPTION.Get().GetTopLeftCoords()
            MouseMove(topLeft[0], topLeft[1], 0)
            cls.Scroll("WheelUp", cls.OPTION_NOTCHES)
            Sleep(300)
        if option > lastVisibleOption:
            topLeft = selectedOption.GetTopLeftCoords()
            MouseMove(topLeft[0], topLeft[1])
            if option == SurvivalIndexOption.CAVERN_OF_CORROSION:
                cls.ScrollDown(4)
            elif option == SurvivalIndexOption.ECHO_OF_WAR:
                cls.ScrollDown(8)
            Sleep(300)

        if cls._IsOptionSelected(selectedOption, min(option, lastVisibleOption)):
            Logger.Log(f"Option {option} is already selected", LogLevel.DEBUG)
            return
        ClickUntil(selectedOption.GetTopLeftCoords(), selectedOption, cls.HIGHLIGHT_MS, 0, cls.CLICK_TIMEOUT_MS)
        Sleep(SETTLE_MS)

    # A highlight that another option shows as well is still changing
    @classmethod
    def _IsOptionSelected(cls, selectedOption, place) -> bool:
        otherPlace = (place - 1) if (place > SurvivalIndexOption.ORNAMENT_EXTRACTION) else (place + 1)
        otherOption = GridCell(cls.SI_OPTION.Get(), 1, otherPlace, 0, Offset.GUIDE_OPTION.Get())
        return bool(IsInScreen(selectedOption, 25)) and (not IsInScreen(otherOption, 25))

    # On the opened Survival Index, None when unread. Most of its options do not show them, Ornament Extraction does.
    @classmethod
    def ReadImmersifiers(cls):
        immersifiers = PowerCheck.ReadImmersifiers(mustShow=False)
        if immersifiers is not None:
            return immersifiers
        try:
            cls.ClickOnStageType(SurvivalIndexOption.ORNAMENT_EXTRACTION)
        except Exception as error:
            Logger.Log(f"The Immersifiers stay unread: {error}", LogLevel.ERROR)
            return None
        return PowerCheck.ReadImmersifiers()

    # =======================================
    # Stage Navigation within Survival Index
    # =======================================

    @classmethod
    def ClickOnStage(cls, selectedTypeID, selectedStageID):
        Logger.Log("---> ClickOnStage Start", LogLevel.DEBUG)
        clickOnStage = [cls.ENTER_BTN.Require().GetCoords()[0],
                        cls.LocateStageButtons(selectedTypeID, selectedStageID)]

        Logger.Log(f"Clicking at y={clickOnStage[1]}", LogLevel.VERBOSE)
        ClickWhile(clickOnStage, cls.OPENED, 300, 10, cls.ENTER_TIMEOUT_MS, retryMs=cls.ENTER_RETRY_MS)
        if selectedTypeID == StageType.ECHO_OF_WAR:
            cls._AcceptStoryWarning()

        Logger.Log("<--- ClickOnStage End", LogLevel.DEBUG)

    # Comes for a boss whose story was not played yet
    @classmethod
    def _AcceptStoryWarning(cls):
        deadline = TickCount() + cls.WARNING_MS
        while not cls.STORY_WARNING.Wait(25, cls.WARNING_VARIATION, False):
            if TickCount() >= deadline:
                return
            Sleep(25)
        Logger.Log("Echo of War: confirming the story warning", LogLevel.DEBUG)
        ClickWhile(cls.WARNING_CONFIRM, cls.STORY_WARNING, 300, cls.WARNING_VARIATION, cls.ENTER_TIMEOUT_MS,
                   retryMs=cls.ENTER_RETRY_MS)

    # Scrolls to the stage and returns the client y of its buttons. Assumes the list is at the top.
    @classmethod
    def LocateStageButtons(cls, selectedTypeID, selectedStageID) -> int:
        index = cls.GetButtonIndex(selectedTypeID, selectedStageID)
        # px from one row to the next
        rowPx = Offset.GUIDE_STAGE_BTN_Y_ECHO.Get() if (selectedTypeID == StageType.ECHO_OF_WAR) \
            else Offset.GUIDE_STAGE_BTN_Y.Get()

        # 1. get into a position where scrolling is possible asap to save time
        scrollSpot = cls.SCROLL_SPOT_ECHO.Require().GetCoords() if (selectedTypeID == StageType.ECHO_OF_WAR) \
            else GetGameCenter()
        MouseMove(scrollSpot[0], scrollSpot[1], 0)
        Sleep(500)

        # 2. Scrolling
        cls.ScrollStageList(selectedTypeID, index, rowPx)

        # 3. locate the target row by reading its name.
        expectedName = cls.ExpectedRowName(selectedTypeID, selectedStageID)
        expectedLocation = StageDatabase.GetInstance().GetOcrLocationByID(selectedTypeID, selectedStageID)
        if cls.isScrolled:
            cls.isScrolled = False
            row = cls._LocateRow(selectedTypeID, expectedName, expectedLocation, 1)
            if (not row) or (not cls.LocateEnterButton(row.y)):
                area = cls.NeededAreaBox(selectedTypeID)
                ScrollToTop(area.GetTopLeftCoords(), area.GetBottomRightCoords(), scrollSpot)
                cls.ScrollStageList(selectedTypeID, index, rowPx)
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
        Logger.Log("+=+=+ GetButtonIndex +=+=+", LogLevel.VERBOSE)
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
        Logger.Log(f"Locating '{expectedName}' in the stage list", LogLevel.DEBUG)
        line = cls._LocateRow(typeID, expectedName, expectedLocation, 3)
        if line:
            return line

        # still not visible: the original scroll may have under-registered rather than the
        # text just needing more time, so nudge and recheck up to twice more before giving up
        for _ in range(2):
            Logger.Log("Still no match; nudging scroll once more.", LogLevel.DEBUG)
            cls.ScrollDown(1)
            Sleep(300)
            line = cls._LocateRow(typeID, expectedName, expectedLocation, 2)
            if line:
                return line
        return False

    @classmethod
    def _LocateRow(cls, typeID, expectedName, expectedLocation, attempts):
        origin = GetGameClientOrigin()
        box = cls.NeededAreaBox(typeID)
        topLeft = box.GetTopLeftCoords()
        bottomRight = box.GetBottomRightCoords()
        x = origin[0] + topLeft[0]
        y = origin[1] + topLeft[1]
        w = bottomRight[0] - topLeft[0]
        h = bottomRight[1] - topLeft[1]
        return cls._RetryLocateRow(typeID, x, y, w, h, expectedName, expectedLocation, attempts)

    @classmethod
    def _RetryLocateRow(cls, typeID, x, y, w, h, expectedName, expectedLocation, attempts):
        for index in range(1, attempts + 1):
            if expectedLocation == "":
                line = cls._LocateRowByName(typeID, x, y, w, h, expectedName)
            else:
                line = cls._LocateRowByLocation(x, y, w, h, expectedName, expectedLocation)
            if line:
                Logger.Log(f"Matched at [{line.x}, {line.y}]", LogLevel.VERBOSE)
                return line
            if index < attempts:
                Logger.Log("No match yet, retrying after a short settle.", LogLevel.VERBOSE)
                Sleep(500)
        return False

    # The line that holds expectedName, or reads closer to it than to any other stage of the type:
    # "Shape of Ire" and "Shape of Spike" are close enough to pass for each other.
    @classmethod
    def _LocateRowByName(cls, typeID, x, y, w, h, expectedName):
        expected = LibOCR.NormalizeName(expectedName)
        count = StageDatabase.GetInstance().CountByTypeID(typeID)
        names = {LibOCR.NormalizeName(cls.ExpectedRowName(typeID, stageID)) for stageID in range(1, count + 1)}
        otherNames = names - {expected}

        for scale in DEFAULT_SCALES:
            result = OCR.FromRect(x, y, w, h, {"scale": scale, "lang": "en-us"})
            if not result:
                continue
            Logger.Log("-- Detected OCR text: " + result.text, LogLevel.VERBOSE)
            bestLine = False
            bestScore = cls.NAME_THRESHOLD
            for line in result.lines:
                text = LibOCR.NormalizeName(line.text)
                if expected in text:
                    return line.boundingRect
                score = LibOCR.Score(text, expected)
                isClosest = all(score < LibOCR.Score(text, name) for name in otherNames)
                if (score <= bestScore) and isClosest:
                    bestLine = line.boundingRect
                    bestScore = score
            if bestLine:
                return bestLine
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
        w = Offset.GUIDE_ENTER_W.Get()
        x = origin[0] + cls.ENTER_BTN.Require().GetCoords()[0] - (w // 2)
        y = nameLineY
        h = Offset.GUIDE_STAGE_BTN_Y.Get()

        goLine = LibOCR.LocateLine(x, y, w, h, Locale.Get("ocr.guide_enter"))
        if goLine:
            Logger.Log(f"Enter button at y={goLine.y}", LogLevel.VERBOSE)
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
        Logger.Log("+=+=+ ScrollStageList +=+=+", LogLevel.VERBOSE)
        notches = cls.ScrollNotches(typeID, index, rowPx)
        cls.ScrollDown(notches)
        Sleep(500)
        return notches  # optional information for testing purposes

    @classmethod
    def ScrollDown(cls, notches) -> None:
        cls.Scroll("WheelDown", notches)

    @classmethod
    def Scroll(cls, direction, notches) -> None:
        for _ in range(notches):
            MouseWheel(direction, 1)
            Sleep(cls.NOTCH_DELAY_MS)

    @classmethod
    def ScrollNotches(cls, typeID, index, rowPx) -> int:
        count = StageDatabase.GetInstance().CountByTypeID(typeID)
        headerPx = Offset.GUIDE_HEADER.Get()

        box = cls.NeededAreaBox(typeID)
        areaH = box.GetBottomRightCoords()[1] - box.GetTopLeftCoords()[1]

        # top of the row, measured from the top of the list (all headers above it included)
        rowTop = ((index - 1) * rowPx) + (cls.HeadersAbove(typeID, index) * headerPx)

        # scroll that puts the middle of the row at the middle of the area
        scrollPx = (rowTop + (rowPx / 2)) - (areaH / 2)

        # total list height, so the last rows don't scroll past the end
        listH = (count * rowPx) + (cls.HeadersAbove(typeID, count) * headerPx)
        scrollPx = min(max(scrollPx, 0), max(listH - areaH, 0))

        notches = round(scrollPx / Offset.GUIDE_NOTCH.Get())

        Logger.Log(f"index={index} rowPx={rowPx} areaH={areaH} rowTop={rowTop} listH={listH} scrollPx={scrollPx} "
                   f"notches={notches}", LogLevel.VERBOSE)
        return notches
