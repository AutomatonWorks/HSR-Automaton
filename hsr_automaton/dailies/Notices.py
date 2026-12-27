from dataclasses import dataclass

from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, ClickUntil, FindExclamation, MouseWheel, Sleep
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.input.GameInput import MouseMove
from automaton_commons.screen.navigation.ScreenNav import IsInScreen
from automaton_commons.screen.navigation.ScrollShift import ScrollShift
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Navigation import LeaveMenus
from hsr_automaton.utils.reporting.Report import GlobalReport, Report, ScreenNotShown
from yorha import TickCount


@dataclass(frozen=True)
class NoticeTab:
    name: str
    mark: PixelDef
    selected: PixelDef
    cardMarks: tuple
    cards: PixelDef  # the list that scrolls
    notches: int  # about one card: less than the list shows, so no card is skipped
    opensPost: bool  # a post covers the list until its back arrow is clicked


class Notice:

    MAX_POSTS = 30
    MAX_MISSES = 2
    POST_TIMEOUT_MS = 5000
    POST_SETTLE_MS = 1000
    LIST_SETTLE_MS = 300
    BACK_ATTEMPTS = 3
    MARK_GONE_MS = 1500
    WHEEL_GAP_MS = 50

    # the marks of this window are a lighter red than App.exclamationColor
    EX_COLOR = "0xEB4D3D"

    # also matches while a news post is open, only the tab underlines are gone then
    BACKGROUND = PixelDef("0x313131", Position.C, AspectRatio.U, "Notice.BACKGROUND", {
        Resolution.FHD: [1318, 123, Offset.NONE],
        Resolution.QHD: [1770, 164, Offset.NONE],
    })

    NEWS_EX = PixelDef("", Position.C, AspectRatio.U, "Notice.NEWS_EX", {
        Resolution.FHD: [1088, 109, Offset.NONE],
        Resolution.QHD: [1464, 145, Offset.NONE],
    })

    NOTICES_EX = PixelDef("", Position.C, AspectRatio.U, "Notice.NOTICES_EX", {
        Resolution.FHD: [1612, 113, Offset.NONE],
        Resolution.QHD: [2162, 151, Offset.NONE],
    })

    # Underline of the selected tab
    NEWS_SELECTED = PixelDef("0xDBC291", Position.C, AspectRatio.U, "Notice.NEWS_SELECTED", {
        Resolution.FHD: [1025, 170, Offset.NONE],
        Resolution.QHD: [1380, 227, Offset.NONE],
    })

    NOTICES_SELECTED = PixelDef("0xDBC291", Position.C, AspectRatio.U, "Notice.NOTICES_SELECTED", {
        Resolution.FHD: [1535, 170, Offset.NONE],
        Resolution.QHD: [2060, 227, Offset.NONE],
    })

    # Back arrow of an open post, in the place of the list's X
    POST_BACK = PixelDef("0xFFFFFF", Position.C, AspectRatio.U, "Notice.POST_BACK", {
        Resolution.FHD: [2120, 126, Offset.NONE],
        Resolution.QHD: [2840, 168, Offset.NONE],
    })

    # Marks stick out past the right edge of their card: searching only there keeps the card art out
    NEWS_MAIN_CARD_EX = PixelDef(EX_COLOR, Position.C, AspectRatio.U, "Notice.NEWS_MAIN_CARD_EX", {
        Resolution.FHD: [1178, 184, 1190, 233, Offset.NONE],
        Resolution.QHD: [1584, 245, 1600, 310, Offset.NONE],
    })

    NEWS_CARDS_EX = PixelDef(EX_COLOR, Position.C, AspectRatio.U, "Notice.NEWS_CARDS_EX", {
        Resolution.FHD: [2081, 180, 2093, 810, Offset.NONE],
        Resolution.QHD: [2788, 240, 2804, 1080, Offset.NONE],
    })

    # The entries of the Notices tab carry a "New" tag instead of a mark
    NOTICES_NEW = PixelDef("0xFFCF70", Position.C, AspectRatio.U, "Notice.NOTICES_NEW", {
        Resolution.FHD: [950, 210, 965, 862, Offset.NONE],
        Resolution.QHD: [1280, 280, 1300, 1150, Offset.NONE],
    })

    NEWS_CARDS = PixelDef("", Position.C, AspectRatio.U, "Notice.NEWS_CARDS", {
        Resolution.FHD: [1265, 225, 2045, 810, Offset.NONE],
        Resolution.QHD: [1700, 300, 2740, 1080, Offset.NONE],
    })

    NOTICES_CARDS = PixelDef("", Position.C, AspectRatio.U, "Notice.NOTICES_CARDS", {
        Resolution.FHD: [470, 225, 875, 862, Offset.NONE],
        Resolution.QHD: [640, 300, 1180, 1150, Offset.NONE],
    })

    NEWS_TAB = NoticeTab("News", NEWS_EX, NEWS_SELECTED, (NEWS_MAIN_CARD_EX, NEWS_CARDS_EX), NEWS_CARDS,
                         notches=3, opensPost=True)
    NOTICES_TAB = NoticeTab("Notices", NOTICES_EX, NOTICES_SELECTED, (NOTICES_NEW,), NOTICES_CARDS,
                            notches=2, opensPost=False)

    @classmethod
    def _CheckNotices(cls):
        if not IsInScreen(Game.Phone.THREE_POINTS_ICON, 50):
            # in the game world: only open the phone if its icon has a red dot, otherwise nothing to do
            if not IsInScreen(Game.UI.CHARA_ICON, 500):
                raise ScreenNotShown(Report.GAME_NOT_SHOWN)
            if not Game.PhoneEXChecker():
                return False
            Game.OpenPhone()
    
        # in the phone now, either it was open already or it was just opened
        if Game.NoticeEXChecker():
            Click(Game.Phone.NOTICE_EX, 300)
            return True
        return False

    @classmethod
    def _HasMark(cls, tab: NoticeTab):
        return FindExclamation(tab.mark, 200, color=cls.EX_COLOR)

    @classmethod
    def _IsListShown(cls) -> bool:
        return bool(IsInScreen(cls.NEWS_SELECTED, 100) or IsInScreen(cls.NOTICES_SELECTED, 100))

    # Without the window there is no mark to see either, so it has to be there
    @classmethod
    def _IsClear(cls, tab: NoticeTab) -> bool:
        return cls._IsListShown() and (not cls._HasMark(tab))

    # Opens every unread card of the tab. False when its mark is still there at the end.
    @classmethod
    def _ResolveTab(cls, tab: NoticeTab) -> bool:
        if cls._IsClear(tab):
            return True
        if not ClickUntil(tab.mark, tab.selected, 1000, raiseOnTimeout=False):
            Logger.Log(f"{tab.name}: the tab did not open.", LogLevel.ERROR)
            return False
        Sleep(300)

        misses = 0
        for _ in range(cls.MAX_POSTS):
            if not cls._IsListShown():
                Logger.Log(f"{tab.name}: the notices window is gone.", LogLevel.ERROR)
                return False
            if not cls._HasMark(tab):
                return True
            found = cls._FindCard(tab)
            if not found:
                break
            if cls._ReadCard(tab, *found):
                misses = 0
                continue
            misses += 1
            if misses >= cls.MAX_MISSES:
                Logger.Log(f"{tab.name}: the mark at {found[1]} does not go away.", LogLevel.ERROR)
                break
        return cls._IsClear(tab)

    # The first visible unread card as (searched area, mark position), scrolling down to look for it.
    @classmethod
    def _FindCard(cls, tab: NoticeTab):
        while True:
            for area in tab.cardMarks:
                mark = area.Wait(100)
                if mark:
                    return area, mark
            if not cls._ScrollDown(tab):
                Logger.Log(f"{tab.name}: no unread card down to the end of the list.", LogLevel.DEBUG)
                return None

    @classmethod
    def _ReadCard(cls, tab: NoticeTab, area: PixelDef, mark: list) -> bool:
        Click([mark[0] - Offset.NOTICE_CARD_X.Get(), mark[1] + Offset.NOTICE_CARD_Y.Get()])
        if tab.opensPost and (not cls._ClosePost(tab)):
            return False

        start = TickCount()
        while (TickCount() - start) < cls.MARK_GONE_MS:
            if area.Wait(25) != mark:
                return True
            Sleep(25)
        return False

    # Esc would close the whole window, and so would a click here once the list's X is back in the arrow's place.
    @classmethod
    def _ClosePost(cls, tab: NoticeTab) -> bool:
        if not IsInScreen(cls.POST_BACK, cls.POST_TIMEOUT_MS):
            return False
        Sleep(cls.POST_SETTLE_MS)
        for _ in range(cls.BACK_ATTEMPTS):
            if not IsInScreen(cls.POST_BACK, 100):
                return False
            Click(cls.POST_BACK)
            if IsInScreen(tab.selected, 3000):
                Sleep(cls.LIST_SETTLE_MS)
                return True
        return False

    # False when the list is at its end.
    @classmethod
    def _ScrollDown(cls, tab: NoticeTab) -> bool:
        cards = tab.cards.Require()
        left, top = cards.GetTopLeftCoords()
        right, bottom = cards.GetBottomRightCoords()
        x = (left + right) // 2
        MouseMove(x, (top + bottom) // 2, 0)
        Sleep(100)

        before = ScrollShift.Capture(x, top, bottom)
        for _ in range(tab.notches):
            MouseWheel("WheelDown", 1)
            Sleep(cls.WHEEL_GAP_MS)
        after = ScrollShift.WaitSettled(x, top, bottom, before)
        change = sum(abs(old - new) for old, new in zip(before, after, strict=True)) / len(before)
        return change > ScrollShift.SETTLED_DIFF

    @classmethod
    def ResolveNotices(cls, leaveMenus: bool = True):
        Logger.Log(" ---> ResolveNotices Start", LogLevel.DEBUG)
        StatusOverlay.Step(Locale.Get("notice.step_opening"))
        try:
            if cls._CheckNotices():
                if IsInScreen(cls.BACKGROUND, 5000):
                    Logger.Log("Resolving all possible red exclamations marks.", LogLevel.DEBUG)
                    StatusOverlay.Step(Locale.Get("notice.step_claiming"))
                    # opening the tabs alone already clears many marks
                    Click(cls.NOTICES_EX, 300)
                    Click(cls.NEWS_EX, 300)
                    Sleep(300)
                    noticesClear = cls._ResolveTab(cls.NOTICES_TAB)
                    newsClear = cls._ResolveTab(cls.NEWS_TAB)
                    GlobalReport.AddItem("done", Report.NOTICES, "" if (noticesClear and newsClear) else Report.NOTICES_LEFT)
                else:
                    raise ScreenNotShown(Report.SCREEN_NOT_OPENED)
                StatusOverlay.Step(Locale.Get("step.back_to_game"))
            else:
                GlobalReport.AddItem("nothing", Report.NOTICES, Report.NOTHING_TO_CLAIM)
        except ScreenNotShown as notShown:
            Logger.Log(f"{Report.NOTICES}: {notShown}", LogLevel.ERROR)
            GlobalReport.AddItem("failed", Report.NOTICES, str(notShown))

        # Go back to InGame or Phone
        if leaveMenus:
            LeaveMenus()
        else: 
            Game.BackToPhone()
        Logger.Log(" <--- ResolveNotices End", LogLevel.DEBUG)
