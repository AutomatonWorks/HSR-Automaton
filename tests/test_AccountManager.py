from automaton_gui.screens.accounts.AccountManager import AccountManagerEditor


def test_MaxAttemptsStopsAtTheTrailblazePowerCap(qapp, tmp_path):
    editor = AccountManagerEditor(tmp_path / "Accounts.ini")
    attempts = editor._controls["Account0.max_attempts_per_run"]
    assert attempts.value() == 24
    attempts.setValue(99)
    assert attempts.value() == 24
