from automaton_commons.gui.menus.StageSelectCore import PresetStageIDs
from automaton_commons.types.LaunchOptionCore import LaunchOptionCore
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.utils.locks.Lock import Lock


# ==============================================
# LaunchOption: the launch modes plus their display labels and hover help.
#
# Single source of truth, shared by the Launch GUI (button grid) and the
# config editor (launchMode dropdown), so both always show the same names.
# ==============================================
class LaunchOption(LaunchOptionCore):
    LAUNCH = "open_game"
    LAUNCH_LOGIN = "log_in"
    DAILIES = "dailies"
    DAILIES_ENERGY = "dailies_energy"
    EVERYTHING = "everything"

    # key -> {label, tip, ...}, fields described in LaunchOptionCore. Order here is the launch menu order.
    BUTTONS = {
        LAUNCH: {"endsInGame": True, "label": "Open the game",
            "tip": "Just starts HSR and stops at the login screen so you can log in yourself."},
        LAUNCH_LOGIN: {"endsInGame": True, "label": "Log in",
            "tip": "Starts HSR, logs in and leaves you in the open world."},
        DAILIES: {"label": "Do dailies", "lock": Lock.DAILIES,
            "tip": "Starts HSR, logs in and claims your Battle Pass, mail, and daily missions."},
        DAILIES_ENERGY: {"needsStage": True, "notWorking": True, "label": "Do dailies and Trailblaze Power",
            "tip": lambda *_: ("Starts HSR, logs in, does your dailies, then uses all Trailblaze Power.\n"
                "Currently configured auto-farm stage: " + LaunchOption.SelectedPresetStage())},
        EVERYTHING: {"needsStage": True, "notWorking": True, "label": "Do everything",
            "tip": lambda *_: ("Starts HSR, logs in, does your dailies, then uses all Trailblaze Power.\n"
                "Currently configured auto-farm stage: " + LaunchOption.SelectedPresetStage())},
    }

    @staticmethod
    def SelectedPresetStage() -> str:
        ids = PresetStageIDs()
        if (ids[0] == 0) or (ids[1] == 0):
            return "not configured yet"
        return StageDatabase.GetInstance().GetNameByID(ids[0], ids[1])
