from __future__ import annotations

from automaton_gui.config.Inischema import FindSchema, LoadSchema
from automaton_gui.runtime.I18n import T
from automaton_gui.screens.settings.GeneralTabs import GeneralTabs, LaunchDisplaySettings
from automaton_gui.screens.settings.QolSettings import QolButtonsTab
from automaton_gui.screens.settings.schema.SettingsSchema import (
    BoolSetting,
    ChoiceSetting,
    GameKeySetting,
    GridSection,
    Group,
    HotkeySetting,
    LabeledSection,
    NumberSetting,
    PasswordSetting,
    Setting,
    SettingGroup,
    SettingTab,
    TextSetting,
)
from automaton_gui.screens.settings.schema.SharedSettings import (
    AccountSwitcherSection,
    AutomatonControlsTab,
    GameKeysTab,
    MacrosTab,
    ModsToggleSection,
    XxmiSettings,
)
from hsr_automaton.Constants import App

# Per-game conf schema: the field lists the GUI's general and keybinds editors wrap into IniEditors, plus
# AccountSchema (used by the account manager) and the key strings and constants the GUI screens read.

APP_NAME = "HSR-Automaton"
# the file names the game executable may have; the setup and General settings refuse any other
GAME_EXE_NAMES = ("StarRail.exe",)
# the game's id in HoYoPlay, to find its executable; "" for a game that is not there
HOYOPLAY_ID = "hkrpg_global"

# defaults come from the INI schema, app/utils/config/IniGenerator.py
INI_FILES = LoadSchema(FindSchema(__file__)).FILES
CONF = INI_FILES["conf"]
ACCOUNTS = INI_FILES["accounts"]

DAILIES_AREA_DEFAULT = 0  # skeleton: no dailies areas

# "" gates the associated UI off.
ACCOUNT_NAME_KEY = "AccountName"
PRESET_TYPE_KEY = "PresetModeStageTypeID"
PRESET_STAGE_KEY = "PresetModeStageID"
PRESET_SKIP_KEY = "PresetModeSkipSelect"
OPTIMIZE_RUNS = False
# StageType.ECHO_OF_WAR, which cannot be imported here: it needs the registered game
ECHO_OF_WAR_TYPE = 6

MAIL_FIELD_WIDTH = 210


def GeneralSchema(
    languages: list,
    languageDefault: object,
    launchModes: list,
    # no per-account conf here, the account picker is ZZZ only
    accountChoices: list | None = None,
    strings: dict | None = None,
) -> list[SettingTab]:
    def Gt(key: str, default: str) -> str:
        return T(strings, f"general_settings.{key}", default)

    return GeneralTabs(
        CONF,
        strings,
        gameExeHelp="Path to your HSR installation exe.",
        languages=languages,
        languageDefault=languageDefault,
        launchModes=launchModes,
        accountChoices=accountChoices,
        activeAccountHelp=(
            "Which account the automaton runs as. Each account has its own "
            "server (set it under Account settings).\nThe account switcher "
            "hotkeys also change this."
        ),
        launchExtras=XxmiSettings(strings),
        automatonSections=[
            LabeledSection(
                "EventReminders",
                Gt("section_event_reminders", "Event reminders"),
                BoolSetting(
                    "pre_combat_reminder",
                    Gt("pre_combat_reminder.label", "Pre-combat reminder"),
                    default=CONF.Default("EventReminders", "pre_combat_reminder"),
                    help=Gt(
                        "pre_combat_reminder.help",
                        "A reminder for various important Events, shown before you select a "
                        "stage in the GUI.\nEvent dates come from the published calendar.",
                    ),
                ),
            ),
        ],
    )


def LaunchOptions(strings: dict | None = None) -> list[Setting]:
    """The [General] launch settings the setup wizard's Game step shows under the executables."""
    return LaunchDisplaySettings(CONF, strings)


