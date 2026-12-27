import pytest

from automaton_gui.config.Inischema import FindSchema, IniData, LoadSchema, Render, Update
from automaton_gui.config.SharedKeys import SETUP_DONE_KEY
from automaton_gui.preview.Fakes import FAKE_LANGUAGE_DEFAULT, FAKE_LANGUAGES, FAKE_LAUNCH_MODES
from automaton_gui.runtime import Game as game_conf
from automaton_gui.screens.settings.schema.ConfCommon import GeneralEditor, KeybindsEditor
from automaton_gui.screens.settings.schema.IniFile import IniRead
from automaton_gui.screens.settings.schema.SharedSettings import LOG_LEVELS
from hsr_automaton import Main
from hsr_automaton.dailies.Notices import Notice
from hsr_automaton.gui import GameConf as hsr_game_conf
from hsr_automaton.gui.GameConf import GeneralSchema, KeybindsSchema
from hsr_automaton.suites.MacroSuites import MacroSuites
from hsr_automaton.types.LaunchOption import LaunchOption
from hsr_automaton.utils.hotkeys.Key import Key, _KeyProperty


def _General(file, **kw):
    # Runtime carries no fake data; the dev tests inject the dropdown data
    # the same way config_menu does from the real config payload.
    kw.setdefault("languages", FAKE_LANGUAGES)
    kw.setdefault("languageDefault", FAKE_LANGUAGE_DEFAULT)
    kw.setdefault("launchModes", FAKE_LAUNCH_MODES)
    return GeneralEditor(file, **kw)


# ---- ini schema ----
def test_GameSchemaLoadsAndFeedsGameConf():
    files = LoadSchema(FindSchema(hsr_game_conf.__file__)).FILES
    assert set(files) == {"conf", "accounts", "sav"}
    assert game_conf.CONF.Checksum() == files["conf"].Checksum()
    for name, schema in files.items():
        text = Render(schema, IniData(), "App")
        assert text.endswith(f"[Meta]\r\nversion={schema.version}\r\nschema={schema.Checksum()}\r\n"), name
        for section in schema.sections:
            if (not section.repeated) and (not section.free):
                assert f"[{section.name}]\r\n" in text, (name, section.name)


def test_PasswordIsStoredEncrypted():
    assert game_conf.ACCOUNTS.IsSecret("Account0", "passwd")
    assert not game_conf.ACCOUNTS.IsSecret("Account0", "mail")


# ---- general schema structure ----
def test_GeneralHasEverySetting(qapp, tmp_path):
    editor = _General(tmp_path / "g.conf")
    for name in (
        "General.game_exe",
        "General.xxmi_exe",
        "General.xxmi_enabled",
        "General.log_level",
        "General.language",
        "General.launchMode",
        "General.show_report",
        "General.overlay_enabled",
        "EventReminders.pre_combat_reminder",
    ):
        assert name in editor._controls


def test_GeneralDefaults(qapp, tmp_path):
    editor = _General(tmp_path / "g.conf")
    assert editor._controls["General.log_level"].currentText() == game_conf.CONF.Default("General", "log_level")
    assert editor._controls["General.show_report"].isChecked()
    assert editor._controls["EventReminders.pre_combat_reminder"].isChecked()
    # the conf starts on "Ask every time"
    assert editor._controls["General.launchMode"].currentData() == game_conf.CONF.Default("General", "launchMode")


def test_GeneralRoundTripsToConf(qapp, tmp_path):
    conf = tmp_path / "hsr.conf"
    editor = _General(conf)
    editor._controls["General.log_level"].setCurrentIndex(LOG_LEVELS.index("DEBUG"))
    editor._controls["General.show_report"].setChecked(False)
    editor._controls["EventReminders.pre_combat_reminder"].setChecked(False)
    editor._controls["General.launchMode"].setCurrentIndex(0)  # open_game
    editor.Save()

    assert IniRead(conf, "General", "log_level") == "DEBUG"
    assert IniRead(conf, "General", "show_report") == "0"
    assert IniRead(conf, "EventReminders", "pre_combat_reminder") == "0"
    assert IniRead(conf, "General", "launchMode") == "open_game"


# ---- keybinds schema structure ----
def test_KeybindsTabs(qapp, tmp_path):
    editor = KeybindsEditor(tmp_path / "k.conf")
    labels = [label for label, _ in editor._pages]
    assert labels == ["Macros", "Automaton controls", "Game", "QoL buttons"]


