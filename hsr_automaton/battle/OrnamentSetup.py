import numpy as np

from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import Click, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.AccountSettings import AccountSettings
from automaton_commons.utils.macros.DryRun import DryRun
from hsr_automaton.battle.BattleScreen import BattleScreen
from hsr_automaton.battle.LineupList import LineupList
from hsr_automaton.battle.SupportSetup import SupportSetup
from hsr_automaton.battle.TeamSlots import TeamIncomplete
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.reporting.Report import Report
from yorha import Sleep, TickCount

# =======================================
# Ornament Extraction picks its team on the stage screen itself, in a panel on the left
# =======================================


class OrnamentPanel:
    TIMEOUT_MS = 5000
    CLICK_MS = 1500
    SETTLE_MS = 500
    POLL_MS = 100

    # The X of the stage screen. While a panel is open an arrow stands there, white where the X is not.
    STAGE_X = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "OrnamentPanel.STAGE_X", {
        Resolution.FHD: [2502, 66, Offset.NONE],
        Resolution.QHD: [3362, 88, Offset.NONE],
    })
    BACK = PixelDef("0xFFFFFF", Position.R, AspectRatio.U, "OrnamentPanel.BACK", {
        Resolution.FHD: [2519, 66, Offset.NONE],
        Resolution.QHD: [3385, 88, Offset.NONE],
    })
    # White while selected. The support list has neither.
    CATALOG_TAB = PixelDef("0xE5E4E4", Position.L, AspectRatio.U, "OrnamentPanel.CATALOG_TAB", {
        Resolution.FHD: [49, 88, Offset.NONE],
        Resolution.QHD: [65, 118, Offset.NONE],
    })
    PRESET_TAB = PixelDef("0xE5E4E4", Position.L, AspectRatio.U, "OrnamentPanel.PRESET_TAB", {
        Resolution.FHD: [308, 88, Offset.NONE],
        Resolution.QHD: [410, 118, Offset.NONE],
    })

    @classmethod
    def IsStageShown(cls) -> bool:
        return cls.IsLit(cls.STAGE_X)

    @classmethod
    def IsTeamShown(cls) -> bool:
        return cls.IsLit(cls.CATALOG_TAB) or cls.IsLit(cls.PRESET_TAB)

    @classmethod
    def IsPresetShown(cls) -> bool:
        return cls.IsLit(cls.PRESET_TAB)

    @classmethod
    def IsSupportShown(cls) -> bool:
        return cls.IsLit(cls.BACK) and (not cls.IsStageShown()) and (not cls.IsTeamShown())

    # Esc keeps the team and the support. It never goes out on the stage screen, which it would leave.
    @classmethod
    def Close(cls) -> None:
        start = TickCount()
        while (TickCount() - start) < (2 * cls.TIMEOUT_MS):
            if cls.IsStageShown():
                return
            if cls.IsLit(cls.BACK):
                SendKey("esc")
            cls.WaitUntil(cls.IsStageShown, cls.CLICK_MS)
        BattleScreen.StopOnUnknownScreen()

    # Always clicks once, also when isShown is true before
    @classmethod
    def ClickUntilShown(cls, button, isShown, settleMs=SETTLE_MS) -> None:
        start = TickCount()
        while (TickCount() - start) < cls.TIMEOUT_MS:
            Click(button)
            BattleScreen.MouseAway()
            if cls.WaitUntil(isShown, cls.CLICK_MS):
                Sleep(settleMs)
                return
        BattleScreen.StopOnUnknownScreen()

    @classmethod
    def WaitUntil(cls, condition, timeoutMs) -> bool:
        start = TickCount()
        while (TickCount() - start) < timeoutMs:
            if condition():
                return True
            Sleep(cls.POLL_MS)
        return False

    @staticmethod
    def IsLit(pixelDef) -> bool:
        return bool(pixelDef.Wait(25, BattleScreen.BUTTON_VARIATION))


