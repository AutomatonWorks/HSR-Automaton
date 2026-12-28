"""HSR stage data and Trailblaze Power rules: costs, attempt limits, rounding, run splits, Echo of War's weekly cap."""

from pathlib import Path

import pytest

from automaton_commons.utils.config.IniFile import IniApply
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.storage.FileHelper import FileHelper
from hsr_automaton.types.StageTypeDatabase import StageType
from hsr_automaton.utils.locks.Lock import Lock

IMAGES = Path(__file__).resolve().parents[1] / "hsr_automaton" / ".img"
ALL_TYPES = [StageType.ORNAMENT_EXTRACTION, StageType.CALYX_GOLD, StageType.CALYX_CRIMSON, StageType.STAGNANT_SHADOW,
             StageType.CAVERN_OF_CORROSION, StageType.ECHO_OF_WAR]


def _SetAccount(**values):
    IniApply(FileHelper.GetAccountFileLocation(), {("Account0", key): value for key, value in values.items()})
    SettingsCache.Invalidate()


def test_EveryStageHasAnImageAndDescribesItself(stageDB):
    for typeID in ALL_TYPES:
        stages = stageDB.GetByTypeID(typeID)
        assert stages, typeID
        for stageID, stage in stages.items():
            assert stage.id == stageID
            assert (IMAGES / (stageDB.GetImageByIDs(typeID, stageID) + ".png")).is_file()
            assert f"Type: [{typeID}: " in stageDB.ToString(stage)


@pytest.mark.parametrize(("typeID", "step", "maxAttempts"), [
    (StageType.ORNAMENT_EXTRACTION, 40, 6),
    (StageType.CAVERN_OF_CORROSION, 40, 6),
    (StageType.STAGNANT_SHADOW, 30, 8),
    (StageType.ECHO_OF_WAR, 30, 3),
    (StageType.CALYX_GOLD, 10, 24),
    (StageType.CALYX_CRIMSON, 10, 24),
])
def test_AttemptCostAndLimitPerType(stageDB, typeID, step, maxAttempts):
    assert stageDB.GetEnergyStepByType(typeID) == step
    assert stageDB.UnitsPerRun(typeID) == maxAttempts


def test_PowerBelowOneAttemptRoundsUpAndTheRestDown(stageDB):
    assert stageDB.RoundEnergy(0, StageType.CALYX_GOLD) == 10
    assert stageDB.RoundEnergy(5, StageType.CALYX_GOLD) == 10
    assert stageDB.RoundEnergy(255, StageType.CALYX_GOLD) == 250
    assert stageDB.RoundEnergy(119, StageType.ORNAMENT_EXTRACTION) == 80


@pytest.mark.parametrize(("attempts", "runs"), [
    (10, [10]), (20, [20]), (24, [24]), (30, [15, 15]), (48, [24, 24]), (60, [20, 20, 20]),
    # one size would cost another run
    (25, [24, 1]), (31, [24, 7]), (50, [24, 24, 2]),
])
def test_RunsAreOneSizeWhenThatCostsNoExtraRun(stageDB, attempts, runs):
    assert stageDB.SplitEnergy(attempts * 10, StageType.CALYX_GOLD) == [size * 10 for size in runs]
    assert stageDB.FirstRunAttempts(attempts, 24) == runs[0]


def test_ARestThatDoesNotDivideStaysForTheLastRun(stageDB):
    assert stageDB.SplitEnergy(250, StageType.CALYX_GOLD) == [240, 10]
    # a 7th Ornament attempt needs a second run
    assert stageDB.SplitEnergy(280, StageType.ORNAMENT_EXTRACTION) == [240, 40]
    assert stageDB.SplitEnergy(0, StageType.ORNAMENT_EXTRACTION) == []


def test_TheAccountCapLowersEveryTypeButNeverRaisesOne(stageDB):
    _SetAccount(max_attempts_per_run=5)
    assert stageDB.UnitsPerRun(StageType.CALYX_GOLD) == 5
    assert stageDB.UnitsPerRun(StageType.ECHO_OF_WAR) == 3
    assert stageDB.SplitEnergy(120, StageType.CALYX_GOLD) == [40, 40, 40]


def test_EchoOfWarTopsOutAtItsWeeklyAttemptsAndClosesWithItsLock(stageDB, monkeypatch):
    assert stageDB.GetEnergyRange(StageType.ECHO_OF_WAR) == [30, 90]
    assert stageDB.GetDefaultEnergy(StageType.ECHO_OF_WAR) == 90

    monkeypatch.setattr(Lock, "IsLocked", classmethod(lambda cls, id_: id_ == Lock.ECHO_OF_WAR))
    assert stageDB.EnergyUnavailableReason(StageType.ECHO_OF_WAR) == "Weekly Limit Reached"
    assert stageDB.EnergyUnavailableReason(StageType.CALYX_GOLD) == ""


def test_CalyxRowsAreToldApartByTheirLocation(stageDB):
    assert stageDB.GetOcrLocationByID(StageType.CALYX_GOLD, 1) == "Great Mine"
    assert stageDB.GetOcrLocationByID(StageType.CALYX_GOLD, 7) == "The Reverie (Dreamscape)"
    assert stageDB.GetOcrLocationByID(StageType.CALYX_CRIMSON, 1) == "Inkford Hermitage"
    assert stageDB.GetOcrLocationByID(StageType.ORNAMENT_EXTRACTION, 1) == ""


def test_CrimsonCalyxNamesComeFromThePathAndTheLocation(stageDB):
    assert stageDB.GetNameByID(StageType.CALYX_CRIMSON, 1) == "Bud of Destruction (Inkford Hermitage)"
    assert stageDB.GetOcrNameByID(StageType.CALYX_CRIMSON, 1) == "Bud of Destruction"
    assert stageDB.GetGroupByID(StageType.CALYX_CRIMSON, 1) == "Destruction"


def test_NewestFirstTypesListTheirLastStageOnTop(stageDB):
    for typeID in (StageType.ORNAMENT_EXTRACTION, StageType.ECHO_OF_WAR):
        assert stageDB.GetOrderedIndexByID(typeID, stageDB.CountByTypeID(typeID)) == 1
    assert stageDB.GetOrderedIndexByID(StageType.STAGNANT_SHADOW, 1) == 1
    assert stageDB.GetOrderedIndexByID(StageType.CALYX_CRIMSON, 1) == 1


def test_ShortNamesAreWhatThePickerLists(stageDB):
    stage = stageDB.GetByIDs(StageType.ORNAMENT_EXTRACTION, 12)
    assert stageDB.ExtraJson(stage)["label"] == "West Wind"