def test_KeybindsOfferHsrMacrosAndTheAccountSwitcher(qapp, tmp_path):
    editor = KeybindsEditor(tmp_path / "k.conf")
    for key in ("DoTrainingHK", "BattlePassHK", "MailHK", "NoticesHK", "AssignmentHK", "SupportCharacterHK",
                "AchievementsHK", "DivergentUniverseHK",
                "HandleContextHK", "AutoWalkHK", "DoDailiesHK", "DoDailiesEnergyHK",
                "DoDailiesEnergyPresetHK", "Account0HK", "ExitGameHK", "RelogHK"):
        assert f"HotkeySettings.{key}" in editor._controls


def test_PresetStageHotkeyMatchesTheConfDefaultAndRunsThePreset(monkeypatch):
    ran = []
    monkeypatch.setattr(Main.StatusOverlay, "RunMacro", lambda label, fn: fn())
    monkeypatch.setattr(MacroSuites, "DoDailiesEnergyPreset", lambda: ran.append("preset"))
    hotkey = next(entry for entry in Main.HotkeyDefs() if entry["name"] == "DoDailiesEnergyPresetHK")

    hotkey["func"]()

    assert hotkey["default"] == game_conf.CONF.Default("HotkeySettings", "DoDailiesEnergyPresetHK")
    assert ran == ["preset"]


def test_NoticesHotkeyMatchesTheConfDefaultAndRunsNotices(monkeypatch):
    ran = []
    monkeypatch.setattr(Main.StatusOverlay, "RunMacro", lambda label, fn: fn())
    monkeypatch.setattr(Notice, "ResolveNotices", lambda: ran.append("notices"))
    hotkey = next(entry for entry in Main.HotkeyDefs() if entry["name"] == "NoticesHK")

    hotkey["func"]()

    assert hotkey["default"] == game_conf.CONF.Default("HotkeySettings", "NoticesHK")
    assert ran == ["notices"]


def test_EveryGameKeyTheAutomatonReadsHasADefaultAndAKeybindsRow(qapp, tmp_path):
    declared = [(prop._iniKey, prop._default) for prop in vars(Key).values() if isinstance(prop, _KeyProperty)]
    assert declared
    editor = KeybindsEditor(tmp_path / "k.conf")
    for confKey, default in declared:
        assert game_conf.CONF.Default("GameKeySettings", confKey) == default
        assert f"GameKeySettings.{confKey}" in editor._controls


def test_SchemaBuildersArePure(qapp):
    general = GeneralSchema(FAKE_LANGUAGES, "English", [[1, "x"]])
    keybinds = KeybindsSchema()
    labels = [tab.label for tab in keybinds]
    sectionCount = len(keybinds[0].sections)

    assert general[0].sections[0].section == "General"
    assert KeybindsSchema() == keybinds
    assert KeybindsSchema() is not keybinds

    keybinds[0].sections.clear()
    keybinds.pop()
    fresh = KeybindsSchema()
    assert [tab.label for tab in fresh] == labels
    assert len(fresh[0].sections) == sectionCount


# ---- migrations ----
def test_OldConfKeepsItsExePathsUnderTheExeKeys(tmp_path):
    conf = tmp_path / "old.conf"
    conf.write_text(
        "[Meta]\nversion=6\n\n[General]\ngame_path=path\\to\\StarRail.exe\n"
        "xxmi_path=path\\to\\XXMI Launcher.exe\n",
        encoding="utf-8",
    )
    Update(game_conf.CONF, conf, "HSR-Automaton")
    assert IniRead(conf, "General", "game_exe") == "path\\to\\StarRail.exe"
    assert IniRead(conf, "General", "xxmi_exe") == "path\\to\\XXMI Launcher.exe"
    assert IniRead(conf, "General", "game_path", "") == ""
    assert IniRead(conf, "General", "xxmi_path", "") == ""


