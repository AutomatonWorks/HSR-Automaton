"""The manager's warning before dailies that are already done: what the locks op says about them."""

import pytest

from automaton_commons.remote import RemoteLocks
from automaton_commons.utils.config.SettingsCache import SettingsCache
from automaton_commons.utils.lifecycle import AppBootstrap
from automaton_commons.utils.storage.FileHelper import FileHelper
from hsr_automaton.gui.MacroMenu import MacroMenu
from hsr_automaton.types.LaunchOption import LaunchOption
from hsr_automaton.utils.locks.Lock import Lock


@pytest.mark.parametrize("isDone", [False, True])
def test_TheDailiesModeAndMacroFollowTheLock(host, monkeypatch, isDone):
    monkeypatch.setattr(AppBootstrap, "Lock", Lock)
    monkeypatch.setattr(AppBootstrap, "LaunchOption", LaunchOption)
    monkeypatch.setattr(AppBootstrap, "MacroMenu", MacroMenu)
    with open(FileHelper.GetAccountFileLocation(), "w", encoding="utf-8") as file:
        file.write("[Account0]\nmail=a\n")
    SettingsCache.Invalidate()
    if isDone:
        Lock.UpdateLock(Lock.DAILIES, account="0")

    reply = RemoteLocks.Handle({"v": 1, "op": "locks", "account": "0"})

    assert reply["modes"] == [{"key": LaunchOption.DAILIES, "lock": Lock.DAILIES, "blocks": isDone}]
    assert reply["macros"] == [{"id": "do_dailies", "lock": Lock.DAILIES, "blocks": isDone}]
