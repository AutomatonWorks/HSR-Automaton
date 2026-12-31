from automaton_commons.gui.overlay.StatusOverlay import StatusOverlay
from automaton_commons.i18n.Locale import Locale
from automaton_commons.LibCommon import SendKey
from automaton_commons.remote.Uninterruptible import IsHeld, Uninterruptible
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.LastCounts import LastCounts
from hsr_automaton.battle.Battle import Battle
from hsr_automaton.battle.modes.QuickFarm import QuickFarm
from hsr_automaton.battle.OrnamentArena import OrnamentArena
from hsr_automaton.battle.OrnamentSetup import OrnamentPanel, OrnamentSetup
from hsr_automaton.battle.PostBattle import PostBattle
from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
from hsr_automaton.stage_select.EchoAttempts import EchoAttempts
from hsr_automaton.stage_select.StageRefill import StageRefill
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.power.CouponPlan import CouponPlan
from hsr_automaton.utils.reporting.Report import GlobalReport
from yorha import Checkpoint, Sleep, TickCount

# Survival Index option of each stage type, as the guide lists them
_OPTION_OF_TYPE = {
    StageType.ORNAMENT_EXTRACTION: SurvivalIndexOption.ORNAMENT_EXTRACTION,
    StageType.CALYX_GOLD: SurvivalIndexOption.CALYX_GOLD,
    StageType.CALYX_CRIMSON: SurvivalIndexOption.CALYX_CRIMSON,
    StageType.STAGNANT_SHADOW: SurvivalIndexOption.STAGNANT_SHADOW,
    StageType.CAVERN_OF_CORROSION: SurvivalIndexOption.CAVERN_OF_CORROSION,
    StageType.ECHO_OF_WAR: SurvivalIndexOption.ECHO_OF_WAR,
}