def test_OldConfGetsTheCombosRenamedAndTheItemKeyDropped(tmp_path):
    conf = tmp_path / "old.conf"
    conf.write_text(
        "[Meta]\nversion=1\n\n[HotkeySettings]\nBaseAutomationHK=F9\nFullAutomationHK=F10\n"
        "\n[GameKeySettings]\nuse_item_key=z\nbag_key=i\n",
        encoding="utf-8",
    )
    Update(game_conf.CONF, conf, "HSR-Automaton")
    assert IniRead(conf, "HotkeySettings", "DoDailiesHK") == "F9"
    assert IniRead(conf, "HotkeySettings", "DoDailiesEnergyHK") == "F10"
    assert IniRead(conf, "HotkeySettings", "BaseAutomationHK", "") == ""
    assert IniRead(conf, "GameKeySettings", "use_item_key", "") == ""
    assert IniRead(conf, "GameKeySettings", "bag_key") == "i"


def test_OldConfGetsTheDailiesHotkeysRenamedAfterTheirMacros(tmp_path):
    conf = tmp_path / "old.conf"
    conf.write_text(
        "[Meta]\nversion=11\n\n[HotkeySettings]\nBasicAutomatonHK=F9\nInteractiveAutomatonHK=F10\n"
        "DailiesHK=F11\n",
        encoding="utf-8",
    )
    Update(game_conf.CONF, conf, "HSR-Automaton")
    assert IniRead(conf, "HotkeySettings", "DoDailiesHK") == "F9"
    assert IniRead(conf, "HotkeySettings", "DoDailiesEnergyHK") == "F10"
    assert IniRead(conf, "HotkeySettings", "DoTrainingHK") == "F11"
    assert IniRead(conf, "HotkeySettings", "DailiesHK", "") == ""


def test_ConfFromBeforeTheWizardCountsAsSetUp(tmp_path):
    conf = tmp_path / "old.conf"
    conf.write_text("[Meta]\nversion=10\n\n[General]\nlog_level=DEBUG\n", encoding="utf-8")
    Update(game_conf.CONF, conf, "HSR-Automaton")
    assert IniRead(conf, "General", SETUP_DONE_KEY) == "1"
    assert IniRead(conf, "Backups", "backup_auto") == str(game_conf.CONF.Default("Backups", "backup_auto"))


def test_NewConfStartsTheWizard(tmp_path):
    conf = tmp_path / "new.conf"
    Update(game_conf.CONF, conf, "HSR-Automaton")
    assert IniRead(conf, "General", SETUP_DONE_KEY) == "0"


@pytest.mark.parametrize("number, mode", [
    ("0", LaunchOption.LAUNCH_GUI),
    ("1", LaunchOption.LAUNCH),
    ("2", LaunchOption.LAUNCH_LOGIN),
    ("3", LaunchOption.DAILIES),
    ("4", LaunchOption.DAILIES_ENERGY),
    ("5", LaunchOption.EVERYTHING),
])
def test_OldConfStoresTheLaunchModeByKey(tmp_path, number, mode):
    conf = tmp_path / "old.conf"
    conf.write_text(f"[Meta]\nversion=12\n\n[General]\nlaunchMode={number}\n", encoding="utf-8")
    Update(game_conf.CONF, conf, "HSR-Automaton")
    assert IniRead(conf, "General", "launchMode") == mode


def test_OldConfKeepsAnUnknownLaunchModeForTheMenuToCatch(tmp_path):
    conf = tmp_path / "old.conf"
    conf.write_text("[Meta]\nversion=12\n\n[General]\nlaunchMode=42\n", encoding="utf-8")
    Update(game_conf.CONF, conf, "HSR-Automaton")
    assert IniRead(conf, "General", "launchMode") == "42"


def test_NewConfOpensTheLaunchMenu(tmp_path):
    conf = tmp_path / "new.conf"
    Update(game_conf.CONF, conf, "HSR-Automaton")
    assert IniRead(conf, "General", "launchMode") == LaunchOption.LAUNCH_GUI


def test_OldAccountsLoseTheReservedPowerSwitch(tmp_path):
    accounts = tmp_path / "Accounts.ini"
    accounts.write_text(
        "[Meta]\nversion=1\n\n[Account0]\nuse_reserved_power=1\nmax_attempts_per_run=6\n"
        "\n[Account1]\nuse_reserved_power=0\n",
        encoding="utf-8",
    )
    Update(game_conf.ACCOUNTS, accounts, "HSR-Automaton")
    assert "use_reserved_power" not in accounts.read_text(encoding="utf-8")
    assert IniRead(accounts, "Account0", "max_attempts_per_run") == "6"