class OrnamentTeam:
    # not DefaultTeam: this mode has its own list of lineups
    KEY = "OrnamentTeam"
    MAX_TEAM = 12

    # brightness of the icon of an empty slot, and of the plain background beside it
    ICON_MIN = 215
    ICON_SPREAD = 6
    BACKGROUND_MAX = 50
    # measured 67 and more between two characters, 0 for the same one
    PORTRAIT_CHANGE = 20

    # The middle of each round portrait
    SLOTS = [
        PixelDef("", Position.L, AspectRatio.U, "OrnamentTeam.SLOT_1", {
            Resolution.FHD: [657, 818, Offset.NONE],
            Resolution.QHD: [876, 1090, Offset.NONE],
        }),
        PixelDef("", Position.L, AspectRatio.U, "OrnamentTeam.SLOT_2", {
            Resolution.FHD: [749, 818, Offset.NONE],
            Resolution.QHD: [998, 1090, Offset.NONE],
        }),
        PixelDef("", Position.L, AspectRatio.U, "OrnamentTeam.SLOT_3", {
            Resolution.FHD: [841, 818, Offset.NONE],
            Resolution.QHD: [1121, 1090, Offset.NONE],
        }),
        PixelDef("", Position.L, AspectRatio.U, "OrnamentTeam.SLOT_4", {
            Resolution.FHD: [933, 818, Offset.NONE],
            Resolution.QHD: [1244, 1090, Offset.NONE],
        }),
    ]

    # An invalid number is the first lineup
    @classmethod
    def WantedTeam(cls) -> int:
        return IniValidator.ValidateNumberOption(AccountSettings.Read(cls.KEY, 1), cls.MAX_TEAM, 1) or 1

    # The click puts in the own characters, whether the lineup was already enabled or held a support
    @classmethod
    def Select(cls) -> None:
        StatusOverlay.Step(Locale.Get("battle.step_team"))
        OrnamentPanel.ClickUntilShown(cls.SLOTS[0], OrnamentPanel.IsTeamShown)
        if not OrnamentPanel.IsPresetShown():
            OrnamentPanel.ClickUntilShown(OrnamentPanel.PRESET_TAB, OrnamentPanel.IsPresetShown, 0)
        wantedTeam = cls.WantedTeam()
        lineups = LineupList()
        if not lineups.WaitForCards():
            BattleScreen.StopOnUnknownScreen()
        card = lineups.FindNumber(wantedTeam)
        if card is None:
            raise RuntimeError(Locale.Get("battle.lineup_missing").replace("{team}", str(wantedTeam)))
        before = cls._Portraits()
        OrnamentPanel.ClickUntilShown(lineups.ClickSpot(card), lambda: cls._IsPicked(lineups, card, before), 0)
        if not lineups.IsEnabled(card):
            Logger.Log(f"Lineup {wantedTeam} differs from its saved characters, like a Trailblazer on another path", LogLevel.WARN)
        Logger.Log(f"Lineup {wantedTeam} is selected", LogLevel.INFO)
        OrnamentPanel.Close()

    # The message only comes for a lineup that is in already, any other one changes the portraits at once
    @classmethod
    def _IsPicked(cls, lineups, card, before) -> bool:
        changes = [np.abs(now - then).mean() for now, then in zip(cls._Portraits(), before)]
        return bool(max(changes) > cls.PORTRAIT_CHANGE) or lineups.IsEnabled(card) or lineups.IsMessageShown()

    @classmethod
    def _Portraits(cls) -> list:
        side = Offset.ORNAMENT_SLOT_SIDE.Get()
        size = (2 * side) + 1
        spots = [slot.Require().GetCoords() for slot in cls.SLOTS]
        return [ScreenSnapshot.AreaPixels(x - side, y - side, size, size)[:, :, :3].astype(int) for x, y in spots]

    # Once two reads agree
    @classmethod
    def CountEmpty(cls) -> int:
        count = None
        start = TickCount()
        while (TickCount() - start) < OrnamentPanel.TIMEOUT_MS:
            lastCount = count
            count = sum(cls._IsEmpty(slot) for slot in cls.SLOTS)
            if count == lastCount:
                break
            Sleep(OrnamentPanel.SETTLE_MS)
        Logger.Log(f"Empty slots in the lineup: {count}", LogLevel.DEBUG)
        return count

    # A light grey icon in the middle, nothing left and right of it
    @classmethod
    def _IsEmpty(cls, slot) -> bool:
        x, y = slot.Require().GetCoords()
        side = Offset.ORNAMENT_SLOT_SIDE.Get()
        row = ScreenSnapshot.AreaPixels(x - side, y, (2 * side) + 1, 1)[0, :, :3].astype(int)
        icon = row[side]
        isIcon = (icon.min() >= cls.ICON_MIN) and ((icon.max() - icon.min()) <= cls.ICON_SPREAD)
        return bool(isIcon and (max(row[0].max(), row[-1].max()) <= cls.BACKGROUND_MAX))


