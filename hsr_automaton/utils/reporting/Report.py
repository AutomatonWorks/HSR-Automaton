from automaton_commons.utils.reporting.ReportCore import ReportCore
from automaton_commons.utils.screen.ImageLoader import ImageLoader


class Report(ReportCore):
    def __init__(self):
        super().__init__()
        self._ResetQuickFarm()

    DAILIES = "Dailies"
    BATTLEPASS = "BattlePass"
    MAIL = "Mail"
    ASSIGNMENTS = "Assignments"
    NOTICES = "Notices"
    SUPPORT_REWARDS = "Support rewards"
    ACHIEVEMENTS = "Achievements"
    QUICK_FARM = "Quick Farm"
    MACRO = "Macro"

    ALREADY_CLAIMED = "already claimed"
    NOTHING_TO_CLAIM = "nothing to claim"
    NOTICES_LEFT = "some notices left"
    NO_COUPONS_USED = "no coupons used"

    DAILIES_ENERGY = "Do dailies and Trailblaze Power"
    DAILIES_ENERGY_PRESET = "Do dailies and Trailblaze Power (saved stage)"
    DAILIES_ONLY = "Do dailies"

    @staticmethod
    def Attempts(amount) -> str:
        return f"{amount} " + ("attempt" if (amount == 1) else "attempts")

    @staticmethod
    def Coupons(amount) -> str:
        return f"{amount} " + ("coupon" if (amount == 1) else "coupons")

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
            runsList = ", ".join(str(runPower) for runPower in runs)
            rows.append(cls.RowJson("Trailblaze Power", gameState.GetTrailblazePower()))
            rows.append(cls.RowJson("Attempts", gameState.GetAttempts()))
            rows.append(cls.RowJson("Runs", f"{len(runs)} ({runsList})"))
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

    def Clear(self) -> None:
        super().Clear()
        self._ResetQuickFarm()


GlobalReport = Report()
