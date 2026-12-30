"""HSR-Automaton's INI files: their layout, defaults and comments, and the only place
their defaults are defined. automaton_gui/config/Inischema.py keeps every user's files
in step with this at startup. A file's version goes up only for a change that
needs migrations, which are listed under that version."""

from automaton_gui.config.Inischema import DeleteKey, IniFile, Key, MapValue, MoveKey, RenameKey, Section, SetKey
from automaton_gui.config.SharedKeys import (
    SETUP_DONE_KEY,
    BackupKeys,
    ContextActionKeys,
    DevKeys,
    HoldClickKeys,
    LaunchDisplayKeys,
    ModsToggleKey,
    OverlayHotkeyKeys,
    OverlayKeys,
    QoLKeys,
    RemoteKeys,
    SetupKeys,
    XxmiKeys,
)

CONF = IniFile(
    version=13,
    header="### DO NOT put comments after the value ###",
    sections=[
        Section("General", [
            Key("game_exe", "", r"""
                Full path to your HSR executable, picked in General settings > Game & launch."""),
            *XxmiKeys(),
            *LaunchDisplayKeys(),
            Key("log_level", "INFO", "Log levels available: VERBOSE, DEBUG, INFO, WARNING, ERROR, FATAL"),
            Key("language", "en", "Interface and detection language. Available: en"),
            Key("theme", "Win11Light", "GUI theme. Set from the Theme menu."),
            Key("launchMode", "launch_menu", r"""
                Choose the way the game is launched
                      launch_menu - Open the launch menu
                      open_game - Open the game
                      log_in - Log in
                      dailies - Do dailies
                      dailies_energy - Do dailies and Trailblaze Power
                      everything - Do everything
                      everything_all - Do everything for all"""),
            Key("show_report", 1, "Show a report at the end of a macro to see what it has done"),
            *OverlayKeys(),
            Key("activeAccount", 0, "Which account the automaton runs as. Value: 0-9"),
            *RemoteKeys(),
            Key("localStageChosen", 0, "Set by the launch window for one run, the automaton clears it"),
            *SetupKeys(),
        ]),
        Section("EventReminders", [
            Key("pre_combat_reminder", 1, r"""
                A Reminder for various important Events, that will show up before you select a stage in the GUI.
                Event dates come from the published calendar."""),
        ]),
        Section("GameKeySettings", [
            Key("phone_key", "esc"),
            Key("events_key", "F1"),
            Key("battlepass_key", "F2"),
            Key("interastral_peace_guide_key", "F4"),
            Key("bag_key", "b"),
            Key("move_forward_key", "w"),
            Key("technique_key", "e"),
            Key("battle_speed_key", "b"),
            Key("battle_auto_key", "v"),
            ModsToggleKey(),
        ]),
        Section("QoLKeys", QoLKeys()),
        Section("HotkeySettings", [
            r"""
                ### Macro keys ###""",
            Key("DoTrainingHK", "~Tab & 1"),
            Key("BattlePassHK", "~Tab & 2"),
            Key("MailHK", "~Tab & 3"),
            Key("AssignmentHK", "~Tab & 4"),
            Key("HandleContextHK", "~XButton1"),
            Key("DivergentUniverseHK", "~Alt & X"),
            Key("AutoWalkHK", ""),
            Key("ExitGameHK", "~Tab & 5"),
            Key("RelogHK", "~Tab & 6"),
            Key("NoticesHK", "~Tab & 7"),
            Key("SupportCharacterHK", "~Tab & 8"),
            Key("AchievementsHK", "~Tab & 9"),
            "### Account login keys ###",
            Key("Account0HK", "~NumpadIns"),
            Key("Account1HK", "~NumpadEnd"),
            Key("Account2HK", "~NumpadDown"),
            Key("Account3HK", "~NumpadPgDn"),
            Key("Account4HK", "~NumpadLeft"),
            Key("Account5HK", "~NumpadClear"),
            Key("Account6HK", "~NumpadRight"),
            Key("Account7HK", "~NumpadHome"),
            Key("Account8HK", "~NumpadUp"),
            Key("Account9HK", "~NumpadPgUp"),
            Key("AccountSelectorHK", "+Home"),
            r"""
                ### Combo macros ###
                DoDailies = "Battle Pass + Assignments + Mail + Support rewards + Achievements + Notices + Dailies".
                Achievements and Notices only run when the account has them switched on.
                DoDailiesEnergy = "Combat + DoDailies, with the Battle Pass last" via a GUI selection.
                DoDailiesEnergyPreset = "Combat + DoDailies, with the Battle Pass last" on the saved stage, without the picker.""",
            Key("DoDailiesHK", "F7"),
            Key("DoDailiesEnergyHK", "F8"),
            Key("DoDailiesEnergyPresetHK", "~Alt & F8"),
            r"""
                ### Macro menu ###
                Shows all implemented macros in an menu
                Read [Help] within the menu for more information""",
            Key("MacroMenuHK", "Home"),
            r"""
                ### AHK Utility keys ###
                Suspend the script: Pause Key
                Reset the script to its initial status: Insert Key
                Kill the script execution: Del Key
                Show or hide the status overlay: End Key""",
            Key("PauseHK", "Pause"),
            Key("ReloadHK", "Insert"),
            Key("ExitHK", "Delete"),
            *OverlayHotkeyKeys(),
            *HoldClickKeys(),
            *ContextActionKeys(),
        ]),
        Section("Backups", BackupKeys()),
        Section("Dev", DevKeys()),
    ],
    migrations={
        # 420, the old "ask every time", is now 0 like the launch menu dropdown offers
        1: [MapValue("General", "launchMode", {"420": "0"})],
        # combo hotkeys renamed to ZZZ's Basic / Interactive names
        2: [
            RenameKey("HotkeySettings", "BaseAutomationHK", "BasicAutomatonHK"),
            RenameKey("HotkeySettings", "FullAutomationHK", "InteractiveAutomatonHK"),
        ],
        # end_screen is per account now, in Accounts.ini like ZZZ
        3: [DeleteKey("General", "end_screen")],
        # the hold-to-click checkbox became a row with its own key
        4: [RenameKey("HotkeySettings", "XButton2AutoClick", "HoldClickEnabled")],
        # dev keys live in [Dev] now, and the Dev switch with them
        5: [
            MoveKey("HotkeySettings", "Dev", "Dev"),
            MoveKey("HotkeySettings", "ShowPixelHK", "Dev", "ShowPixel"),
            MoveKey("HotkeySettings", "ShowPixel", "Dev", "ShowPixel"),
            MoveKey("HotkeySettings", "TestFunctionHK", "Dev", "TestFunction"),
            MoveKey("HotkeySettings", "TestFunction", "Dev", "TestFunction"),
        ],
        # the macro menu and suspend hotkeys carry the HK suffix like the rest
        6: [
            RenameKey("HotkeySettings", "MacroGUI", "MacroMenuHK"),
        ],
        # the launch paths are named after the exe they point to
        7: [
            RenameKey("General", "game_path", "game_exe"),
            RenameKey("General", "xxmi_path", "xxmi_exe"),
        ],
        # the contextual hotkey keeps the mouse's native back button, and two game keys nothing read are gone
        8: [
            MapValue("HotkeySettings", "HandleContextHK", {"XButton1": "~XButton1"}),
            DeleteKey("GameKeySettings", "characters_key"),
            DeleteKey("GameKeySettings", "team_lineup_key"),
        ],
        # every hotkey key ends in HK, the dev keys too
        9: [
            RenameKey("Dev", "ShowPixel", "ShowPixelHK"),
            RenameKey("Dev", "TestFunction", "TestFunctionHK"),
            RenameKey("Dev", "KeyRecorder", "KeyRecorderHK"),
        ],
        # AutoItem is gone, HSR has no item to spam
        10: [DeleteKey("GameKeySettings", "use_item_key")],
        # a conf from before the setup wizard belongs to an install that is already set up
        11: [SetKey("General", SETUP_DONE_KEY, 1)],
        # the dailies hotkeys are named after the macros they run
        12: [
            RenameKey("HotkeySettings", "BasicAutomatonHK", "DoDailiesHK"),
            RenameKey("HotkeySettings", "InteractiveAutomatonHK", "DoDailiesEnergyHK"),
            RenameKey("HotkeySettings", "DailiesHK", "DoTrainingHK"),
        ],
        # launch modes are stored by key, not by their place in the menu; the table is the
        # numbering as it was, unknown values stay and open the launch menu
        13: [MapValue("General", "launchMode", {
            "0": "launch_menu", "1": "open_game", "2": "log_in", "3": "dailies",
            "4": "dailies_energy", "5": "everything",
        })],
    },
)