def KeybindsSchema(strings: dict | None = None) -> list[SettingTab]:
    def Kt(key: str, default: str) -> str:
        return T(strings, f"keybinds.{key}", default)

    def Gk(key: str, labelKey: str, labelDefault: str) -> Setting:
        return GameKeySetting(key, Kt(labelKey, labelDefault), default=CONF.Default("GameKeySettings", key))

    # the game uses these keys for something else outside of a fight
    def Bk(key: str, labelKey: str, labelDefault: str) -> Setting:
        return GameKeySetting(key, Kt(labelKey, labelDefault), default=CONF.Default("GameKeySettings", key),
                              conflictGroup="battle")

    def Hk(key: str, labelKey: str, labelDefault: str) -> Setting:
        return HotkeySetting(key, Kt(labelKey, labelDefault), default=CONF.Default("HotkeySettings", key))

    loginHotkeys = []
    accountSections = []
    if App.accountSwitching:
        loginHotkeys = [Hk("ExitGameHK", "exit_game", "Log out"), Hk("RelogHK", "relog", "Relog")]
        accountSections = [AccountSwitcherSection(CONF, strings)]

    return [
        MacrosTab(
            strings,
            LabeledSection(
                "HotkeySettings",
                Kt("section_macros", "Hotkeys - Macros"),
                Hk("DoTrainingHK", "do_training", "Do daily training"),
                Hk("BattlePassHK", "battle_pass", "Battle pass"),
                Hk("MailHK", "mail", "Mail"),
                Hk("NoticesHK", "notices", "Notices"),
                Hk("AssignmentHK", "assignments", "Assignments"),
                Hk("SupportCharacterHK", "support_rewards", "Support rewards"),
                Hk("AchievementsHK", "achievements", "Achievements"),
                Hk("DivergentUniverseHK", "divergent_universe", "Divergent Universe"),
                Hk("HandleContextHK", "contextual_macro", "Contextual macro"),
                Hk("AutoWalkHK", "auto_walk", "Auto walk"),
                *loginHotkeys,
            ),
            LabeledSection(
                "HotkeySettings",
                Kt("section_combos", "Hotkeys - Combos and suites"),
                Hk("DoDailiesHK", "do_dailies", "Do dailies"),
                Hk("DoDailiesEnergyHK", "do_dailies_energy", "Do dailies and Trailblaze Power"),
                Hk("DoDailiesEnergyPresetHK", "do_dailies_energy_preset", "Do preset stage"),
            ),
            *accountSections,
        ),
        AutomatonControlsTab(CONF, strings),
        GameKeysTab(
            strings,
            GridSection(
                "GameKeySettings",
                Kt("section_game_keys", "Game keys"),
                [Gk("phone_key", "phone", "Phone"), Gk("events_key", "events", "Events")],
                [Gk("battlepass_key", "battle_pass", "Battle pass"),
                 Gk("interastral_peace_guide_key", "guide", "Interastral Peace Guide")],
                [Gk("bag_key", "bag", "Bag"), Gk("move_forward_key", "move_forward", "Move forward")],
                [Gk("technique_key", "technique", "Technique")],
            ),
            GridSection(
                "GameKeySettings",
                Kt("section_battle_keys", "Game keys - In battle"),
                [Bk("battle_speed_key", "battle_speed", "Battle speed"),
                 Bk("battle_auto_key", "battle_auto", "Auto-battle")],
            ),
            ModsToggleSection(CONF, strings),
            columns=1,
        ),
        QolButtonsTab(CONF, strings),
    ]


def AccountSchema(
    dailiesAreas: list, dailiesDefault: object, strings: dict | None = None
) -> list[SettingGroup]:
    """The per-account form. The preset stage itself is not a Setting: the account manager
    opens the launch window's stage picker and writes PRESET_TYPE_KEY/PRESET_STAGE_KEY."""
    def At(key: str, default: str) -> str:
        return T(strings, f"account_settings.{key}", default)

    return [
        _AccountGroup(At),
        _RunGroup(At),
        _TeamGroup(At),
        _DailiesGroup(At),
        Group(At("group.auto_farm", "Preset stage"), [BoolSetting(
            PRESET_SKIP_KEY,
            At("preset_skip.label", "Skip stage picker"),
            default=ACCOUNTS.Default("Account", "PresetModeSkipSelect"),
            help=At(
                "preset_skip.help",
                "Run the configured stage straight away instead of opening the "
                "picker when this launch mode starts.",
            ),
        )], [BoolSetting(
            "WeeklyEcho",
            At("weekly_echo.label", "Weekly Echo of War"),
            default=ACCOUNTS.Default("Account", "WeeklyEcho"),
            help=At("weekly_echo.help", "The preset run first uses this week's Echo of War attempts on the chosen stage."),
            stageKey="WeeklyEchoStageID", stageType=ECHO_OF_WAR_TYPE,
        )]),
    ]