class OrnamentSupport(SupportSetup):
    SUPPORT_BTN = PixelDef("0x368646", Position.L, AspectRatio.U, "OrnamentSupport.SUPPORT_BTN", {
        Resolution.FHD: [773, 895, Offset.NONE],
        Resolution.QHD: [1030, 1193, Offset.NONE],
    })
    # The left end of the green "Support" under a portrait
    TAGS = [
        PixelDef("0x43915A", Position.L, AspectRatio.U, f"OrnamentSupport.TAG_{slot}", {
            Resolution.FHD: [fhdX, 854, Offset.NONE],
            Resolution.QHD: [qhdX, 1139, Offset.NONE],
        }) for slot, fhdX, qhdX in ((1, 629, 838), (2, 720, 960), (3, 812, 1083), (4, 905, 1206))
    ]
    LAST_SLOT = OrnamentTeam.SLOTS[3]

    # The panel shows the support in the team right away, there is no Confirm
    @classmethod
    def _IsListShown(cls) -> bool:
        return OrnamentPanel.IsSupportShown()

    @classmethod
    def _IsPicked(cls) -> bool:
        return any(tag.Wait(25, BattleScreen.BUTTON_VARIATION) for tag in cls.TAGS)

    @classmethod
    def _Confirm(cls, isTeamSetup) -> None:
        OrnamentPanel.Close()

    # Esc does not bring back the last slot that was emptied for the support
    @classmethod
    def _Leave(cls, isTeamSetup) -> None:
        OrnamentPanel.Close()
        OrnamentTeam.Select()


class OrnamentSetup:
    # Start Challenge is on the stage screen, no team setup comes after it
    START_BTN = PixelDef("0xE5E4E2", Position.R, AspectRatio.U, "OrnamentSetup.START_BTN", {
        Resolution.FHD: [2478, 983, Offset.NONE],
        Resolution.QHD: [3330, 1310, Offset.NONE],
    })

    # From the stage screen with its attempts set
    @classmethod
    def Start(cls) -> None:
        Logger.Log("--> OrnamentSetup.Start", LogLevel.DEBUG)
        cls.Prepare()
        DryRun.End("start a fight that costs Immersifiers or Trailblaze Power", cls.START_BTN)
        BattleScreen.Press(cls.START_BTN)

    # The lineup and the support of the account's settings
    @classmethod
    def Prepare(cls) -> None:
        OrnamentTeam.Select()
        emptySlots = OrnamentTeam.CountEmpty()
        # a support fills one empty slot at most
        if (emptySlots <= 1) and (OrnamentSupport.Mode() != OrnamentSupport.NONE):
            OrnamentSupport.Pick(OrnamentPanel.IsStageShown, emptySlots == 0)
            emptySlots = OrnamentTeam.CountEmpty()
        if emptySlots > 0:
            problem = Report.TeamLacks(None, emptySlots)
            Logger.Log(f"Combat skipped: {problem}", LogLevel.WARN)
            raise TeamIncomplete(problem)