ACCOUNTS = IniFile(
    version=2,
    header=r"""
        List of accounts that you want to use in the account switcher

        Edit using the editor""",
    sections=[
        Section("Account", [
            Key("AccountName", ""),
            Key("mail", ""),
            Key("passwd", "", secret=True),
            Key("uid", ""),
            Key("Server", "europe"),
            Key("max_attempts_per_run", 24),
            Key("DefaultTeam", 0),
            Key("OrnamentTeam", 1),
            Key("SupportCharacter", 0),
            Key("SupportNumber", 1),
            Key("CouponWeekStart", 900),
            Key("CouponReserve", 700),
            Key("end_screen", 0),
            Key("NoticesInDailies", 0),
            Key("AchievementsInDailies", 0),
            Key("WeeklyEcho", 0),
            Key("WeeklyEchoStageID", 0),
            Key("PresetModeSkipSelect", 0),
            Key("PresetModeStageTypeID", 0),
            Key("PresetModeStageID", 0),
        ], repeated=True),
        Section("Accounts", [Key("nextId", 0)]),
    ],
    migrations={
        # refills are planned per run in the stage picker now
        2: [DeleteKey("Account*", "use_reserved_power")],
    },
)

SAV = IniFile(
    version=1,
    header="## Saved state for {app}",
    sections=[
        Section("State", [
            Key("StageTypeID", 1),
            Key("StageID", 1),
            # the last UID seen in game, and when
            Key("lastUid", ""),
            Key("lastUidAt", ""),
        ]),
        Section("Account", [
            # when each account was last in game, for the account switcher
            Key("lastUsedAt", ""),
            # what was last read in game, and when, for the manager
            Key("immersifiersCount", ""),
            Key("immersifiersAt", ""),
            Key("couponsCount", ""),
            Key("couponsAt", ""),
        ], repeated=True),
    ],
)

FILES = {"conf": CONF, "accounts": ACCOUNTS, "sav": SAV}
