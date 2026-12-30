import re

from automaton_commons.i18n.Locale import Locale
from automaton_commons.types.StageDatabaseCore import StageDatabaseCore
from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.login.AccountSettings import AccountSettings
from automaton_commons.utils.screen.ImageLoader import ImageLoader
from hsr_automaton.types.StageTypeDatabase import StageEntry, StageType, StageTypeDatabase
from hsr_automaton.types.State import State
from hsr_automaton.utils.locks.Lock import Lock


class StageDatabase(StageDatabaseCore):
    ShowShortNames = True

    # =========================
    # Game rules
    # =========================

    def GetEnergyStepByType(self, typeID) -> int:
        """Trailblaze Power one attempt costs (also the minimum and rounding step)."""
        if typeID in (StageType.CALYX_GOLD, StageType.CALYX_CRIMSON):
            return 10
        if typeID in (StageType.STAGNANT_SHADOW, StageType.ECHO_OF_WAR):
            return 30
        return 40

    def GetCouponStepByType(self, typeID) -> int:
        """Quick Farm coupons one attempt costs."""
        return self.GetEnergyStepByType(typeID) // 10

    def GetMaxAttemptsByType(self, typeID) -> int:
        """Most attempts one run takes; a 7th Ornament attempt needs a second run."""
        if typeID in (StageType.CALYX_GOLD, StageType.CALYX_CRIMSON):
            return 24
        if typeID == StageType.STAGNANT_SHADOW:
            return 8
        if typeID == StageType.ECHO_OF_WAR:
            return Lock.ECHO_OF_WAR_MAX
        return 6

    # =========================
    # Energy hooks (StageEnergyCore)
    # =========================

    MaxAttemptsCap = 24
    # Equal runs go on with One More Time, a smaller one goes through the stage screen and the team setup
    RunSplit = "even"
    PreviewRoundsUp = True
    EnergyFacts = ["units", "runs"]
    EnergyStepper = True

    # The account's max_attempts_per_run caps every type; one with a lower limit keeps it.
    def GetMaxUnitsPerRun(self, typeID, stageID=0) -> int:
        cap = IniValidator.ValidateNumberOption(AccountSettings.Read("max_attempts_per_run", self.MaxAttemptsCap),
                                                self.MaxAttemptsCap, 1)
        return min(self.GetMaxAttemptsByType(typeID), cap) if cap else self.GetMaxAttemptsByType(typeID)

    # The size of the first run, split like SplitEnergy
    def FirstRunAttempts(self, attempts, attemptsPerRun) -> int:
        return self._EvenSplit(attempts, list(range(attemptsPerRun, 0, -1)))[0]

    # Echo of War tops out at the attempts left this week.
    def GetEnergyRange(self, typeID) -> list[int]:
        if typeID == StageType.ECHO_OF_WAR:
            step = self.GetEnergyStepByType(typeID)
            return [step, step * max(1, self._EchoAttemptsLeft())]
        return super().GetEnergyRange(typeID)

    def GetDefaultEnergy(self, typeID) -> int:
        if typeID == StageType.ECHO_OF_WAR:
            return self.GetEnergyRange(typeID)[1]
        gameState = State.GetInstance()
        power = gameState.GetTrailblazePower()
        # after a cancelled pick it is the amount of that pick, which has them in it already
        if power != gameState.GetOcrTrailblazePower():
            return power
        return power + (self.ImmersifiersFor(typeID) * self.GetEnergyStepByType(typeID))

    @staticmethod
    def ImmersifiersFor(typeID) -> int:
        """The Immersifiers this type can spend, each for a whole attempt. Unread ones count as none."""
        return (State.GetInstance().GetImmersifiers() or 0) if (typeID == StageType.ORNAMENT_EXTRACTION) else 0

    # The picker shows them above the attempts and in the runs they pay for
    def EnergyTypeJson(self, typeID) -> dict:
        energy = super().EnergyTypeJson(typeID)
        immersifiers = self.ImmersifiersFor(typeID)
        if immersifiers > 0:
            energy["unitItem"] = {"label": Locale.Get("gui.refill.immersifiers"), "count": immersifiers,
                                  "icon": ImageLoader.Get("refill/Immersifier.png")}
        return energy

    def EnergyUnavailableReason(self, typeID) -> str:
        if (typeID == StageType.ECHO_OF_WAR) and Lock.IsLocked(Lock.ECHO_OF_WAR):
            return Locale.Get("stage_select.weekly_limit")
        return ""

    def EnergyNote(self, typeID) -> str:
        if typeID != StageType.ECHO_OF_WAR:
            return ""
        return (Locale.Get("stage_select.attempts_left").replace("{left}", str(self._EchoAttemptsLeft()))
                .replace("{max}", str(Lock.ECHO_OF_WAR_MAX)))

    @staticmethod
    def _EchoAttemptsLeft() -> int:
        return Lock.ECHO_OF_WAR_MAX - Lock.count(Lock.ECHO_OF_WAR)

    def GetOcrLocationByID(self, typeID, stageID) -> str:
        """Calyx names repeat across stages, so the game's location line under the name tells them apart.
        The location text printed under the name, "" for the other stage types."""
        if typeID not in (StageType.CALYX_GOLD, StageType.CALYX_CRIMSON):
            return ""
        location = re.match(r"^[^(]*\((.*)\)$", self.GetNameByID(typeID, stageID))
        return location.group(1) if location else ""

    def _IsDescending(self, typeID) -> bool:
        return typeID in (StageType.ORNAMENT_EXTRACTION, StageType.CALYX_GOLD, StageType.CAVERN_OF_CORROSION,
                          StageType.ECHO_OF_WAR)

    def _FullName(self, stage) -> str:
        return f"Bud of {stage.group} ({stage.label})"

    # =========================
    # Data load
    # =========================

    def _LoadAllStages(self) -> None:
        stageTypeDB = StageTypeDatabase.GetInstance()

        self._LoadOrnamentExtraction(stageTypeDB)
        self._LoadCalyxGold(stageTypeDB)
        self._LoadCalyxCrimson(stageTypeDB)
        self._LoadStagnantShadow(stageTypeDB)
        self._LoadCavernOfCorrosion(stageTypeDB)
        self._LoadEchoOfWar(stageTypeDB)

        # Unidentified (same fallback ZZZ has)
        self._Add(StageEntry(id=-1, type=StageEntry(id=-1, name="Unidentified Enemy"),
                             name="Unidentified Commission", shortName=""))

    def _LoadOrnamentExtraction(self, stageTypeDB) -> None:
        sType = stageTypeDB.GetById(StageType.ORNAMENT_EXTRACTION)
        self._Add(StageEntry(id=1, type=sType, name="Untoppled Walls", shortName="Untoppled Walls",
                             ocrName="Untoppled Walls", image="Ornament-001"))
        self._Add(StageEntry(id=2, type=sType, name="Smelted Heart", shortName="Smelted Heart", ocrName="Smelted Heart",
                             image="Ornament-002"))
        self._Add(StageEntry(id=3, type=sType, name="Gentle Words", shortName="Gentle Words", ocrName="Gentle Words",
                             image="Ornament-003"))
        self._Add(StageEntry(id=4, type=sType, name="Permafrost", shortName="Permafrost", ocrName="Permafrost",
                             image="Ornament-004"))
        self._Add(StageEntry(id=5, type=sType, name="Fruit of Evil", shortName="Fruit of Evil", ocrName="Fruit of Evil",
                             image="Ornament-005"))
        self._Add(StageEntry(id=6, type=sType, name="Pouring Blades", shortName="Pouring Blades",
                             ocrName="Pouring Blades", image="Ornament-006"))
        self._Add(StageEntry(id=7, type=sType, name="To Sweet Dreams", shortName="To Sweet Dreams",
                             ocrName="To Sweet Dreams", image="Ornament-007"))
        self._Add(StageEntry(id=8, type=sType, name="Eternal Comedy", shortName="Eternal Comedy",
                             ocrName="Eternal Comedy", image="Ornament-008"))
        self._Add(StageEntry(id=9, type=sType, name="Famished Worker", shortName="Famished Worker",
                             ocrName="Famished Worker", image="Ornament-009"))
        self._Add(StageEntry(id=10, type=sType, name="Unceasing Strife", shortName="Unceasing Strife",
                             ocrName="Unceasing Strife", image="Ornament-010"))
        self._Add(StageEntry(id=11, type=sType, name="Moonlit Blood", shortName="Moonlit Blood",
                             ocrName="Moonlit Blood", image="Ornament-011"))
        self._Add(StageEntry(id=12, type=sType, name="Within the West Wind", shortName="West Wind",
                             ocrName="Within the West Wind", image="Ornament-012"))
        self._Add(StageEntry(id=13, type=sType, name="Gilded Recollection", shortName="Gilded Recollection",
                             ocrName="Gilded Recollection", image="Ornament-013"))
        self._Add(StageEntry(id=14, type=sType, name="Bugs Incoming", shortName="Bugs Incoming",
                             ocrName="Bugs Incoming", image="Ornament-014"))
        self._Add(StageEntry(id=15, type=sType, name="Dramatis Personae", shortName="Dramatis Personae",
                             ocrName="Dramatis Personae", image="Ornament-015"))

    def _LoadCalyxGold(self, stageTypeDB) -> None:
        sType = stageTypeDB.GetById(StageType.CALYX_GOLD)
        # --- Jarilo-VI ---
        self._Add(StageEntry(id=1, type=sType, group="Jarilo-VI", name="Bud of Treasures (Great Mine)", shortName="",
                             ocrName="Bud of Treasures", image="CalyxGold-001"))
        self._Add(StageEntry(id=2, type=sType, group="Jarilo-VI", name="Bud of Aether (Backwater Pass)", shortName="",
                             ocrName="Bud of Aether", image="CalyxGold-002"))
        self._Add(StageEntry(id=3, type=sType, group="Jarilo-VI", name="Bud of Memories (Outlying Snow Plains)",
                             shortName="", ocrName="Bud of Memories", image="CalyxGold-003"))

        # --- Xianzhou Luofu ---
        self._Add(StageEntry(id=4, type=sType, group="The Xianzhou Luofu",
                             name="Bud of Treasures (Artisanship Commission)", shortName="", ocrName="Bud of Treasures",
                             image="CalyxGold-004"))
        self._Add(StageEntry(id=5, type=sType, group="The Xianzhou Luofu", name="Bud of Aether (Divination Commission)",
                             shortName="", ocrName="Bud of Aether", image="CalyxGold-005"))
        self._Add(StageEntry(id=6, type=sType, group="The Xianzhou Luofu", name="Bud of Memories (Cloudford)",
                             shortName="", ocrName="Bud of Memories", image="CalyxGold-006"))

        # --- Penacony ---
        self._Add(StageEntry(id=7, type=sType, group="Penacony", name="Bud of Treasures (The Reverie (Dreamscape))",
                             shortName="", ocrName="Bud of Treasures", image="CalyxGold-007"))
        self._Add(StageEntry(id=8, type=sType, group="Penacony", name="Bud of Aether (A Child's Dream)", shortName="",
                             ocrName="Bud of Aether", image="CalyxGold-008"))
        self._Add(StageEntry(id=9, type=sType, group="Penacony", name="Bud of Memories (Dream's Edge)", shortName="",
                             ocrName="Bud of Memories", image="CalyxGold-009"))

        # --- Amphoreus ---
        self._Add(StageEntry(id=10, type=sType, group="Amphoreus",
                             name="Bud of Treasures (\"Murmuring Woods\" Grove of Epiphany)", shortName="",
                             ocrName="Bud of Treasures", image="CalyxGold-010"))
        self._Add(StageEntry(id=11, type=sType, group="Amphoreus",
                             name="Bud of Aether (\"Strife Ruins\" Castrum Kremnos)", shortName="",
                             ocrName="Bud of Aether", image="CalyxGold-011"))
        self._Add(StageEntry(id=12, type=sType, group="Amphoreus",
                             name="Bud of Memories (\"Sanctum of Prophecy\" Janusopolis)", shortName="",
                             ocrName="Bud of Memories", image="CalyxGold-012"))

        # --- Planarcadia ---
        self._Add(StageEntry(id=13, type=sType, group="Planarcadia", name="Bud of Treasures (Dovebrook District)",
                             shortName="", ocrName="Bud of Treasures", image="CalyxGold-013"))
        self._Add(StageEntry(id=14, type=sType, group="Planarcadia", name="Bud of Aether (Dovebrook District)",
                             shortName="", ocrName="Bud of Aether", image="CalyxGold-014"))
        self._Add(StageEntry(id=15, type=sType, group="Planarcadia", name="Bud of Memories (Graphia Academy)",
                             shortName="", ocrName="Bud of Memories", image="CalyxGold-015"))

    def _LoadCalyxCrimson(self, stageTypeDB) -> None:
        sType = stageTypeDB.GetById(StageType.CALYX_CRIMSON)
        # --- Destruction ---
        self._Add(StageEntry(id=1, type=sType, group="Destruction", label="Inkford Hermitage", shortName="",
                             ocrName="Bud of Destruction", image="CalyxCrimson-001"))
        self._Add(StageEntry(id=2, type=sType, group="Destruction", label="Scalegorge Waterscape", shortName="",
                             ocrName="Bud of Destruction", image="CalyxCrimson-002"))
        self._Add(StageEntry(id=3, type=sType, group="Destruction", label="Storage Zone", shortName="",
                             ocrName="Bud of Destruction", image="CalyxCrimson-003"))
        # --- Preservation ---
        self._Add(StageEntry(id=4, type=sType, group="Preservation", label="Clock Studios Theme Park", shortName="",
                             ocrName="Bud of Preservation", image="CalyxCrimson-004"))
        self._Add(StageEntry(id=5, type=sType, group="Preservation", label="Supply Zone", shortName="",
                             ocrName="Bud of Preservation", image="CalyxCrimson-005"))
        # --- The Hunt ---
        self._Add(StageEntry(id=6, type=sType, group="The Hunt", label="\"Memortis Shore\" Ruins of Time", shortName="",
                             ocrName="Bud of The Hunt", image="CalyxCrimson-006"))
        self._Add(StageEntry(id=7, type=sType, group="The Hunt", label="SoulGlad™ Scorchsand Audition Venue",
                             shortName="", ocrName="Bud of The Hunt", image="CalyxCrimson-007"))
        self._Add(StageEntry(id=8, type=sType, group="The Hunt", label="Outlying Snow Plains", shortName="",
                             ocrName="Bud of The Hunt", image="CalyxCrimson-008"))
        # --- Abundance ---
        self._Add(StageEntry(id=9, type=sType, group="Abundance", label="Fyxestroll Garden", shortName="",
                             ocrName="Bud of Abundance", image="CalyxCrimson-009"))
        self._Add(StageEntry(id=10, type=sType, group="Abundance", label="Backwater Pass", shortName="",
                             ocrName="Bud of Abundance", image="CalyxCrimson-010"))
        # --- Erudition ---
        self._Add(StageEntry(id=11, type=sType, group="Erudition", label="Seafeld TV Tower", shortName="",
                             ocrName="Bud of Erudition", image="CalyxCrimson-011"))
        self._Add(StageEntry(id=12, type=sType, group="Erudition", label="Penacony Grand Theater", shortName="",
                             ocrName="Bud of Erudition", image="CalyxCrimson-012"))
        self._Add(StageEntry(id=13, type=sType, group="Erudition", label="Rivet Town", shortName="",
                             ocrName="Bud of Erudition", image="CalyxCrimson-013"))
        # --- Harmony ---
        self._Add(StageEntry(id=14, type=sType, group="Harmony", label="The Reverie (Dreamscape)", shortName="",
                             ocrName="Bud of Harmony", image="CalyxCrimson-014"))
        self._Add(StageEntry(id=15, type=sType, group="Harmony", label="Robot Settlement", shortName="",
                             ocrName="Bud of Harmony", image="CalyxCrimson-015"))
        # --- Nihility ---
        self._Add(StageEntry(id=16, type=sType, group="Nihility", label="\"Radiant Scarwood\" Grove of Epiphany",
                             shortName="", ocrName="Bud of Nihility", image="CalyxCrimson-016"))
        self._Add(StageEntry(id=17, type=sType, group="Nihility", label="Alchemy Commission", shortName="",
                             ocrName="Bud of Nihility", image="CalyxCrimson-017"))
        self._Add(StageEntry(id=18, type=sType, group="Nihility", label="Great Mine", shortName="",
                             ocrName="Bud of Nihility", image="CalyxCrimson-018"))
        # --- Remembrance ---
        self._Add(StageEntry(id=19, type=sType, group="Remembrance", label="\"Strife Ruins\" Castrum Kremnos",
                             shortName="", ocrName="Bud of Remembrance", image="CalyxCrimson-019"))
        # --- Elation ---
        self._Add(StageEntry(id=20, type=sType, group="Elation", label="\"World's End\" Tavern", shortName="",
                             ocrName="Bud of Elation", image="CalyxCrimson-020"))

    def _LoadStagnantShadow(self, stageTypeDB) -> None:
        sType = stageTypeDB.GetById(StageType.STAGNANT_SHADOW)
        # Physical
        self._Add(StageEntry(id=1, type=sType, group="Physical", name="Shape of Deepsheaf", shortName="",
                             ocrName="Shape of Deepsheaf", image="Shadow-001"))
        self._Add(StageEntry(id=2, type=sType, group="Physical", name="Shape of Duty", shortName="",
                             ocrName="Shape of Duty", image="Shadow-002"))
        self._Add(StageEntry(id=3, type=sType, group="Physical", name="Shape of Perdition", shortName="",
                             ocrName="Shape of Perdition", image="Shadow-003"))
        self._Add(StageEntry(id=4, type=sType, group="Physical", name="Shape of Spike", shortName="",
                             ocrName="Shape of Spike", image="Shadow-004"))

        # Fire
        self._Add(StageEntry(id=5, type=sType, group="Fire", name="Shape of Ashes", shortName="",
                             ocrName="Shape of Ashes", image="Shadow-005"))
        self._Add(StageEntry(id=6, type=sType, group="Fire", name="Shape of Ire", shortName="", ocrName="Shape of Ire",
                             image="Shadow-006"))
        self._Add(StageEntry(id=7, type=sType, group="Fire", name="Shape of Scorch", shortName="",
                             ocrName="Shape of Scorch", image="Shadow-007"))
        self._Add(StageEntry(id=8, type=sType, group="Fire", name="Shape of Blaze", shortName="",
                             ocrName="Shape of Blaze", image="Shadow-008"))

        # Ice
        self._Add(StageEntry(id=9, type=sType, group="Ice", name="Shape of Sirens", shortName="",
                             ocrName="Shape of Sirens", image="Shadow-009"))
        self._Add(StageEntry(id=10, type=sType, group="Ice", name="Shape of Nectar", shortName="",
                             ocrName="Shape of Nectar", image="Shadow-010"))
        self._Add(StageEntry(id=11, type=sType, group="Ice", name="Shape of Icicle", shortName="",
                             ocrName="Shape of Icicle", image="Shadow-011"))
        self._Add(StageEntry(id=12, type=sType, group="Ice", name="Shape of Rime", shortName="",
                             ocrName="Shape of Rime", image="Shadow-012"))

        # Lightning
        self._Add(StageEntry(id=13, type=sType, group="Lightning", name="Shape of Soundburst", shortName="",
                             ocrName="Shape of Soundburst", image="Shadow-013"))
        self._Add(StageEntry(id=14, type=sType, group="Lightning", name="Shape of Mechwolf", shortName="",
                             ocrName="Shape of Mechwolf", image="Shadow-014"))
        self._Add(StageEntry(id=15, type=sType, group="Lightning", name="Shape of Doom", shortName="",
                             ocrName="Shape of Doom", image="Shadow-015"))
        self._Add(StageEntry(id=16, type=sType, group="Lightning", name="Shape of Fulmination", shortName="",
                             ocrName="Shape of Fulmination", image="Shadow-016"))

        # Wind
        self._Add(StageEntry(id=17, type=sType, group="Wind", name="Shape of Cinders", shortName="",
                             ocrName="Shape of Cinders", image="Shadow-017"))
        self._Add(StageEntry(id=18, type=sType, group="Wind", name="Shape of Gloam", shortName="",
                             ocrName="Shape of Gloam", image="Shadow-018"))
        self._Add(StageEntry(id=19, type=sType, group="Wind", name="Shape of Celestial", shortName="",
                             ocrName="Shape of Celestial", image="Shadow-019"))
        self._Add(StageEntry(id=20, type=sType, group="Wind", name="Shape of Gust", shortName="",
                             ocrName="Shape of Gust", image="Shadow-020"))

        # Quantum
        self._Add(StageEntry(id=21, type=sType, group="Quantum", name="Shape of Devour", shortName="",
                             ocrName="Shape of Devour", image="Shadow-021"))
        self._Add(StageEntry(id=22, type=sType, group="Quantum", name="Shape of Gelidmoon", shortName="",
                             ocrName="Shape of Gelidmoon", image="Shadow-022"))
        self._Add(StageEntry(id=23, type=sType, group="Quantum", name="Shape of Roast", shortName="",
                             ocrName="Shape of Roast", image="Shadow-023"))
        self._Add(StageEntry(id=24, type=sType, group="Quantum", name="Shape of Abomination", shortName="",
                             ocrName="Shape of Abomination", image="Shadow-024"))
        self._Add(StageEntry(id=25, type=sType, group="Quantum", name="Shape of Quanta", shortName="",
                             ocrName="Shape of Quanta", image="Shadow-025"))

        # Imaginary
        self._Add(StageEntry(id=26, type=sType, group="Imaginary", name="Shape of Sloggyre", shortName="",
                             ocrName="Shape of Sloggyre", image="Shadow-026"))
        self._Add(StageEntry(id=27, type=sType, group="Imaginary", name="Shape of Timbre", shortName="",
                             ocrName="Shape of Timbre", image="Shadow-027"))
        self._Add(StageEntry(id=28, type=sType, group="Imaginary", name="Shape of Puppetry", shortName="",
                             ocrName="Shape of Puppetry", image="Shadow-028"))
        self._Add(StageEntry(id=29, type=sType, group="Imaginary", name="Shape of Mirage", shortName="",
                             ocrName="Shape of Mirage", image="Shadow-029"))

    def _LoadCavernOfCorrosion(self, stageTypeDB) -> None:
        sType = stageTypeDB.GetById(StageType.CAVERN_OF_CORROSION)
        self._Add(StageEntry(id=1, type=sType, name="Path of Gelid Wind", shortName="", ocrName="Path of Gelid Wind",
                             image="Cavern-001"))
        self._Add(StageEntry(id=2, type=sType, name="Path of Jabbing Punch", shortName="",
                             ocrName="Path of Jabbing Punch", image="Cavern-002"))
        self._Add(StageEntry(id=3, type=sType, name="Path of Drifting", shortName="", ocrName="Path of Drifting",
                             image="Cavern-003"))
        self._Add(StageEntry(id=4, type=sType, name="Path of Providence", shortName="", ocrName="Path of Providence",
                             image="Cavern-004"))
        self._Add(StageEntry(id=5, type=sType, name="Path of Holy Hymn", shortName="", ocrName="Path of Holy Hymn",
                             image="Cavern-005"))
        self._Add(StageEntry(id=6, type=sType, name="Path of Conflagration", shortName="",
                             ocrName="Path of Conflagration", image="Cavern-006"))
        self._Add(StageEntry(id=7, type=sType, name="Path of Elixir Seekers", shortName="",
                             ocrName="Path of Elixir Seekers", image="Cavern-007"))
        self._Add(StageEntry(id=8, type=sType, name="Path of Darkness", shortName="", ocrName="Path of Darkness",
                             image="Cavern-008"))
        self._Add(StageEntry(id=9, type=sType, name="Path of Dreamdive", shortName="", ocrName="Path of Dreamdive",
                             image="Cavern-009"))
        self._Add(StageEntry(id=10, type=sType, name="Path of Cavalier", shortName="", ocrName="Path of Cavalier",
                             image="Cavern-010"))
        self._Add(StageEntry(id=11, type=sType, name="Path of Uncertainty", shortName="", ocrName="Path of Uncertainty",
                             image="Cavern-011"))
        self._Add(StageEntry(id=12, type=sType, name="Path of Aria", shortName="", ocrName="Path of Aria",
                             image="Cavern-012"))
        self._Add(StageEntry(id=13, type=sType, name="Path of Thundersurge", shortName="",
                             ocrName="Path of Thundersurge", image="Cavern-013"))
        self._Add(StageEntry(id=14, type=sType, name="Path of Hidden Salvation", shortName="",
                             ocrName="Path of Hidden Salvation", image="Cavern-014"))
        self._Add(StageEntry(id=15, type=sType, name="Path of Possession", shortName="", ocrName="Path of Possession",
                             image="Cavern-015"))
        self._Add(StageEntry(id=16, type=sType, name="Path of Insight", shortName="", ocrName="Path of Insight",
                             image="Cavern-016"))
        self._Add(StageEntry(id=17, type=sType, name="Path of the Secret Actor", shortName="",
                             ocrName="Path of the Secret Actor", image="Cavern-017"))

    def _LoadEchoOfWar(self, stageTypeDB) -> None:
        sType = stageTypeDB.GetById(StageType.ECHO_OF_WAR)
        self._Add(StageEntry(id=1, type=sType, name="Destruction's Beginning", shortName="",
                             ocrName="Destruction's Beginning", image="Echo-001"))
        self._Add(StageEntry(id=2, type=sType, name="End of the Eternal Freeze", shortName="",
                             ocrName="End of the Eternal Freeze", image="Echo-002"))
        self._Add(StageEntry(id=3, type=sType, name="Divine Seed", shortName="", ocrName="Divine Seed",
                             image="Echo-003"))
        self._Add(StageEntry(id=4, type=sType, name="Borehole Planet's Past Nightmares", shortName="",
                             ocrName="Borehole Planet's Past Nightmares", image="Echo-004"))
        self._Add(StageEntry(id=5, type=sType, name="Salutations of Ashen Dreams", shortName="",
                             ocrName="Salutations of Ashen Dreams", image="Echo-005"))
        self._Add(StageEntry(id=6, type=sType, name="Inner Beast's Battlefield", shortName="",
                             ocrName="Inner Beast's Battlefield", image="Echo-006"))
        self._Add(StageEntry(id=7, type=sType, name="Glance of Twilight", shortName="", ocrName="Glance of Twilight",
                             image="Echo-007"))
        self._Add(StageEntry(id=8, type=sType, name="Rusted Crypt of the Iron Carcass", shortName="",
                             ocrName="Rusted Crypt of the Iron Carcass", image="Echo-008"))
        self._Add(StageEntry(id=9, type=sType, name="The Comedy of Doom", shortName="", ocrName="The Comedy of Doom",
                             image="Echo-009"))
        self._Add(StageEntry(id=10, type=sType, name="Moon of Indulgence", shortName="", ocrName="Moon of Indulgence",
                             image="Echo-010"))
