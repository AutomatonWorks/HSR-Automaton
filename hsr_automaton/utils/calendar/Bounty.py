from automaton_commons.utils.calendar.EventCalendar import EventCalendar
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase


# x2/x3 drop-bonus events (the calendar's bounties and their "multiplier") and the stage types they boost.
# Unlike ZZZ there is no farmed-today lock yet: the combat that would mark it is still a placeholder.
class Bounty:
    RULES = {
        "GardenOfPlenty": [StageType.CALYX_GOLD, StageType.CALYX_CRIMSON],
        "PlanarFissure": [StageType.ORNAMENT_EXTRACTION],
        "RealmOfTheStrange": [StageType.CAVERN_OF_CORROSION],
    }

    # calendar bounty id -> multiplier of each live bounty
    @classmethod
    def ActiveMultipliers(cls) -> dict:
        active = {}
        calendar = EventCalendar.Load()
        if calendar is None:
            return active

        for event in EventCalendar.Events(calendar, "bounties"):
            key = event.get("id")
            if key not in cls.RULES:
                continue
            multiplier = event.get("multiplier", 0)
            if (multiplier > 0) and EventCalendar.IsActive(event):
                active[key] = multiplier
        return active

    @staticmethod
    def MaxMultiplier(active: dict) -> int:
        best = 0
        for multiplier in active.values():
            best = max(best, multiplier)
        return best

    @classmethod
    def TypeMultiplier(cls, active: dict, typeID) -> int:
        best = 0
        for key, multiplier in active.items():
            if typeID in cls.RULES[key]:
                best = max(best, multiplier)
        return best

    @staticmethod
    def Badge(multiplier) -> str:
        return f"x{multiplier}" if (multiplier > 0) else ""

    # {"types":{"2":"x2"},"stages":{"2:4":"x2"}}, boosted rows only; every stage of a boosted type is boosted
    @classmethod
    def BadgesJson(cls, active: dict) -> dict:
        types = {}
        stages = {}
        for typeEntry in StageTypeDatabase.GetInstance().GetAll():
            badge = cls.Badge(cls.TypeMultiplier(active, typeEntry.id))
            if badge == "":
                continue
            types[str(typeEntry.id)] = badge
            for stageID in StageDatabase.GetInstance().GetByTypeID(typeEntry.id):
                stages[f"{typeEntry.id}:{stageID}"] = badge
        return {"types": types, "stages": stages}
