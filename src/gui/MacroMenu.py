from automaton_commons.gui.MacroMenuCore import MacroMenuCore
from automaton_commons.i18n.Locale import Locale


def _Dailies():
    from hsr_automaton.dailies.Dailies import Dailies
    return Dailies.DoDailies()


def _Mail():
    from hsr_automaton.dailies.Mail import Mail
    return Mail.ClaimAllMail()


def _BattlePass():
    from hsr_automaton.dailies.BattlePass import BattlePass
    return BattlePass.Claim()


def _Assignments():
    from hsr_automaton.dailies.Assignments import Assignments
    return Assignments.ClaimAssignments()


def _Suites():
    from hsr_automaton.suites.MacroSuites import MacroSuites
    return MacroSuites


class MacroMenu(MacroMenuCore):
    # Item fields are described in MacroMenuCore.
    @classmethod
    def Sections(cls) -> list[dict]:
        return [
            {"title": Locale.Get("macro.section.unique"), "cols": 4, "items": [
                {"id": "dailies", "label": Locale.Get("macro.label.dailies"), "run": _Dailies},
                {"id": "mail", "label": Locale.Get("macro.label.mail"), "run": _Mail},
                {"id": "battle_pass", "label": Locale.Get("macro.label.battle_pass"), "run": _BattlePass},
                {"id": "assignments", "label": Locale.Get("macro.label.assignments"), "run": _Assignments},
            ]},
            {"title": Locale.Get("macro.section.combo"), "cols": 2, "items": [
                {"id": "basic_automaton", "label": Locale.Get("macro.label.basic_automaton"),
                 "run": lambda: _Suites().BasicAutomaton()},
                {"id": "interactive_automaton", "label": Locale.Get("macro.label.interactive_automaton"),
                 "run": lambda: _Suites().InteractiveAutomaton(), "gui": True},
            ]},
        ]
