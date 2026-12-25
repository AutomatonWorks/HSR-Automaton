from automaton_commons.types.StageTypeDatabaseCore import StageTypeDatabaseCore


class StageEntry:
    """A stage or stage type record (an AHK object literal): its fields as attributes, hashable by identity
    so a type can key the stage index."""

    def __init__(self, **fields) -> None:
        self.__dict__.update(fields)


class StageType:
    ORNAMENT_EXTRACTION = 1
    CALYX_GOLD = 2
    CALYX_CRIMSON = 3
    STAGNANT_SHADOW = 4
    CAVERN_OF_CORROSION = 5
    ECHO_OF_WAR = 6


class StageTypeDatabase(StageTypeDatabaseCore):
    def AllowsQuickFarm(self, typeID) -> bool:
        """True when the game lets coupons replace this type's fights."""
        return self.GetById(typeID).quickFarm

    # The picker's toggle starts on while there may be coupons to use this week.
    def ExtraJson(self, typeEntry) -> dict:
        from hsr_automaton.utils.locks.Lock import Lock

        if not typeEntry.quickFarm:
            return {}
        return {"quickFarm": 1, "quickFarmOn": 1 if Lock.IsUnlocked(Lock.COUPONS) else 0}

    # =========================
    # Data load
    # =========================

    def _LoadAllStageTypes(self) -> None:
        self._Add(StageEntry(id=1, name="Ornament Extraction", quickFarm=False))
        self._Add(StageEntry(id=2, name="Calyx (Golden)", quickFarm=True))
        self._Add(StageEntry(id=3, name="Calyx (Crimson)", quickFarm=True))
        self._Add(StageEntry(id=4, name="Stagnant Shadow", quickFarm=True))
        self._Add(StageEntry(id=5, name="Cavern of Corrosion", quickFarm=False))
        self._Add(StageEntry(id=6, name="Echo of War", quickFarm=False))
