from automaton_gui.screens.accounts.AccountManager import AccountManagerEditor
from automaton_gui.screens.settings.schema.IniFile import IniApply


def test_AccountFieldsAreLoginServerAndRunOptions(qapp, tmp_path):
    f = tmp_path / "Accounts.ini"
    IniApply(f, {("Account0", "mail"): "player@example.invalid"})
    editor = AccountManagerEditor(f)
    assert list(editor._controls) == [
        "Account0.AccountName",
        "Account0.mail",
        "Account0.Server",
        "Account0.passwd",
        "Account0.uid",
        "Account0.max_attempts_per_run",
        "Account0.end_screen",
        "Account0.DefaultTeam",
        "Account0.SupportCharacter",
        "Account0.SupportNumber",
        "Account0.NoticesInDailies",
        "Account0.AchievementsInDailies",
        "Account0.PresetModeSkipSelect",
        "Account0.WeeklyEcho",
    ]
    assert editor._controls["Account0.Server"].currentData() == "europe"


def test_MaxAttemptsStopsAtTheTrailblazePowerCap(qapp, tmp_path):
    editor = AccountManagerEditor(tmp_path / "Accounts.ini")
    attempts = editor._controls["Account0.max_attempts_per_run"]
    assert attempts.value() == 24
    attempts.setValue(99)
    assert attempts.value() == 24


def test_EndScreenOffersBagAndEvents(qapp, tmp_path):
    editor = AccountManagerEditor(tmp_path / "Accounts.ini")
    endScreen = editor._controls["Account0.end_screen"]
    assert [endScreen.itemData(i) for i in range(endScreen.count())] == [0, 1]
    assert endScreen.currentData() == 0