class StageSelect(StageRefill):
    # of one run, like ZZZ's rewinds
    MAX_RETRIES = 3
    WORLD_TIMEOUT_MS = 60000

    # =======================================
    # StageTypeSelect
    # =======================================

    @classmethod
    def Orchestrator(cls):
        gameState = State.GetInstance()

        selectedTypeID = int(gameState.GetStageTypeID())
        selectedStageID = int(gameState.GetStageID())
        selectedAttempts = gameState.GetAttempts()
        selectedRuns = gameState.GetRuns()
        firstRunPower = selectedRuns[0]

        stageTypeName = StageTypeDatabase.GetInstance().GetNameByID(selectedTypeID)
        stageName = StageDatabase.GetInstance().GetNameByID(selectedTypeID, selectedStageID)
        Logger.Log(f"Combat for: {stageName}({selectedStageID}) in {stageTypeName}({selectedTypeID}) is being done.",
                   LogLevel.INFO)
        Logger.Log(f"Attempts: {selectedAttempts} - Runs: {len(selectedRuns)} - First run power: {firstRunPower}",
                   LogLevel.INFO)

        farmed, isDone = cls.RunQuickFarm(selectedTypeID, selectedStageID, selectedAttempts, gameState.GetQuickFarm())
        # coupons only farm what the power covers, the planned refill is still to be fought
        if isDone and (gameState.GetRefillBudget().IsEmpty() or (farmed >= selectedAttempts) or IsHeld()):
            return

        if not cls.SelectStage(selectedTypeID, selectedStageID):
            return
        cls.RunFights(selectedTypeID, gameState.GetMaxAttempts(), selectedAttempts - farmed)

    # The saved stage: as many attempts as the power covers
    @classmethod
    def OrchestratorUntilExhausted(cls):
        gameState = State.GetInstance()

        selectedTypeID = int(gameState.GetStageTypeID())
        selectedStageID = int(gameState.GetStageID())
        stageDB = StageDatabase.GetInstance()

        if not StageTypeDatabase.GetInstance().PresetAllowed(selectedTypeID):
            GlobalReport.AlertOrError(Locale.Get("stage_select.preset_echo_of_war"))
            return

        if cls.RunQuickFarm(selectedTypeID, selectedStageID)[1]:
            return

        if not cls.SelectStage(selectedTypeID, selectedStageID):
            return
        cls.RunFights(selectedTypeID, stageDB.UnitsPerRun(selectedTypeID, selectedStageID))

    # All attempts left this week on one boss. None left is no error: they can have been played by hand.
    @classmethod
    def FarmEchoOfWar(cls, stageID) -> None:
        cls._OpenStageList(StageType.ECHO_OF_WAR)
        left = EchoAttempts.CheckList()
        if left == 0:
            return
        Guide.ClickOnStage(StageType.ECHO_OF_WAR, stageID)
        cls.RunFights(StageType.ECHO_OF_WAR, StageDatabase.GetInstance().UnitsPerRun(StageType.ECHO_OF_WAR, stageID), left)

    # Fights from the stage screen until the wanted attempts are done, None means all the power covers.
    # attemptsPerRun is the most one run may take.
    @classmethod
    def RunFights(cls, selectedTypeID, attemptsPerRun, wantedAttempts=None) -> None:
        isRefillPlanned = not State.GetInstance().GetRefillBudget().IsEmpty()
        cls._fightRefill = None
        attempts = cls.PrepareRun(selectedTypeID, attemptsPerRun, wantedAttempts)
        if attempts == 0:
            return
        GlobalReport.StartCombat()
        with Uninterruptible("Farming"):
            try:
                cls._FightUntilDone(selectedTypeID, attemptsPerRun, wantedAttempts, attempts)
            except Exception:
                if isRefillPlanned:
                    cls._RecoverQuickRefill(selectedTypeID)
                raise
            if isRefillPlanned:
                cls._LeaveQuickRefillOff(selectedTypeID)

    @staticmethod
    def _StartFight(selectedTypeID) -> None:
        if selectedTypeID == StageType.ORNAMENT_EXTRACTION:
            OrnamentSetup.Start()
        else:
            Battle.Start()

    # Challenge is next, with the attempts of the first run set
    @classmethod
    def _FightUntilDone(cls, selectedTypeID, attemptsPerRun, wantedAttempts, attempts) -> None:
        attemptsDone = 0
        defeats = 0
        cls._StartFight(selectedTypeID)
        while True:
            Checkpoint()
            if not cls._WaitForResult(selectedTypeID):
                defeats += 1
                attempts = cls._PrepareRetry(selectedTypeID, attemptsPerRun, attempts, defeats)
                if attempts == 0:
                    return
                cls._StartFight(selectedTypeID)
                continue
            defeats = 0
            cls._fightRefill = None
            attemptsDone += attempts
            immersifiers = cls._PaidByImmersifiers(selectedTypeID, attempts)
            power = (attempts - immersifiers) * StageDatabase.GetInstance().GetEnergyStepByType(selectedTypeID)
            GlobalReport.AddCombatRun(attempts, power, immersifiers)
            # the last fight of a run reads no more
            if immersifiers > 0:
                LastCounts.Record("immersifiers", cls._immersifiers - immersifiers)
            if selectedTypeID == StageType.ECHO_OF_WAR:
                EchoAttempts.AddUsed(attempts)
            attemptsLeft = None if (wantedAttempts is None) else (wantedAttempts - attemptsDone)
            nextAttempts, isRefillNeeded = cls._AttemptsAfterFight(selectedTypeID, attemptsPerRun, attemptsLeft, attempts)
            # only the stage screen shows what a refill takes and what is left of the week
            isStageScreenNeeded = isRefillNeeded or (selectedTypeID == StageType.ECHO_OF_WAR)
            if (nextAttempts > 0) and (nextAttempts == attempts) and (not isStageScreenNeeded):
                PostBattle.OneMoreTime()
                continue
            PostBattle.Exit()
            attempts = cls._PrepareNext(selectedTypeID, attemptsPerRun, nextAttempts) if (nextAttempts > 0) else 0
            if attempts == 0:
                return
            cls._StartFight(selectedTypeID)

    @staticmethod
    def _WaitForResult(selectedTypeID) -> bool:
        if selectedTypeID == StageType.ORNAMENT_EXTRACTION:
            OrnamentArena.StartFight()
        return Battle.WaitForResult()

    @classmethod
    def _PrepareNext(cls, selectedTypeID, attemptsPerRun, nextAttempts) -> int:
        cls._ReturnToStage(selectedTypeID)
        return cls.PrepareRun(selectedTypeID, attemptsPerRun, nextAttempts)

    # A fight of Ornament Extraction ends in the open world, the others lead back to their stage screen
    @classmethod
    def _ReturnToStage(cls, selectedTypeID) -> None:
        if selectedTypeID != StageType.ORNAMENT_EXTRACTION:
            return
        start = TickCount()
        while (TickCount() - start) < cls.WORLD_TIMEOUT_MS:
            if OrnamentPanel.IsStageShown():
                return
            if IsInScreen(Game.UI.CHARA_ICON, 200):
                # a defeat may lead to the arena, whose exit door may show a moment after this icon
                Sleep(OrnamentArena.SETTLE_MS)
                OrnamentArena.Leave()
                cls.SelectStage(selectedTypeID, int(State.GetInstance().GetStageID()))
                return
        raise RuntimeError("Neither the open world nor the stage screen came after the fight.")

    # From the defeat screen to the stage screen. A defeat costs nothing, so the same run is set again. Returns its
    # attempts, 0 when there is none: the reason is in the report then.
    @classmethod
    def _PrepareRetry(cls, selectedTypeID, attemptsPerRun, lostAttempts, defeats) -> int:
        PostBattle.LeaveDefeat()
        if (defeats > cls.MAX_RETRIES) or IsHeld():
            Logger.Log(f"Defeated {defeats} times: giving up", LogLevel.WARN)
            GlobalReport.LoseCombat(StageTypeDatabase.GetInstance().GetNameByID(selectedTypeID), defeats)
            return 0
        Logger.Log(f"Defeated: retry {defeats}/{cls.MAX_RETRIES}", LogLevel.WARN)
        cls._ReturnToStage(selectedTypeID)
        if selectedTypeID == StageType.ECHO_OF_WAR:
            EchoAttempts.ReadStage()
        else:
            cls.RequireStageScreen(selectedTypeID)
        cls.ReturnRefill()
        return cls.PrepareRun(selectedTypeID, attemptsPerRun, lostAttempts)

    # After an error: only on the stage screen, or the team setup right in front of it. The error itself is raised on.
    @classmethod
    def _RecoverQuickRefill(cls, selectedTypeID) -> None:
        try:
            if selectedTypeID == StageType.ORNAMENT_EXTRACTION:
                # its stage screen has a Start Challenge too, so it would pass for the team setup
                if OrnamentPanel.IsTeamShown() or OrnamentPanel.IsSupportShown():
                    OrnamentPanel.Close()
            elif Battle.IsTeamSetup():
                SendKey("Esc")
            hasSlider = True
            if selectedTypeID == StageType.ECHO_OF_WAR:
                left = EchoAttempts.ReadStage()
                if left is None:
                    raise RuntimeError("not on the stage screen")
                hasSlider = (left > 1)
            if hasSlider:
                cls.RequireStageScreen(selectedTypeID)
            cls.DisableQuickRefill(hasSlider)
        except Exception as error:
            Logger.Log(f"Quick Trailblaze Power Refill may still be on in the game: {error}", LogLevel.WARN)

    # On the stage screen after the last fight: the game remembers the switch for whoever plays next
    @classmethod
    def _LeaveQuickRefillOff(cls, selectedTypeID) -> None:
        hasSlider = True
        if selectedTypeID == StageType.ECHO_OF_WAR:
            left = EchoAttempts.CheckStage()
            hasSlider = (left != 1)
            if left == 0:
                # the switch is gone here, but it is the same one on every stage
                BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
                selectedTypeID = StageType.CALYX_GOLD
                cls.SelectStage(selectedTypeID, 1)
        cls._ReturnToStage(selectedTypeID)
        if hasSlider:
            cls.RequireStageScreen(selectedTypeID)
        cls.DisableQuickRefill(hasSlider)

    # On the result screen, which shows the power that is left: the size of the next run, 0 ends the farming, and
    # whether it needs a refill. attemptsLeft None means all the power covers.
    @classmethod
    def _AttemptsAfterFight(cls, selectedTypeID, attemptsPerRun, attemptsLeft, lastAttempts) -> tuple[int, bool]:
        if selectedTypeID == StageType.ECHO_OF_WAR:
            attemptsLeft = min(attemptsLeft, EchoAttempts.Left())
        if attemptsLeft == 0:
            return 0, False
        if IsHeld():
            Logger.Log(f"--- Run time limit reached: stopping after a run of {lastAttempts} attempts", LogLevel.WARN)
            return 0, False
        affordable = covered = cls.AffordableAttempts(selectedTypeID)
        budget = State.GetInstance().GetRefillBudget()
        if (attemptsLeft is not None) and (covered < attemptsLeft):
            if not budget.IsEmpty():
                covered = cls.AffordableAttempts(selectedTypeID, budget.Power())
            if covered < attemptsLeft:
                Logger.Log(f"Only {covered} of {attemptsLeft} attempts are covered by the current power.", LogLevel.WARN)
        attempts = covered if (attemptsLeft is None) else min(attemptsLeft, covered)
        if attempts == 0:
            return 0, False
        # the same size again as long as it fits: that is One More Time
        nextAttempts = lastAttempts
        if attempts < lastAttempts:
            nextAttempts = StageDatabase.GetInstance().FirstRunAttempts(attempts, attemptsPerRun)
        return nextAttempts, (nextAttempts > affordable)

    # Farms the stage with coupons where the game allows it. choice is the picker's toggle, None lets the lock decide.
    # Returns the attempts farmed and whether nothing is left to fight.
    @classmethod
    def RunQuickFarm(cls, selectedTypeID, selectedStageID, wantedAttempts=None, choice=None) -> tuple[int, bool]:
        plan = CouponPlan(choice)
        if not (StageTypeDatabase.GetInstance().AllowsQuickFarm(selectedTypeID) and plan.isWanted):
            return 0, False
        cls._OpenStageList(selectedTypeID)
        openButton = [Guide.QUICK_FARM_BTN.Require().GetCoords()[0],
                      Guide.LocateStageButtons(selectedTypeID, selectedStageID)]
        with Uninterruptible("Farming"):
            farmed, isDone = QuickFarm.DoQuickFarm(selectedTypeID, openButton, plan, wantedAttempts)
        # only a reopened guide has its lists back at the top
        BackToScreen(Game.UI.CHARA_ICON, 10, 1000, 400)
        return farmed, isDone

    # Sets the first run of the wanted attempts on the opened stage, of fewer when the power does not cover them.
    # None means all the power covers. Returns the attempts set, 0 when the stage cannot be run: the reason is in
    # the report then.
    @classmethod
    def PrepareRun(cls, selectedTypeID, attemptsPerRun, wantedAttempts) -> int:
        StatusOverlay.Step(Locale.Get("stage_select.step_attempts"))
        hasSlider = True
        if selectedTypeID == StageType.ECHO_OF_WAR:
            left = EchoAttempts.CheckStage()
            if left == 0:
                return cls._CannotRun("stage_select.no_echo_attempts")
            wantedAttempts = min(wantedAttempts, left)
            # the last attempt of the week has nothing to set
            hasSlider = (left > 1)
        if hasSlider:
            cls.RequireStageScreen(selectedTypeID)

        affordable = cls.AffordableAttempts(selectedTypeID)
        if wantedAttempts is None:
            wantedAttempts = affordable
        covered = min(wantedAttempts, cls.RefillAttempts(selectedTypeID, wantedAttempts, affordable))
        attempts = StageDatabase.GetInstance().FirstRunAttempts(covered, attemptsPerRun) if (covered > 0) else 0
        if attempts > affordable:
            try:
                cls.EnableQuickRefill(selectedTypeID, hasSlider)
                if hasSlider:
                    cls.SelectAttempts(selectedTypeID, attempts)
                cls.TakeRefill(selectedTypeID, attempts, hasSlider)
            except Exception:
                cls.DisableQuickRefill(hasSlider)
                raise
            return attempts

        cls.DisableQuickRefill(hasSlider)
        if attempts == 0:
            Logger.Log("Not enough Trailblaze Power for one attempt.", LogLevel.INFO)
            GlobalReport.LackPower()
            return 0
        if covered < wantedAttempts:
            Logger.Log(f"Only {covered} of {wantedAttempts} attempts are covered by the current power.", LogLevel.WARN)
        if hasSlider:
            cls.SelectAttempts(selectedTypeID, attempts)
        return attempts

    @staticmethod
    def _CannotRun(messageKey) -> int:
        problem = Locale.Get(messageKey)
        Logger.Log(problem, LogLevel.ERROR)
        GlobalReport.AddItem("error", problem)
        return 0

    # =======================================
    # SelectStage
    # =======================================
    # False when the stage cannot be run: the reason is in the report then
    @classmethod
    def SelectStage(cls, selectedTypeID, selectedStageID) -> bool:
        Logger.Log("--> SelectStage Start", LogLevel.INFO)
        cls._OpenStageList(selectedTypeID)
        if (selectedTypeID == StageType.ECHO_OF_WAR) and (EchoAttempts.CheckList() == 0):
            cls._CannotRun("stage_select.no_echo_attempts")
            return False
        Guide.ClickOnStage(selectedTypeID, selectedStageID)
        Logger.Log("<-- SelectStage End", LogLevel.DEBUG)
        return True

    @classmethod
    def _OpenStageList(cls, selectedTypeID):
        StatusOverlay.Step(Locale.Get("stage_select.step_selecting"))
        Guide.OpenOnTab(GuideTab.SURVIVAL_INDEX)
        if selectedTypeID not in _OPTION_OF_TYPE:
            raise RuntimeError(f"StageTypeSelect selectedTypeID: {selectedTypeID} wasn't found")
        Logger.Log("++++ Selecting " + StageTypeDatabase.GetInstance().GetNameByID(selectedTypeID), LogLevel.INFO)
        Guide.ClickOnStageType(_OPTION_OF_TYPE[selectedTypeID])
