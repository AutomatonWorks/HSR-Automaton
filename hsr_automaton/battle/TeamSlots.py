from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.capture.ScreenSnapshot import ScreenSnapshot
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.battle.TeamSetup import TeamSetup
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.reporting.Report import Report
from yorha import Sleep, TickCount

# =======================================
# The four characters of the team setup: an empty slot shows a grey plus
# =======================================


class TeamIncomplete(RuntimeError):
    """A team with an empty slot, which starts no fight; the text is the detail of its failed line."""


class TeamSlots:
    SETTLE_MS = 500
    TIMEOUT_MS = 5000

    # The arms are 183 to 193 in every channel
    PLUS_MIN = 165
    PLUS_MAX = 215
    PLUS_SPREAD = 25
    CONTRAST_MIN = 40

    # The middle of each plus
    SLOTS = [
        PixelDef("", Position.C, AspectRatio.U, "TeamSlots.SLOT_1", {
            Resolution.FHD: [679, 470, Offset.NONE],
            Resolution.QHD: [919, 626, Offset.NONE],
        }),
        PixelDef("", Position.C, AspectRatio.U, "TeamSlots.SLOT_2", {
            Resolution.FHD: [1087, 502, Offset.NONE],
            Resolution.QHD: [1463, 669, Offset.NONE],
        }),
        PixelDef("", Position.C, AspectRatio.U, "TeamSlots.SLOT_3", {
            Resolution.FHD: [1501, 520, Offset.NONE],
            Resolution.QHD: [2015, 694, Offset.NONE],
        }),
        PixelDef("", Position.C, AspectRatio.U, "TeamSlots.SLOT_4", {
            Resolution.FHD: [1878, 562, Offset.NONE],
            Resolution.QHD: [2518, 749, Offset.NONE],
        }),
    ]

    @classmethod
    def CountEmpty(cls) -> int:
        return sum(cls._IsEmpty(slot) for slot in cls.SLOTS)

    # Once two reads agree: the characters take a moment to appear after a change
    @classmethod
    def WaitForCount(cls) -> int:
        start = TickCount()
        count = cls.CountEmpty()
        while (TickCount() - start) < cls.TIMEOUT_MS:
            Sleep(cls.SETTLE_MS)
            lastCount = count
            count = cls.CountEmpty()
            if count == lastCount:
                break
        Logger.Log(f"Empty slots in the team: {count}", LogLevel.DEBUG)
        return count

    @classmethod
    def StopIncomplete(cls, count: int) -> None:
        # without a team in the settings only the screen tells which one it is
        team = TeamSetup.WantedTeam() or TeamSetup.ReadTeam()
        problem = Report.TeamLacks(team, count)
        Logger.Log(f"Combat skipped: {problem}", LogLevel.WARN)
        raise TeamIncomplete(problem)

    # Grey in all four arms, and darker between them
    @classmethod
    def _IsEmpty(cls, slot) -> bool:
        x, y = slot.Require().GetCoords()
        arm = Offset.TEAM_PLUS_ARM.Get()
        pixels = ScreenSnapshot.AreaPixels(x - arm - 2, y - arm - 2, (2 * arm) + 5, (2 * arm) + 5)[:, :, :3].astype(int)
        middle = arm + 2

        def Spot(dx, dy):
            return pixels[middle + dy - 1:middle + dy + 2, middle + dx - 1:middle + dx + 2].mean(axis=(0, 1))

        arms = [Spot(-arm, 0), Spot(arm, 0), Spot(0, -arm), Spot(0, arm)]
        isGrey = all((color.min() >= cls.PLUS_MIN) and (color.max() <= cls.PLUS_MAX)
                     and ((color.max() - color.min()) <= cls.PLUS_SPREAD) for color in arms)
        darkest = min(color.mean() for color in arms) - cls.CONTRAST_MIN
        between = [Spot(dx, dy).mean() for dx in (-arm, arm) for dy in (-arm, arm)]
        return isGrey and all(brightness <= darkest for brightness in between)
