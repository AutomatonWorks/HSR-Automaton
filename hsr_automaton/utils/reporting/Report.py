import re

from automaton_commons.utils.reporting.ReportCore import ReportCore
from automaton_commons.utils.screen.ImageLoader import ImageLoader


class ScreenNotShown(RuntimeError):
    """A claim whose screen never showed; the text is the detail of its failed line."""


class Report(ReportCore):
    def __init__(self):
        super().__init__()
        self._ResetQuickFarm()
        self._ResetCombat()

    DAILIES = "Dailies"
    BATTLEPASS = "BattlePass"
    MAIL = "Mail"
    ASSIGNMENTS = "Assignments"
    NOTICES = "Notices"
    SUPPORT_REWARDS = "Support rewards"
    ACHIEVEMENTS = "Achievements"
    QUICK_FARM = "Quick Farm"
    COMBAT = "Combat"
    ECHO_OF_WAR = "Echo of War"
    MACRO = "Macro"

    ALREADY_CLAIMED = "already claimed"
    NOTHING_TO_CLAIM = "nothing to claim"
    NOTICES_LEFT = "some notices left"
    GAME_NOT_SHOWN = "the game screen did not show up"
    SCREEN_NOT_OPENED = "its screen did not open"
    REWARDS_NOT_SHOWN = "its rewards did not show up"
    NO_COUPONS_USED = "no coupons used"
    NO_RUNS_DONE = "no runs done"
    NOT_ENOUGH_POWER = "nothing spent, not enough Trailblaze Power"
    WITHOUT_SUPPORT = "without a support character"
    WITHOUT_SAVE_FILE = "without a save file"

    DAILIES_ENERGY = "Do dailies and Trailblaze Power"
    DAILIES_ENERGY_PRESET = "Do dailies and Trailblaze Power (saved stage)"
    DAILIES_ONLY = "Do dailies"

    @staticmethod
    def Attempts(amount) -> str:
        return f"{amount} " + ("attempt" if (amount == 1) else "attempts")

    @staticmethod
    def Runs(amount) -> str:
        return f"{amount} " + ("run" if (amount == 1) else "runs")

    @staticmethod
    def Coupons(amount) -> str:
        return f"{amount} " + ("coupon" if (amount == 1) else "coupons")

    @staticmethod
    def Immersifiers(amount) -> str:
        return f"{amount} " + ("Immersifier" if (amount == 1) else "Immersifiers")

    # team is None when its number could not be read
    @staticmethod
    def TeamLacks(team, count) -> str:
        name = "the team" if (team is None) else f"team {team}"
        return f"no fight started, {name} lacks {count} " + ("character" if (count == 1) else "characters")

    # Report about what type of Combat will be done
    @staticmethod
    def SelectedCombat(ignoreAmount=0) -> str:
        from hsr_automaton.types.StageDatabase import StageDatabase
        from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase
        from hsr_automaton.types.State import State

        gameState = State.GetInstance()
        stageTypeDB = StageTypeDatabase.GetInstance()
        stageDB = StageDatabase.GetInstance()

        stageTypeID = gameState.GetStageTypeID()
        stageID = gameState.GetStageID()

        msg = "Selected combat for the following:\n"
        msg += ReportCore.listPrefix + "Stage Type: " + str(stageTypeDB.GetNameByID(stageTypeID)) + "\n"
        msg += ReportCore.listPrefix + "Stage: " + str(stageDB.GetNameByID(stageTypeID, stageID)) + "\n"
        if not ignoreAmount:
            msg += ReportCore.listPrefix + "Trailblaze Power: " + str(gameState.GetTrailblazePower())
            if gameState.GetQuickFarm():
                msg += "\n" + ReportCore.listPrefix + "Quick Farm: Enabled"
        return msg

    # Header of the report window: the stage artwork and the Trailblaze Power / attempts / runs rows
    @classmethod
    def CombatHeader(cls, ignoreAmount=0) -> dict:
        from hsr_automaton.types.StageDatabase import StageDatabase
        from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase
        from hsr_automaton.types.State import State

        gameState = State.GetInstance()
        stageDB = StageDatabase.GetInstance()

        stageTypeID = gameState.GetStageTypeID()
        stageID = gameState.GetStageID()

        rows = []
        if not ignoreAmount:
            runs = gameState.GetRuns()
            attemptCost = stageDB.GetEnergyStepByType(stageTypeID)
            immersifiers = min(gameState.GetAttempts(), stageDB.ImmersifiersFor(stageTypeID))
            runsText = f"{len(runs)} ({", ".join(cls._RunCosts(runs, attemptCost, immersifiers))})"
            runsRow = cls.RowJson("Runs", runsText)
            if immersifiers > 0:
                rows.append(cls.RowJson("Immersifiers", immersifiers) | cls._IconJson(f"{immersifiers} {{icon}}"))
                runsRow |= cls._IconJson(re.sub(r"(\d+) Immersifiers?", r"\1 x {icon}", runsText))
            rows.append(cls.RowJson("Trailblaze Power", gameState.GetTrailblazePower() - (immersifiers * attemptCost)))
            rows.append(cls.RowJson("Attempts", gameState.GetAttempts()))
            rows.append(runsRow)
            if gameState.GetQuickFarm():
                rows.append(cls.RowJson("Quick Farm", "Enabled"))

        image = ""
        try:
            image = ImageLoader.Get(stageDB.GetImageByIDs(stageTypeID, stageID) + ".png")
        except Exception:
            pass

        return {
            "image": image,
            "heading": stageDB.GetNameByID(stageTypeID, stageID),
            "subheading": StageTypeDatabase.GetInstance().GetNameByID(stageTypeID),
            "rows": rows,
        }

    # What each run costs. The game spends the Immersifiers first: "3 Immersifiers + 1 x 40", then "240"
    @staticmethod
    def _RunCosts(runs, attemptCost, immersifiers) -> list[str]:
        costs = []
        for runPower in runs:
            attempts = runPower // attemptCost
            paid = min(immersifiers, attempts)
            immersifiers -= paid
            if paid == 0:
                costs.append(str(runPower))
                continue
            powerPart = f" + {attempts - paid} x {attemptCost}" if (attempts > paid) else ""
            costs.append(Report.Immersifiers(paid) + powerPart)
        return costs

    # For the windows: the value with the picture of the Immersifier at {icon}
    @staticmethod
    def _IconJson(iconValue) -> dict:
        try:
            return {"icon": ImageLoader.Get("refill/Immersifier.png"), "iconValue": iconValue}
        except Exception:
            return {}

    @staticmethod
    def RowJson(label, value) -> dict:
        return {"label": label, "value": str(value)}

    # The single Quick Farm item, updated in place after every farm like ZZZ's Combat item
    def StartQuickFarm(self) -> None:
        if self.quickFarmEntry is None:
            self.quickFarmEntry = self.AddItem("nothing", Report.QUICK_FARM)
            self._RefreshQuickFarm()

    def AddQuickFarm(self, attempts, coupons) -> None:
        self.StartQuickFarm()
        self.quickFarmAttempts += attempts
        self.quickFarmCoupons += coupons
        self.couponsLeft = None
        self._RefreshQuickFarm()

    def SetCouponsLeft(self, coupons) -> None:
        self.couponsLeft = coupons
        self._RefreshQuickFarm()

    def _RefreshQuickFarm(self) -> None:
        if self.quickFarmEntry is None:
            return
        parts = [Report.NO_COUPONS_USED]
        if self.quickFarmAttempts > 0:
            parts = [Report.Attempts(self.quickFarmAttempts), Report.Coupons(self.quickFarmCoupons)]
        if self.couponsLeft is not None:
            parts.append(f"{self.couponsLeft} left")
        self.quickFarmEntry["status"] = "done" if (self.quickFarmAttempts > 0) else "nothing"
        self.quickFarmEntry["detail"] = ", ".join(parts)

    def _ResetQuickFarm(self) -> None:
        self.quickFarmEntry = None
        self.quickFarmAttempts = 0
        self.quickFarmCoupons = 0
        self.couponsLeft = None

    # The single Combat item, created when the first fight starts and updated in place
    def StartCombat(self) -> None:
        if self.combatEntry is None:
            self.combatEntry = self.AddItem("nothing", Report.COMBAT, Report.NO_RUNS_DONE)

    # power is all the run cost, a refill included. 0 leaves it out.
    def AddCombatRun(self, attempts, power, immersifiers=0) -> None:
        self.combatRuns += 1
        self.combatAttempts += attempts
        self.combatPower += power
        self.combatImmersifiers += immersifiers
        self._RefreshCombat()

    def _RefreshCombat(self) -> None:
        self.StartCombat()
        parts = []
        if self.combatRuns > 0:
            parts += [Report.Runs(self.combatRuns), Report.Attempts(self.combatAttempts)]
            if self.combatImmersifiers > 0:
                parts.append(Report.Immersifiers(self.combatImmersifiers))
            if self.combatPower > 0:
                parts.append(f"{self.combatPower} Trailblaze Power")
            if self.refilledPower > 0:
                parts.append(f"{self.refilledPower} of it from the reserve")
            if self.refilledFuel > 0:
                parts.append(f"{self.refilledFuel} Fuel")
            if self.isSupportMissing:
                parts.append(Report.WITHOUT_SUPPORT)
            if self.isSaveFileMissing:
                parts.append(Report.WITHOUT_SAVE_FILE)
        self.combatEntry["status"] = "failed" if self.combatProblems else "done"
        self.combatEntry["detail"] = ", ".join(parts + self.combatProblems)

    # Too little power is no error. Runs that were won before it say enough.
    def LackPower(self) -> None:
        self.StartCombat()
        if (self.combatRuns == 0) and (not self.combatProblems):
            self.combatEntry["detail"] = Report.NOT_ENOUGH_POWER

    # Stays behind the runs that were won, also behind later ones: the weekly Echo of War comes before the saved stage
    def SkipCombat(self, problem) -> None:
        self.combatProblems.append(problem)
        self._RefreshCombat()

    def LoseCombat(self, stageTypeName, defeats) -> None:
        self.SkipCombat(f"gave up on {stageTypeName} after {defeats} " + ("defeat" if (defeats == 1) else "defeats"))

    # Shown with the run it was for, once that is won
    def AddRefill(self, reserved, fuel) -> None:
        self.refilledPower += reserved
        self.refilledFuel += fuel

    # Shown with the runs once one is won
    def MissSupport(self) -> None:
        self.isSupportMissing = True

    # The same for Ornament Extraction, whose team is weaker without one
    def MissSaveFile(self) -> None:
        self.isSaveFileMissing = True

    def _ResetCombat(self) -> None:
        self.isSupportMissing = False
        self.isSaveFileMissing = False
        self.combatEntry = None
        self.combatRuns = 0
        self.combatAttempts = 0
        self.combatPower = 0
        self.combatImmersifiers = 0
        self.combatProblems = []
        self.refilledPower = 0
        self.refilledFuel = 0

    def Clear(self) -> None:
        super().Clear()
        self._ResetQuickFarm()
        self._ResetCombat()


GlobalReport = Report()
