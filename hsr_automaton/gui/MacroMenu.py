from automaton_commons.gui.menus.MacroMenuCore import MacroMenuCore
from automaton_commons.gui.menus.StageSelectCore import PresetSkipReady
from automaton_commons.i18n.Locale import Locale
from hsr_automaton.Constants import App
from hsr_automaton.utils.locks.Lock import Lock


def _Dailies():
    from hsr_automaton.dailies.Dailies import Dailies
    return Dailies.DoDailies()


def _Mail():
    from hsr_automaton.dailies.Mail import Mail
    return Mail.ClaimAllMail()


def _Notices():
    from hsr_automaton.dailies.Notices import Notice
    return Notice.ResolveNotices()


def _BattlePass():
    from hsr_automaton.dailies.BattlePass import BattlePass
    return BattlePass.Claim()


def _Assignments():
    from hsr_automaton.dailies.Assignments import Assignments
    return Assignments.ClaimAssignments()


def _SupportRewards():
    from hsr_automaton.dailies.SupportCharacter import SupportCharacter
    return SupportCharacter.ClaimRewards()


def _Achievements():
    from hsr_automaton.dailies.Achievements import Achievements
    return Achievements.ClaimAchievements()


def _Suites():
    from hsr_automaton.suites.MacroSuites import MacroSuites
    return MacroSuites


class MacroMenu(MacroMenuCore):
    PresetRow = True
    AccountSwitcher = App.accountSwitching

    # Item fields are described in MacroMenuCore.
    @classmethod
    def Sections(cls) -> list[dict]:
        return [
            {"title": Locale.Get("macro.section.unique"), "cols": 4, "balance": True, "items": [
                {"id": "do_training", "label": Locale.Get("macro.label.do_training"), "run": _Dailies},
                {"id": "mail", "label": Locale.Get("macro.label.mail"), "run": _Mail},
                {"id": "notices", "label": Locale.Get("macro.label.notices"), "run": _Notices},
                {"id": "battle_pass", "label": Locale.Get("macro.label.battle_pass"), "run": _BattlePass},
                {"id": "assignments", "label": Locale.Get("macro.label.assignments"), "run": _Assignments},
                {"id": "support_rewards", "label": Locale.Get("macro.label.support_rewards"), "run": _SupportRewards},
                {"id": "achievements", "label": Locale.Get("macro.label.achievements"), "run": _Achievements},
            ]},
            {"title": Locale.Get("macro.section.combo"), "cols": 3, "items": [
                {"id": "do_dailies", "label": Locale.Get("macro.label.do_dailies"),
                 "run": lambda: _Suites().DoDailies(), "lock": Lock.DAILIES},
                {"id": "do_dailies_energy", "label": Locale.Get("macro.label.do_dailies_energy"),
                 "run": lambda: _Suites().DoDailiesEnergy(),
                 "menuRun": lambda: (_Suites().DoDailiesEnergyPreset() if PresetSkipReady()
                                     else _Suites().DoDailiesEnergy()),
                 "gui": True, "stagePicker": "interactive"},
                {"id": "do_everything", "label": Locale.Get("macro.label.do_everything"),
                 "run": lambda: _Suites().DoEverything(),
                 "menuRun": lambda: _Suites().DoEverything(PresetSkipReady()),
                 "gui": True, "stagePicker": "interactive"},
            ]},
        ]
