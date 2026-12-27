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


# Red in the pickers; take a type out once it works.
NOT_WORKING_TYPES = (StageType.ORNAMENT_EXTRACTION,)


class StageTypeDatabase(StageTypeDatabaseCore):
    def AllowsQuickFarm(self, typeID) -> bool:
        """True when the game lets coupons replace this type's fights."""
        return self.GetById(typeID).quickFarm

    # The weekly attempts are only spent on a boss someone picked
    def PresetAllowed(self, typeID) -> bool:
        return typeID != StageType.ECHO_OF_WAR

    def ExtraJson(self, typeEntry) -> dict:
        extra = {}
        if typeEntry.quickFarm:
            # The picker's toggle always starts off: CouponPlan takes on as the user's choice.
            extra.update({"quickFarm": 1, "quickFarmOn": 0})
        if typeEntry.id in NOT_WORKING_TYPES:
            extra["notWorking"] = 1
        return extra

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