def _AccountGroup(At) -> SettingGroup:
    accountName = TextSetting(
        ACCOUNT_NAME_KEY,
        At("account_name.label", "Name"),
        default=ACCOUNTS.Default("Account", "AccountName"),
        help=At("account_name.help", "Display name for this account. Falls back to the mail if blank."),
    )
    mail = TextSetting(
        "mail", At("mail.label", "Mail"), width=MAIL_FIELD_WIDTH, help=At("mail.help", "Game login mail."),
    )
    password = PasswordSetting(
        "passwd", At("password.label", "Password"), help=At("password.help", "Encrypted for this Windows user."),
    )
    uid = TextSetting(
        "uid", At("uid.label", "UID"), digitsOnly=True, help=At("uid.help", "Checked in game before a run on this account."),
    )
    server = ChoiceSetting(
        "Server",
        At("server.label", "Server"),
        [
            ("america", At("server.america", "America (UTC-5)")),
            ("europe", At("server.europe", "Europe (UTC+1)")),
            ("asia", At("server.asia", "Asia / TW, HK, MO (UTC+8)")),
        ],
        default=ACCOUNTS.Default("Account", "Server"),
        help=At("server.help", "Server this account plays on. Daily and weekly resets follow its time zone."),
    )
    return Group(At("group.account", "Account"), [accountName, mail], [server, password], [uid])


def _RunGroup(At) -> SettingGroup:
    maxAttempts = NumberSetting(
        "max_attempts_per_run",
        At("max_attempts_per_run.label", "Max attempts per run"),
        default=ACCOUNTS.Default("Account", "max_attempts_per_run"), min=1, max=24,
        help=At(
            "max_attempts_per_run.help",
            "Max amount of attempts used per run. Stage types with a lower limit keep theirs.",
        ),
    )
    endScreen = ChoiceSetting(
        "end_screen",
        At("end_screen.label", "End screen"),
        [
            [0, At("end_screen.option_bag", "Bag")],
            [1, At("end_screen.option_events", "Events")],
        ],
        default=ACCOUNTS.Default("Account", "end_screen"),
        help=At("end_screen.help", "After a big Macro Combination, you will end in the selected screen."),
    )
    return Group(At("group.run", "Run options"), [maxAttempts, endScreen])


def _TeamGroup(At) -> SettingGroup:
    defaultTeam = NumberSetting(
        "DefaultTeam",
        At("default_team.label", "Team"),
        default=ACCOUNTS.Default("Account", "DefaultTeam"), min=0, max=12,
        help=At(
            "default_team.help",
            "Number of the team used for fights, as the game shows it. 0 keeps the team selected in the game. "
            "Ornament Extraction has its own.",
        ),
    )
    ornamentTeam = NumberSetting(
        "OrnamentTeam",
        At("ornament_team.label", "Ornament Extraction team"),
        default=ACCOUNTS.Default("Account", "OrnamentTeam"), min=1, max=12,
        help=At(
            "ornament_team.help",
            "Place in the Preset Lineup list of Ornament Extraction, counted from the top. Only used there.",
        ),
    )
    supportCharacter = ChoiceSetting(
        "SupportCharacter",
        At("support_character.label", "Support character"),
        [
            [0, At("support_character.option_none", "None")],
            [1, At("support_character.option_replace", "Replace own")],
            [2, At("support_character.option_number", "Number")],
        ],
        default=ACCOUNTS.Default("Account", "SupportCharacter"),
        help=At(
            "support_character.help",
            "Character of another player used for fights. Replace own takes the first one that is also in your team, "
            "Number the one at that place in the list.",
        ),
    )
    supportNumber = NumberSetting(
        "SupportNumber",
        At("support_number.label", "Support number"),
        default=ACCOUNTS.Default("Account", "SupportNumber"), min=1, max=9,
        help=At("support_number.help", "Place in the game's support list, counted from the top."),
        shownWhen=("SupportCharacter", 2), beside="SupportCharacter",
    )
    return Group(At("group.team", "Team and support"), [defaultTeam, ornamentTeam], [supportCharacter, supportNumber])


def _DailiesGroup(At) -> SettingGroup:
    notices = BoolSetting(
        "NoticesInDailies",
        At("notices_in_dailies.label", "Notices in dailies"),
        default=ACCOUNTS.Default("Account", "NoticesInDailies"),
        help=At("notices_in_dailies.help", "Notices as part of the dailies."),
    )
    achievements = BoolSetting(
        "AchievementsInDailies",
        At("achievements_in_dailies.label", "Achievements in dailies"),
        default=ACCOUNTS.Default("Account", "AchievementsInDailies"),
        help=At("achievements_in_dailies.help", "Achievements as part of the dailies."),
    )
    return Group(At("group.dailies", "Dailies"), [notices, achievements])
