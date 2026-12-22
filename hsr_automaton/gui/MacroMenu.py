from automaton_commons.gui.menus.MacroMenuCore import MacroMenuCore
from automaton_commons.gui.menus.StageSelectCore import PresetSkipReady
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
    PresetRow = True
    # LoginManager cannot log out or switch accounts yet
    AccountSwitcher = False

    # Item fields are described in MacroMenuCore.
    @classmethod
    def Sections(cls) -> list[dict]:
        return [
            {"title": Locale.Get("macro.section.unique"), "cols": 4, "items": [
                {"id": "do_training", "label": Locale.Get("macro.label.do_training"), "run": _Dailies},
                {"id": "mail", "label": Locale.Get("macro.label.mail"), "run": _Mail},
                {"id": "battle_pass", "label": Locale.Get("macro.label.battle_pass"), "run": _BattlePass},
                {"id": "assignments", "label": Locale.Get("macro.label.assignments"), "run": _Assignments},
            ]},
            {"title": Locale.Get("macro.section.combo"), "cols": 2, "items": [
                {"id": "do_dailies", "label": Locale.Get("macro.label.do_dailies"),
                 "run": lambda: _Suites().DoDailies()},
                {"id": "do_dailies_energy", "label": Locale.Get("macro.label.do_dailies_energy"),
                 "run": lambda: _Suites().DoDailiesEnergy(),
                 "menuRun": lambda: (_Suites().DoDailiesEnergyPreset() if PresetSkipReady()
                                     else _Suites().DoDailiesEnergy()),
                 "gui": True},
            ]},
        ]
